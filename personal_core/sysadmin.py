"""Operator CLI; deliberately not registered as an AI tool."""
import argparse
import json
from .diagnostics import snapshot,tcp_check

def main():
    p=argparse.ArgumentParser()
    s=p.add_subparsers(dest="action",required=True)
    s.add_parser("snapshot")
    t=s.add_parser("tcp")
    t.add_argument("ip")
    t.add_argument("port",type=int)
    t.add_argument("--timeout",type=float,default=3)
    a=p.parse_args()
    result=snapshot() if a.action=="snapshot" else tcp_check(a.ip,a.port,a.timeout)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
