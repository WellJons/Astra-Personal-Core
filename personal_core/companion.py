"""Small native-editor building blocks. No background loop, UI injection or media account access."""
import sys
import ctypes
from urllib.parse import quote, urlencode

SERVICES=("yandex","vk","spotify")

def music_search_link(service,query):
    if not isinstance(service,str) or service not in SERVICES: raise ValueError("Unknown music service")
    if not isinstance(query,str) or not query.strip() or len(query)>200 or any(ord(c)<32 or ord(c)==127 for c in query): raise ValueError("Invalid search text")
    q=query.strip()
    if service=="yandex": url="https://music.yandex.ru/search?"+urlencode({"text":q})
    elif service=="vk": url="https://vk.com/music?"+urlencode({"q":q})
    else: url="https://open.spotify.com/search/"+quote(q,safe="")
    return {"status":"ok","service":service,"url":url,"opens_browser":False,"starts_playback":False,"catalogue_searched":False,"note":"Open through Astra's authorized native URL action if requested. Search URL routing may depend on the service and account."}

def elapsed_ticks(now,last):
    # GetLastInputInfo returns a 32-bit tick count, including wraparound.
    return ((now-last)&0xffffffff)//1000

def idle_snapshot():
    if sys.platform!="win32": return {"status":"unsupported","idle_seconds":None}
    from ctypes import wintypes
    class LASTINPUTINFO(ctypes.Structure):
        _fields_=[("cbSize",wintypes.UINT),("dwTime",wintypes.DWORD)]
    info=LASTINPUTINFO()
    info.cbSize=ctypes.sizeof(info)
    try:
        user=ctypes.WinDLL("user32",use_last_error=True)
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        user.GetLastInputInfo.argtypes=[ctypes.POINTER(LASTINPUTINFO)]
        user.GetLastInputInfo.restype=wintypes.BOOL
        kernel.GetTickCount.argtypes=[]
        kernel.GetTickCount.restype=wintypes.DWORD
        if not user.GetLastInputInfo(ctypes.byref(info)): return {"status":"unavailable","idle_seconds":None}
        return {"status":"ok","idle_seconds":elapsed_ticks(kernel.GetTickCount(),info.dwTime),"scope":"current_windows_session","captures_input":False,"note":"Session-specific estimate, not proof the owner is absent."}
    except (OSError,AttributeError): return {"status":"unavailable","idle_seconds":None}

HINTS={
    "focus":"Если пользователь хочет сосредоточиться, предложить один конкретный следующий шаг и штатный таймер. Не прерывать работу без настроенного пользователем сценария.",
    "break":"Если пользователь настроил напоминание о перерыве, мягко предложить отдохнуть. Не делать выводы о здоровье или присутствии по времени бездействия.",
    "project":"Если пользователь продолжает проект, предложить вспомнить последнюю задачу и проверить незавершённые действия. Не запускать команды самостоятельно."
}
def initiative_hint(mode):
    if not isinstance(mode,str) or mode not in HINTS: raise ValueError("Unknown mode")
    return {"status":"ok","mode":mode,"hint":HINTS[mode],"persona":"preserve_native","sends_message":False,"executes":False}


class ReturnDetector:
    """Process-local edge detection from explicitly invoked session snapshots."""
    def __init__(self):
        import threading
        self.lock=threading.Lock()
        self.previous=None
        self.threshold=None
        self.last_sample=None
        self.last_return=None
    def observe(self,metrics,minutes,now=None):
        import time
        if type(minutes) is not int or minutes not in (5,15,30,60):
            raise ValueError("Invalid threshold")
        now=time.monotonic() if now is None else now
        with self.lock:
            idle=metrics.get("idle_seconds")
            if metrics.get("status")!="ok" or type(idle) is not int or idle<0:
                self.previous=None; self.last_sample=None
                return {"status":"unavailable","returned":False,"sends_message":False}
            # No greeting on startup, after an unknown gap, or a settings change.
            fresh=self.last_sample is not None and 0<=now-self.last_sample<=120 and self.threshold==minutes
            edge=fresh and self.previous is not None and self.previous>=minutes*60 and idle<=30
            cooldown=self.last_return is None or now-self.last_return>=600
            returned=bool(edge and cooldown)
            self.previous=idle; self.last_sample=now; self.threshold=minutes
            if returned: self.last_return=now
            return {"status":"ok","returned":returned,"idle_seconds":idle,"sends_message":False,"executes":False,"persona":"preserve_native"}
