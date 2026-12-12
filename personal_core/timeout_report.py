"""Local-only bounded classification of an explicitly selected text log.

Never returns lines, queries, file paths, tokens or exception messages.
Counts indicators, not verified causes or unique requests.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

MAX_BYTES=2*1024*1024
PATTERNS={
    "deadline":r"deadline.exceeded|deadline exceeded|timed?\s*out|timeout|время вышло|истекло время",
    "quota":r"quota.exceeded|quota exhausted|insufficient.quota|лимит исчерпан",
    "rate_limit":r"rate.limit|too many requests|\bhttp\s*429\b",
    "auth":r"unauthenticated|unauthorized|\bhttp\s*401\b|\bhttp\s*403\b|invalid.api.key",
    "network":r"connection refused|connection reset|dns failure|name resolution|network unreachable",
    "cancelled":r"cancelled|canceled|user.abort",
}
RX={k:re.compile(v,re.I) for k,v in PATTERNS.items()}
CONTEXT=re.compile(r"web.search|search.provider|search request|search tool|model|llm|tool.call|поиск|модел",re.I)

def classify(path):
    path=Path(path).expanduser()
    if path.is_symlink() or not path.is_file(): raise ValueError("Select an existing regular log file")
    with path.open("rb") as f:
        f.seek(0,2); size=f.tell()
        offset=max(0,size-MAX_BYTES)
        f.seek(offset)
        chunk=f.read(MAX_BYTES)
    if offset and b"\n" in chunk: chunk=chunk.split(b"\n",1)[1]
    text=chunk.decode("utf-8-sig",errors="replace")
    if "\x00" in text: raise ValueError("Use a UTF-8 text log")
    counts=Counter(); related=Counter(); n=0
    for line in text.splitlines():
        n+=1
        for key,rx in RX.items():
            if rx.search(line):
                counts[key]+=1
                if CONTEXT.search(line): related[key]+=1
    return {"status":"ok","bytes_examined":len(chunk),"lines_examined":n,"tail_only":bool(offset),
            "indicators":{k:counts[k] for k in RX},"same_line_search_or_model_context":{k:related[k] for k in RX},
            "root_cause_confirmed":False,"raw_log_included":False,
            "note":"Keyword indicators only; inspect the matching time window locally. No matches do not rule out errors."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("log")
    a=p.parse_args()
    try: result=classify(a.log)
    except (OSError,ValueError): result={"status":"unavailable","raw_log_included":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
