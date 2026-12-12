"""Small bilingual keyword router; advisory only, no execution or text storage."""
import re
import unicodedata
from .guides import GUIDE_NAMES
from .diagnostic_context import diagnostic_context

# Explicit protocol names and distinctive phrases, not generic words like error.
TERMS={
    "rtsp":("rtsp","ртсп","ffprobe","stream copy","stream-copy","декодирование","кодек"),
    "republish":("republish","репаблиш","републикация","републикации","перепубликация","upstream publication","rtmp публикация"),
    "vpn":("vpn","впн","l2tp","wireguard","openvpn","ipsec","туннель","туннеля"),
    "smtp":("smtp","смтп","почтовый сервер","отправка почты","mail delivery","auth login"),
    "dns":("dns","днс","nxdomain","servfail","resolve-dnsname","nslookup","разрешение имени"),
    "https":("http","https","hls","m3u8","tls","сертификат","сертификата","медиасегменты","архив не открывается"),
    "wifi":("wi-fi","wifi","wlan","вайфай","rssi","snr","точка доступа","беспроводная сеть"),
    "windows_app":("windows","виндовс","приложение зависло","программа зависла","не запускается программа","app crash","application crash","диспетчер задач"),
    "clock":("ntp","w32time","clock drift","рассинхронизация времени","синхронизация времени","метки времени","pts","dts"),
}

def normalized(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().replace("ё","е").split())

def route(symptom):
    if not isinstance(symptom,str) or not symptom.strip() or len(symptom)>1000:
        raise ValueError("Invalid symptom")
    text=normalized(symptom)
    candidates=[]
    for topic,terms in TERMS.items():
        matches=[term for term in terms if re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",text)]
        if matches:
            candidates.append({"topic":topic,"matched_terms":matches,"score":len(matches)})
    candidates.sort(key=lambda c:(-c["score"],c["topic"]))
    # Multiple topics can be related; never automatically choose one over another.
    status="matched" if len(candidates)==1 else "ambiguous" if candidates else "unknown"
    return {"status":status,"topic":candidates[0]["topic"] if status=="matched" else None,
            "candidates":candidates,"available":list(GUIDE_NAMES),"executes":False,
            "network_called":False,"note":"Keyword matches suggest scenarios, not a diagnosis. If multiple topics fit, use current context to choose or ask only if necessary."}

def route_context(symptom,scope="work",lesson_query=""):
    if scope not in ("work","development"):
        raise ValueError("Invalid scope")
    result=route(symptom)
    if result["status"]=="matched":
        result["context"]=diagnostic_context(result["topic"],"{}",scope,lesson_query)
    return result
