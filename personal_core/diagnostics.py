"""Read-only, bounded host metrics and operator-only network checks."""
import ipaddress
import re
import socket
import time
from .tools import system_info,disk_info
from .windows_metrics import collect_windows_metrics

HOST_RE=re.compile(r"(?=.{1,253}\Z)[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\Z")

def snapshot():
    result={"system":system_info(),"read_only":True}
    try:result["home_disk"]=disk_info()
    except OSError:result["home_disk"]={"status":"unavailable"}
    result["windows"]=collect_windows_metrics()
    return result

def validate_host(host):
    if not isinstance(host,str) or len(host)>253: raise ValueError("Invalid host")
    try: return str(ipaddress.ip_address(host))
    except ValueError: pass
    if not HOST_RE.fullmatch(host) or any(not part or len(part)>63 or part.startswith("-") or part.endswith("-") for part in host.split(".")):
        raise ValueError("Use a hostname or IP, not a URL")
    return host

def tcp_check(host,port,timeout=3):
    """Single numeric endpoint only. No ranges or DNS delay; local CLI only."""
    address=ipaddress.ip_address(host)
    if type(port) is not int or not 1<=port<=65535: raise ValueError("Invalid port")
    if type(timeout) not in (int,float) or not 0.1<=timeout<=5: raise ValueError("Invalid timeout")
    start=time.monotonic()
    family=socket.AF_INET6 if address.version==6 else socket.AF_INET
    try:
        with socket.socket(family,socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect((str(address),port))
        status="connected"
    except TimeoutError: status="timeout"
    except ConnectionRefusedError: status="refused"
    except OSError: status="unreachable_or_error"
    return {"host":str(address),"port":port,"status":status,"elapsed_ms":round((time.monotonic()-start)*1000),"note":"TCP only; not application health"}
