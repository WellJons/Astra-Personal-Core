"""Explicit local music collection. No network, listening history or account access."""
import argparse
import json
import secrets
import unicodedata
from .profile import config_dir
from .store import Store
from .companion import music_search_link,SERVICES

MAX_TRACKS=200
PAGE=10
def clean(value,limit,required=True):
    if not isinstance(value,str) or len(value)>limit or any(ord(c)<32 or ord(c)==127 for c in value) or (required and not value.strip()):
        raise ValueError("Invalid music text")
    return " ".join(value.split())
def norm(value):return unicodedata.normalize("NFKC",value).casefold()

class MusicLibrary:
    def __init__(self,store):
        self.store=store
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS music_tracks(
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, artist TEXT NOT NULL,
                playlist TEXT NOT NULL, title_key TEXT NOT NULL, artist_key TEXT NOT NULL, playlist_key TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(title_key,artist_key,playlist_key))""")
    def add(self,title,artist="",playlist="Избранное"):
        title=clean(title,140);artist=clean(artist,90,False);playlist=clean(playlist,60)
        keys=tuple(map(norm,(title,artist,playlist)))
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT id FROM music_tracks WHERE title_key=? AND artist_key=? AND playlist_key=?",keys).fetchone()
            if row:return {"status":"existing","id":row["id"],"saved":True,"account_changed":False}
            if db.execute("SELECT COUNT(*) FROM music_tracks").fetchone()[0]>=MAX_TRACKS:
                return {"status":"collection_full","saved":False}
            ident=db.execute("INSERT INTO music_tracks(title,artist,playlist,title_key,artist_key,playlist_key) VALUES(?,?,?,?,?,?)",(title,artist,playlist,*keys)).lastrowid
        return {"status":"saved","id":ident,"saved":True,"account_changed":False}
    def _matching(self,query,playlist):
        q=norm(clean(query,140,False));p=norm(clean(playlist,60,False))
        terms=q.split()
        with self.store.connect() as db:
            rows=db.execute("""SELECT id,title,artist,playlist,created_at,title_key,artist_key,playlist_key
                FROM music_tracks WHERE (?='' OR playlist_key=?) ORDER BY id DESC LIMIT ?""",(p,p,MAX_TRACKS)).fetchall()
        found=[]
        for row in rows:
            fields=(row["title_key"],row["artist_key"],row["playlist_key"])
            if not all(any(term in field for field in fields) for term in terms):
                continue
            exact=q and q in (fields[0],fields[1],fields[1]+" "+fields[0],fields[0]+" "+fields[1])
            phrase=q and any(q in field for field in fields[:2])
            music_terms=sum(any(term in field for field in fields[:2]) for term in terms)
            found.append(((bool(exact),bool(phrase),music_terms,row["id"]),row))
        found.sort(key=lambda pair:pair[0],reverse=True)
        return [row for _,row in found]

    @staticmethod
    def _track(row,service):
        item={key:row[key] for key in ("id","title","artist","playlist","created_at")}
        query=" ".join(x for x in (item["artist"],item["title"]) if x)[:200]
        item["search_url"]=music_search_link(service,query)["url"]
        return item

    def find(self,query="",playlist="",offset=0,service="yandex"):
        if type(offset) is not int or not 0<=offset<=MAX_TRACKS or service not in SERVICES:raise ValueError("Invalid collection query")
        rows=self._matching(query,playlist)
        return {"status":"ok","tracks":[self._track(row,service) for row in rows[offset:offset+PAGE]],
                "total_matches":len(rows),"next_offset":offset+PAGE if len(rows)>offset+PAGE else None,
                "service":service,"reference_only":True,"starts_playback":False,"catalogue_searched":False}

    def get(self,ident,service="yandex"):
        if type(ident) is not int or not 1<=ident<=2**63-1 or service not in SERVICES:
            raise ValueError("Invalid track ID or service")
        with self.store.connect() as db:
            row=db.execute("SELECT id,title,artist,playlist,created_at FROM music_tracks WHERE id=?",(ident,)).fetchone()
        return self._track(row,service) if row is not None else None

    def pick(self,query="",playlist="",exclude_id=0,service="yandex"):
        if type(exclude_id) is not int or not 0<=exclude_id<=2**63-1 or service not in SERVICES:
            raise ValueError("Invalid music selection")
        rows=[row for row in self._matching(query,playlist) if row["id"]!=exclude_id]
        base={"service":service,"candidate_count":len(rows),"starts_playback":False,
              "catalogue_searched":False,"account_changed":False}
        if not rows:return {"status":"no_match","track":None,**base}
        return {"status":"selected","track":self._track(secrets.choice(rows),service),**base}

    def rename_playlist(self,playlist,new_name):
        old=norm(clean(playlist,60));new_name=clean(new_name,60);new=norm(new_name)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            count=db.execute("SELECT COUNT(*) FROM music_tracks WHERE playlist_key=?",(old,)).fetchone()[0]
            if not count:return {"status":"not_found","renamed":False}
            if old!=new and db.execute("SELECT 1 FROM music_tracks WHERE playlist_key=? LIMIT 1",(new,)).fetchone():
                return {"status":"destination_exists","renamed":False}
            changed=db.execute("UPDATE music_tracks SET playlist=?,playlist_key=? WHERE playlist_key=? AND playlist<>?",(new_name,new,old,new_name)).rowcount
        return {"status":"renamed" if changed else "unchanged","renamed":bool(changed),
                "playlist":new_name,"tracks":count,"account_changed":False}

    def playlists(self):
        with self.store.connect() as db:
            rows=db.execute("""SELECT MIN(playlist) AS name,COUNT(*) AS tracks,MAX(id) AS latest_id
                FROM music_tracks GROUP BY playlist_key ORDER BY latest_id DESC""").fetchall()
        return {"status":"ok","playlists":[{"name":r["name"],"tracks":r["tracks"]} for r in rows],
                "reference_only":True,"account_changed":False}

    def move(self,ident,playlist):
        if type(ident) is not int or not 1<=ident<=2**63-1:raise ValueError("Invalid track ID")
        playlist=clean(playlist,60); key=norm(playlist)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM music_tracks WHERE id=?",(ident,)).fetchone()
            if row is None:return {"status":"not_found","moved":False}
            if row["playlist_key"]==key:return {"status":"unchanged","moved":False,"id":ident}
            duplicate=db.execute("SELECT id FROM music_tracks WHERE title_key=? AND artist_key=? AND playlist_key=?",
                (row["title_key"],row["artist_key"],key)).fetchone()
            if duplicate:return {"status":"destination_exists","moved":False,"existing_id":duplicate["id"]}
            db.execute("UPDATE music_tracks SET playlist=?,playlist_key=? WHERE id=?",(playlist,key,ident))
        return {"status":"moved","moved":True,"id":ident,"playlist":playlist,"account_changed":False}

    def remove(self,ident):
        if type(ident) is not int or not 1<=ident<=2**63-1:raise ValueError("Invalid track ID")
        with self.store.connect() as db:
            removed=db.execute("DELETE FROM music_tracks WHERE id=?",(ident,)).rowcount==1
        return {"status":"removed" if removed else "not_found","removed":removed,"account_changed":False}

def local_library():return MusicLibrary(Store(config_dir()/"music.sqlite3"))

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="action",required=True)
    s=sub.add_parser("list");s.add_argument("--query",default="");s.add_argument("--playlist",default="");s.add_argument("--offset",type=int,default=0);s.add_argument("--service",choices=SERVICES,default="yandex")
    a=sub.add_parser("add");a.add_argument("title");a.add_argument("--artist",default="");a.add_argument("--playlist",default="Избранное")
    r=sub.add_parser("remove");r.add_argument("id",type=int);r.add_argument("--confirm",action="store_true")
    args=parser.parse_args()
    if args.action=="remove" and not args.confirm:parser.error("--confirm required")
    library=local_library()
    if args.action=="list":result=library.find(args.query,args.playlist,args.offset,args.service)
    elif args.action=="add":result=library.add(args.title,args.artist,args.playlist)
    else:result=library.remove(args.id)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
