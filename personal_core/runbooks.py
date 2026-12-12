"""Fixed read-only SSH runbooks. Model tools compose previews; execution stays with the authorized native connector or operator CLI."""
import argparse
import json
import re
import shutil
import subprocess
from dataclasses import dataclass

@dataclass(frozen=True)
class Step:
    name: str
    command: str

RUNBOOKS={
    "linux-health":(
        Step("uptime","uptime"),
        Step("root_disk","df -h /"),
        Step("memory","free -m"),
        Step("kernel","uname -sr"),
    ),
    "linux-network":(
        Step("interfaces","ip -brief link"),
        Step("routes","ip -4 route show default"),
        Step("socket_summary","ss -s"),
    ),
}
RUNBOOKS["linux-overview"]=RUNBOOKS["linux-health"]+RUNBOOKS["linux-network"]
ALIAS=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}\Z")

def steps(name):
    if name not in RUNBOOKS: raise ValueError("Unknown runbook")
    return RUNBOOKS[name]

def plan(name):
    return {"runbook":name,"steps":[{"name":s.name,"command":s.command} for s in steps(name)],"read_only":True,"execution":"preview only; no commands run"}

def remote_command(name):
    # Fixed command constants only; no host/user-controlled interpolation.
    script="; ".join("printf '\\n[STEP "+s.name+"]\\n'; "+s.command+"; rc=$?; printf '\\n[EXIT "+s.name+" %s]\\n' \"$rc\"; if [ \"$rc\" -ne 0 ]; then failed=1; fi" for s in steps(name))
    return "failed=0; "+script+"; exit \"$failed\""

def invocation(name,alias):
    if not isinstance(alias,str) or not ALIAS.fullmatch(alias):
        raise ValueError("Use a trusted SSH config alias")
    # Commands are constants, never interpolated from model/user inputs.
    script=remote_command(name)
    return ["ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=8","-o","ClearAllForwardings=yes","-o","ForwardAgent=no","-o","ForwardX11=no",alias,script]

def execute(name,alias,*,confirmed=False):
    if not confirmed: raise PermissionError("Operator must explicitly authorize the runbook")
    args=invocation(name,alias)
    ssh=shutil.which("ssh")
    if ssh is None: raise RuntimeError("OpenSSH client not found")
    args[0]=ssh
    # Inherit terminal streams rather than store potentially sensitive results.
    # No shell, credential prompts, or automatic retry.
    try:
        p=subprocess.run(args,shell=False,stdin=subprocess.DEVNULL,timeout=45,check=False)
        return {"runbook":name,"status":"completed" if p.returncode==0 else "failed_or_partial","ssh_exit":p.returncode}
    except subprocess.TimeoutExpired:
        return {"runbook":name,"status":"uncertain","retry_automatically":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runbook",choices=RUNBOOKS)
    p.add_argument("--host")
    p.add_argument("--execute",action="store_true",help="Authorize one entire fixed diagnostic run")
    a=p.parse_args()
    if a.execute:
        if not a.host: p.error("--host required")
        result=execute(a.runbook,a.host,confirmed=True)
    else:
        result=plan(a.runbook)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
