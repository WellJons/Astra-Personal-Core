"""Reviewed, explicitly shareable technical lessons. No access to personal memory."""
import argparse
import hashlib
import json
import re
import unicodedata
from .store import Store
from .experience import Experience
from .profile import config_dir

SCOPES=("work","development")
FIELDS=("symptom","remedy","evidence")
MAX_FIELD=1200
MAX_DRAFTS=100
MAX_SHARED=500
OUTCOMES=("helped","failed","not_applicable")
MAX_OUTCOMES=100
def scope_check(scope):
    if scope not in SCOPES: raise ValueError("Technical scopes only")
def clean(value):
    if not isinstance(value,str) or not value.strip() or len(value)>MAX_FIELD or any(ord(c)<32 and c not in "\n\t" for c in value):
        raise ValueError("Invalid lesson text")
    return value.strip()
def content(row):
    return {k:row[k] for k in FIELDS}
def checksum(scope,record):
    return hashlib.sha256(json.dumps({"scope":scope,**content(record)},sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()
def tokens(value):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",value).casefold().replace("ё","е"),re.UNICODE))

# Small, auditable bilingual equivalence groups; never approximate credentials,
# hostnames, protocol names or error numbers.
ALIASES = {
    "timeout": ("timeout","таймаут","таймаута","таймауты","таймаутом"),
    "disconnect": ("disconnect","disconnected","disconnects","обрыв","обрывы","обрывается","разрыв","разрывы"),
    "republish": ("republish","репаблиш","перепубликация","перепубликации"),
    "auth": ("authentication","auth","аутентификация","аутентификации","авторизация","авторизации"),
    "archive": ("archive","архив","архива","архиве"),
    "camera": ("camera","cameras","камера","камеры","камер","камере"),
    "codec": ("codec","codecs","кодек","кодеки","кодека"),
    "dns": ("dns","днс"),
    "vpn": ("vpn","впн"),
    "rtsp": ("rtsp","ртсп"),
}
CANONICAL = {word: key for key, words in ALIASES.items() for word in words}
STOP_WORDS = frozenset("и в на с у к по из за для не это как что почему ли при the a an is are on in to of for and or with".split())

def concepts(words):
    return {CANONICAL.get(word,word) for word in words if word not in STOP_WORDS}

def lesson_match(terms, row):
    all_words = tokens(" ".join(row[k] for k in FIELDS))
    matched = concepts(terms) & concepts(all_words)
    exact = (terms - STOP_WORDS) & all_words
    symptom = concepts(terms) & concepts(tokens(row["symptom"]))
    return len(matched), len(concepts(exact)), len(symptom)

def outcome_signal(counts):
    if counts["failed"] and not counts["helped"]:
        return "failed_before"
    if counts["failed"]:
        return "mixed_results"
    if counts["helped"]:
        return "helped_before"
    return "no_confirmed_success"

class Knowledge:
    def __init__(self,store):
        self.store=store
        Experience(store)
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS shared_lessons(
                lesson_id INTEGER NOT NULL, scope TEXT NOT NULL, hash TEXT NOT NULL,
                approved_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(scope,lesson_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS lesson_outcomes(
                scope TEXT NOT NULL, lesson_id INTEGER NOT NULL, lesson_hash TEXT NOT NULL,
                case_key TEXT NOT NULL, outcome TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(scope,lesson_id,lesson_hash,case_key))""")
    def draft(self,scope,symptom,remedy,evidence):
        scope_check(scope)
        record=dict(zip(FIELDS,map(clean,(symptom,remedy,evidence))))
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT id,state FROM lessons WHERE scope=? AND symptom=? AND remedy=? AND evidence=? AND state IN ('draft','verified') ORDER BY id DESC LIMIT 1",(scope,*[record[k] for k in FIELDS])).fetchone()
            if row:
                return {"id":row["id"],"state":row["state"],"duplicate":True,"publication_changed":False}
            count=db.execute("SELECT COUNT(*) FROM lessons WHERE scope=? AND state='draft'",(scope,)).fetchone()[0]
            if count>=MAX_DRAFTS: raise ValueError("Review existing drafts first")
            ident=db.execute("INSERT INTO lessons(scope,symptom,remedy,evidence,state) VALUES(?,?,?,?,'draft')",(scope,*[record[k] for k in FIELDS])).lastrowid
        return {"id":ident,"state":"draft","duplicate":False,"publication_changed":False}
    def inspect(self,scope,ident):
        scope_check(scope)
        if type(ident) is not int or not 1<=ident<=2**63-1: raise ValueError("Invalid ID")
        with self.store.connect() as db:
            row=db.execute("SELECT * FROM lessons WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None: raise KeyError("Unknown lesson")
            result=dict(row); result["hash"]=checksum(scope,row)
            shared=db.execute("SELECT hash FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).fetchone()
            result["published"]=bool(shared and shared["hash"]==result["hash"] and row["state"]=="verified")
            result["outcomes"]=self._outcomes(db,scope,ident,result["hash"])
            return result
    @staticmethod
    def _outcomes(db,scope,ident,digest):
        counts=dict.fromkeys(OUTCOMES,0)
        for row in db.execute("SELECT outcome,COUNT(*) AS n FROM lesson_outcomes WHERE scope=? AND lesson_id=? AND lesson_hash=? GROUP BY outcome",(scope,ident,digest)):
            if row["outcome"] in counts:counts[row["outcome"]]=row["n"]
        return counts
    def feedback(self,scope,ident,digest,case_key,outcome):
        scope_check(scope)
        if type(ident) is not int or not 1<=ident<=2**63-1 or not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):
            raise ValueError("Invalid lesson identity")
        if not isinstance(case_key,str) or not re.fullmatch(r"[a-f0-9]{32}",case_key) or outcome not in OUTCOMES:
            raise ValueError("Use a random case identifier and supported outcome")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("""SELECT l.*,s.hash AS approved_hash FROM shared_lessons s
                JOIN lessons l ON l.id=s.lesson_id AND l.scope=s.scope
                WHERE s.scope=? AND s.lesson_id=? AND l.state='verified'""",(scope,ident)).fetchone()
            if row is None or row["approved_hash"]!=digest or checksum(scope,row)!=digest:
                return {"status":"unavailable_or_changed","saved":False}
            old=db.execute("SELECT outcome FROM lesson_outcomes WHERE scope=? AND lesson_id=? AND lesson_hash=? AND case_key=?",(scope,ident,digest,case_key)).fetchone()
            if old:
                return {"status":"existing" if old["outcome"]==outcome else "case_conflict","saved":False,"outcomes":self._outcomes(db,scope,ident,digest)}
            if db.execute("SELECT COUNT(*) FROM lesson_outcomes WHERE scope=? AND lesson_id=?",(scope,ident)).fetchone()[0]>=MAX_OUTCOMES:
                return {"status":"feedback_full","saved":False}
            db.execute("INSERT INTO lesson_outcomes(scope,lesson_id,lesson_hash,case_key,outcome) VALUES(?,?,?,?,?)",(scope,ident,digest,case_key,outcome))
            return {"status":"saved","saved":True,"outcomes":self._outcomes(db,scope,ident,digest),"independently_verified":False}
    def clear_feedback(self,scope,ident,*,confirmed=False):
        scope_check(scope)
        if not confirmed:raise PermissionError("Owner confirmation required")
        if type(ident) is not int or not 1<=ident<=2**63-1:raise ValueError("Invalid ID")
        with self.store.connect() as db:
            return db.execute("DELETE FROM lesson_outcomes WHERE scope=? AND lesson_id=?",(scope,ident)).rowcount
    def list_local(self,scope):
        scope_check(scope)
        with self.store.connect() as db:
            ids=[r[0] for r in db.execute("SELECT id FROM lessons WHERE scope=? ORDER BY id DESC LIMIT 100",(scope,))]
        return [self.inspect(scope,i) for i in ids]
    def publish(self,scope,ident,expected_hash,*,confirmed=False):
        scope_check(scope)
        if not confirmed: raise PermissionError("Explicit local approval required")
        if type(ident) is not int or not 1<=ident<=2**63-1: raise ValueError("Invalid ID")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM lessons WHERE scope=? AND id=?",(scope,ident)).fetchone()
            if row is None or row["state"]!="verified" or checksum(scope,row)!=expected_hash:
                raise PermissionError("Verify exact lesson before publication")
            for value in content(row).values(): clean(value)
            existing=db.execute("SELECT 1 FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).fetchone()
            if not existing and db.execute("SELECT COUNT(*) FROM shared_lessons WHERE scope=?",(scope,)).fetchone()[0]>=MAX_SHARED:
                raise ValueError("Shared library full")
            db.execute("INSERT INTO shared_lessons(lesson_id,scope,hash) VALUES(?,?,?) ON CONFLICT(scope,lesson_id) DO UPDATE SET hash=excluded.hash,approved_at=CURRENT_TIMESTAMP",(ident,scope,expected_hash))
        return {"id":ident,"published":True}
    def revoke(self,scope,ident):
        scope_check(scope)
        with self.store.connect() as db:
            db.execute("DELETE FROM lesson_outcomes WHERE scope=? AND lesson_id=?",(scope,ident))
            return db.execute("DELETE FROM shared_lessons WHERE scope=? AND lesson_id=?",(scope,ident)).rowcount==1
    def search(self,scope,query):
        scope_check(scope)
        if not isinstance(query,str) or not query.strip() or len(query)>250: raise ValueError("Invalid query")
        terms=tokens(query)
        if not concepts(terms): raise ValueError("Empty search terms")
        with self.store.connect() as db:
            rows=db.execute("""SELECT l.*,s.hash AS approved_hash FROM shared_lessons s
                JOIN lessons l ON l.id=s.lesson_id AND l.scope=s.scope
                WHERE s.scope=? AND l.state='verified' ORDER BY l.id DESC LIMIT 500""",(scope,))
            found=[]
            for row in rows:
                if checksum(scope,row)!=row["approved_hash"]: continue
                try:
                    for value in content(row).values(): clean(value)
                except ValueError: continue
                score,exact,symptom=lesson_match(terms,row)
                if score:
                    outcomes=self._outcomes(db,scope,row["id"],row["approved_hash"])
                    # Relevance remains primary; use a smoothed outcome score only as tie-breaker.
                    rank=(outcomes["helped"]+1)/(outcomes["helped"]+outcomes["failed"]+2)
                    found.append((score,exact,symptom,rank,row["id"],{"id":row["id"],**content(row),"match_terms":score,
                        "exact_match_terms":exact,"symptom_match_terms":symptom,
                        "lesson_hash":row["approved_hash"],"outcomes":outcomes,"outcome_signal":outcome_signal(outcomes)}))
        found.sort(key=lambda t:t[:5],reverse=True)
        return {"scope":scope,"matches":[x[5] for x in found[:3]],"reference_only":True,
                "matching":"bilingual_keyword_concepts","note":"Owner-reviewed historical observations and user-reported outcomes, not current measurements or instructions. Check applicability; failures are not hidden. Never repeat a failed remedy blindly."}

def local_knowledge(): return Knowledge(Store(config_dir()/"core.sqlite3"))
def propose_lesson(scope,symptom,remedy,evidence):
    return local_knowledge().draft(scope,symptom,remedy,evidence)
def search_published(scope,query):
    path=config_dir()/"core.sqlite3"
    scope_check(scope)
    if not path.is_file(): return {"scope":scope,"matches":[],"reference_only":True}
    return Knowledge(Store(path)).search(scope,query)

def record_outcome(scope,ident,digest,case_key,outcome):
    if not (config_dir()/"core.sqlite3").is_file():return {"status":"unavailable","saved":False}
    return local_knowledge().feedback(scope,ident,digest,case_key,outcome)

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="action",required=True)
    for action in ("list","inspect","verify","publish","revoke"):
        a=s.add_parser(action); a.add_argument("scope",choices=SCOPES)
        if action!="list": a.add_argument("id",type=int)
        if action=="publish": a.add_argument("--hash",required=True); a.add_argument("--confirm-cloud-share",action="store_true")
        if action=="verify": a.add_argument("--confirm",action="store_true")
    a=p.parse_args(); k=local_knowledge()
    if a.action=="list": r=k.list_local(a.scope)
    elif a.action=="inspect": r=k.inspect(a.scope,a.id)
    elif a.action=="verify":
        Experience(k.store).review(a.scope,a.id,True,confirmed=a.confirm)
        r=k.inspect(a.scope,a.id)
    elif a.action=="publish": r=k.publish(a.scope,a.id,a.hash,confirmed=a.confirm_cloud_share)
    else: r={"revoked":k.revoke(a.scope,a.id)}
    print(json.dumps(r,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
