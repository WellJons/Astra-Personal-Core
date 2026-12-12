import argparse
import json
from .store import Store, SCOPES
from .tools import run, TOOLS
from .bridge import Bridge

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db")
    p.add_argument("--bridge")
    sub=p.add_subparsers(dest="action",required=True)
    for action in ("remember","search","forget","run-tool","task"):
        a=sub.add_parser(action)
        a.add_argument("scope",choices=SCOPES)
        if action=="remember": a.add_argument("kind"); a.add_argument("body")
        elif action=="search": a.add_argument("query")
        elif action=="forget": a.add_argument("id",type=int)
        elif action=="run-tool": a.add_argument("tool",choices=sorted(TOOLS))
        else: a.add_argument("id")
    sub.add_parser("bridge-health")
    sub.add_parser("bridge-probe").add_argument("--allow-credit-use",action="store_true")
    sub.add_parser("bridge-result").add_argument("id")
    a=p.parse_args()
    if a.action.startswith("bridge-"):
        if not a.bridge: p.error("--bridge required")
        b=Bridge(a.bridge)
        if a.action=="bridge-health": result=b.health()
        elif a.action=="bridge-probe": result=b.probe(a.allow_credit_use)
        else: result=b.result(a.id)
    else:
        if not a.db: p.error("--db required")
        s=Store(a.db)
        if a.action=="remember": result={"id":s.remember(a.scope,a.kind,a.body)}
        elif a.action=="search": result=s.search(a.scope,a.query)
        elif a.action=="forget": result={"deleted":s.forget(a.scope,a.id)}
        elif a.action=="run-tool": result=run(s,a.scope,a.tool)
        else: result=s.task(a.scope,a.id)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
