"""Read-only review of existing public search snippets for one enabled research project."""
import unicodedata
from collections import Counter
from .checkpoints import checkpoint_db,local_checkpoints,text_check
from .research import validate_alias,source_url
from .research_journal import MAX_QUERIES,decode,RETRYABLE_REFUSALS,MAX_REFUSAL_RETRIES

PAGE=8
BASE={"network_called":False,"reference_only":True,"page_content_fetched":False,"independently_verified":False}
def norm(value):
    return " ".join(unicodedata.normalize("NFKC",value).casefold().replace("ё","е").split())

def source_review(cp,alias,query="",offset=0):
    validate_alias(alias)
    terms=norm(text_check(query,160,required=False)).split()
    if type(offset) is not int or not 0<=offset<=MAX_QUERIES*5:raise ValueError("Invalid offset")
    with cp.store.connect() as db:
        db.execute("BEGIN")
        if not db.execute("SELECT 1 FROM checkpoint_projects WHERE alias=? AND enabled=1",(alias,)).fetchone():
            return {"status":"unavailable","sources":[],**BASE}
        rows=db.execute("SELECT * FROM research_queries WHERE alias=? ORDER BY created_at DESC,query_key LIMIT ?",(alias,MAX_QUERIES)).fetchall()
        counts=Counter(r["state"] for r in rows)
        grouped={}
        for row in rows:
            if row["state"]!="complete":continue
            record=decode(row)
            if not isinstance(record["results"],list):continue
            for hit in record["results"][:5]:
                if not isinstance(hit,dict):continue
                try:url=source_url(hit.get("url"))
                except (ValueError,TypeError,AttributeError):continue
                title=hit.get("title","");snippet=hit.get("snippet","")
                if not isinstance(title,str) or not isinstance(snippet,str):continue
                item=grouped.setdefault(url,{"url":url,"title":title[:300],"evidence":[]})
                if any(e["query"]==record["query"] for e in item["evidence"]):continue
                item["evidence"].append({"query":record["query"],"snippet":snippet[:800],"saved_at_utc":record["created_at"],"revision":record["revision"]})
        ranked=[]
        for item in grouped.values():
            fields=[norm(item["title"]),norm(item["url"])]
            for e in item["evidence"]:fields.extend((norm(e["query"]),norm(e["snippet"])))
            if not all(any(term in value for value in fields) for term in terms):continue
            score=sum(term in fields[0] for term in terms)
            ranked.append((score,len(item["evidence"]),item))
        ranked.sort(key=lambda t:(-t[0],-t[1],t[2]["url"]))
        page=[]
        for _,n,item in ranked[offset:offset+PAGE]:
            page.append({**item,"query_count":n,"evidence":item["evidence"][:3],"more_evidence":n>3})
        retries=[]
        for row in rows:
            if row["state"] not in RETRYABLE_REFUSALS:continue
            n=db.execute("SELECT COUNT(*) FROM research_refusals WHERE alias=? AND query_key=?",(alias,row["query_key"])).fetchone()[0]
            retries.append({"query":row["query"],"state":row["state"],"retries_remaining":max(0,MAX_REFUSAL_RETRIES-n)})
    return {"status":"ok","sources":page,"unique_sources":len(grouped),"total_matches":len(ranked),
            "next_offset":offset+PAGE if len(ranked)>offset+PAGE else None,"query_counts":dict(counts),
            "journal_slots_remaining":max(0,MAX_QUERIES-len(rows)),"refused_queries":retries,**BASE,
            "note":"Exact URL duplicates grouped. Multiple searches returning the same URL are not independent evidence. Snippets may be stale or untrusted; this is not page retrieval. Refused queries require explicit retry authorization and an active checkpoint."}

def local_source_review(alias,query="",offset=0):
    if not checkpoint_db().is_file():return {"status":"unavailable","sources":[],**BASE}
    return source_review(local_checkpoints(),alias,query,offset)
