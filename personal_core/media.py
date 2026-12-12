"""Opt-in Windows GSMTC fallback. No service login, browser access or keystrokes."""
import asyncio
import sys
import re
from decimal import Decimal

OPERATIONS={"play":("is_play_enabled","try_play_async"),"pause":("is_pause_enabled","try_pause_async"),
            "next":("is_next_enabled","try_skip_next_async"),"previous":("is_previous_enabled","try_skip_previous_async"),
            "stop":("is_stop_enabled","try_stop_async"),"toggle":("is_play_pause_toggle_enabled","try_toggle_play_pause_async")}
PARAMETER_OPERATIONS={
    "seek":("is_playback_position_enabled","try_change_playback_position_async"),
    "shuffle":("is_shuffle_enabled","try_change_shuffle_active_async"),
    "repeat":("is_repeat_enabled","try_change_auto_repeat_mode_async"),
}
ALL_OPERATIONS={**OPERATIONS,**PARAMETER_OPERATIONS}

def ticks(span):
    return ((span.days*86400+span.seconds)*1_000_000+span.microseconds)*10

def timeline_values(session):
    info=session.get_timeline_properties()
    start=ticks(info.start_time)
    duration=max(0,ticks(info.end_time)-start)
    position=max(0,ticks(info.position)-start)
    result={"position_seconds":position/10_000_000,
            "duration_seconds":duration/10_000_000}
    # Some desktop clients publish a near-zero placeholder for normal songs.
    # Do not infer the correct duration or permit seeking on that timeline.
    if duration<10_000_000 or position>duration:
        return {"timeline_status":"unreliable","reported_duration_seconds":duration/10_000_000,"reported_position_seconds":position/10_000_000,"duration_seconds":0.0},None
    try:
        low=max(0,ticks(info.min_seek_time)-start)
        high=min(duration,ticks(info.max_seek_time)-start)
        if high>low:
            result.update(min_seek_seconds=low/10_000_000,max_seek_seconds=high/10_000_000)
            bounds=(start,low,high)
        else:
            bounds=None
    except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
        bounds=None
    return result,bounds

def repeat_mode(value):
    from winrt.windows.media import MediaPlaybackAutoRepeatMode
    return MediaPlaybackAutoRepeatMode({"off":0,"track":1,"context":2}[value])

def control_value(command,value):
    if not isinstance(value,str):raise ValueError("Invalid value")
    if command in ("seek","seek_relative"):
        pattern=r"[+-]?[0-9]{1,9}(?:\.[0-9]{1,7})?" if command=="seek_relative" else r"[0-9]{1,9}(?:\.[0-9]{1,7})?"
        if not re.fullmatch(pattern,value):raise ValueError("Use seconds")
        return int(Decimal(value)*10_000_000)
    if command=="shuffle" and value in ("on","off"):return value=="on"
    if command=="repeat" and value in ("off","track","context"):return value
    if command in OPERATIONS and value=="":return None
    raise ValueError("Invalid command value")

def app_id(session): return session.source_app_user_model_id
def supported(session):
    info=session.get_playback_info()
    controls=info.controls if info is not None else None
    return [key for key,(prop,_) in ALL_OPERATIONS.items() if controls is not None and getattr(controls,prop,False) is True]
def clean_text(value):
    return "".join(c for c in str(value or "")[:300] if ord(c)>=32 and ord(c)!=127)
async def manager():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
    return await GlobalSystemMediaTransportControlsSessionManager.request_async()

class MediaController:
    def __init__(self,get_manager=manager,platform=None):
        self.get_manager=get_manager
        self.platform=sys.platform if platform is None else platform
        self.enabled=False
        self.preferred_app=''
        self.generation=0
        self.lock=asyncio.Lock()
    def configure(self,enabled,preferred_app=""):
        enabled=enabled is True
        if not isinstance(preferred_app,str) or len(preferred_app)>512 or any(ord(c)<32 or ord(c)==127 for c in preferred_app) or preferred_app in ("current","preferred"):
            preferred_app=""
        preferred_app=preferred_app.strip() if enabled else ""
        if (enabled,preferred_app)!=(self.enabled,self.preferred_app): self.generation+=1
        self.enabled=enabled
        self.preferred_app=preferred_app
    def available(self):
        if not self.enabled: return "disabled"
        if self.platform!="win32": return "unsupported"
        return None
    def active(self,generation):
        return self.enabled and generation==self.generation
    async def sessions(self,target=""):
        unavailable=self.available()
        if unavailable:return {"status":unavailable,"sessions":[]}
        if not isinstance(target,str) or len(target)>512 or any(ord(c)<32 or ord(c)==127 for c in target):return {"status":"invalid_request","sessions":[]}
        if target=="preferred":
            if not self.preferred_app:return {"status":"preferred_not_configured","sessions":[]}
            target=self.preferred_app
        generation=self.generation
        try:
            async with self.lock:
                async with asyncio.timeout(12):
                    if not self.active(generation): return {"status":"disabled","sessions":[]}
                    m=await self.get_manager()
                    sessions=list(m.get_sessions() or [])
                    current=m.get_current_session()
                    if target=="current":
                        selected=[current] if current is not None else []
                    elif target:
                        selected=[s for s in sessions if app_id(s)==target]
                    else:
                        selected=sessions[:24]
                    if target and not selected:return {"status":"no_session","sessions":[]}
                    if target and (len(selected)>1 or sum(app_id(s)==app_id(selected[0]) for s in sessions)>1):
                        return {"status":"ambiguous_session","sessions":[]}
                    rows=[]
                    for s in selected:
                        if not self.active(generation):return {"status":"disabled","sessions":[]}
                        ident=app_id(s)
                        if not isinstance(ident,str) or not ident or len(ident)>512 or any(ord(c)<32 for c in ident): continue
                        info=s.get_playback_info()
                        row={"app_id":ident,"current_app":current is not None and ident==app_id(current),
                            "preferred_app":ident==self.preferred_app,
                            "ambiguous_app_id":sum(app_id(item)==ident for item in sessions)>1,
                            "commands":supported(s),"playback":str(getattr(info.playback_status,"name",info.playback_status)) if info else "unknown"}
                        try:
                            props=await s.try_get_media_properties_async()
                            row.update(title=clean_text(props.title),artist=clean_text(props.artist),
                                       album=clean_text(getattr(props,"album_title","")))
                        except (OSError,RuntimeError,AttributeError):row["metadata_unavailable"]=True
                        try:
                            metadata,bounds=timeline_values(s)
                            row.update(metadata)
                            if bounds is None and "seek" in row["commands"]:row["commands"].remove("seek")
                        except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
                            if "seek" in row["commands"]:row["commands"].remove("seek")
                        shuffle=getattr(info,"is_shuffle_active",None)
                        row["shuffle"]=shuffle if type(shuffle) is bool else None
                        repeat=getattr(info,"auto_repeat_mode",None)
                        row["repeat"]={"NONE":"off","TRACK":"track","LIST":"context"}.get(getattr(repeat,"name",None))
                        rows.append(row)
                    if not self.active(generation):return {"status":"disabled","sessions":[]}
                    return {"status":"ok","sessions":rows,"truncated":not target and len(sessions)>24,"reference_only":True}
        except ImportError:return {"status":"dependency_unavailable","sessions":[]}
        except (OSError,RuntimeError,TimeoutError,AttributeError,TypeError):return {"status":"unavailable","sessions":[]}
    async def control(self,identifier,command,value="",expected=None):
        unavailable=self.available()
        if unavailable:return {"status":unavailable,"accepted":False}
        if not isinstance(command,str) or command not in (*ALL_OPERATIONS,"seek_relative") or not isinstance(identifier,str) or not 1<=len(identifier)<=512 or any(ord(c)<32 for c in identifier):
            return {"status":"invalid_request","accepted":False}
        if expected is not None and not isinstance(expected,dict):
            return {"status":"invalid_request","accepted":False}
        try:argument=control_value(command,value)
        except ValueError:return {"status":"invalid_request","accepted":False}
        if identifier=='preferred':
            if not self.preferred_app:return {'status':'preferred_not_configured','accepted':False}
            identifier=self.preferred_app
        operation="seek" if command=="seek_relative" else command
        generation=self.generation
        dispatched=False
        try:
            async with self.lock:
                async with asyncio.timeout(12):
                    if not self.active(generation):return {"status":"disabled","accepted":False}
                    m=await self.get_manager()
                    if identifier=="current":
                        session=m.get_current_session()
                    else:
                        matches=[s for s in (m.get_sessions() or []) if app_id(s)==identifier]
                        if len(matches)>1:return {"status":"ambiguous_session","accepted":False}
                        session=matches[0] if matches else None
                    if session is None:return {"status":"no_session","accepted":False}
                    if operation not in supported(session):return {"status":"unsupported_command","accepted":False}
                    if not self.active(generation):return {"status":"disabled","accepted":False}
                    timeline_cache=None
                    if expected is not None:
                        try:
                            props=await session.try_get_media_properties_async()
                            actual=(clean_text(props.title),clean_text(props.artist),clean_text(getattr(props,"album_title","")))
                        except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
                            return {"status":"stale_session","accepted":False}
                        wanted=(clean_text(expected.get("title","")),clean_text(expected.get("artist","")),clean_text(expected.get("album","")))
                        if actual!=wanted:
                            return {"status":"stale_session","accepted":False}
                        try:expected_duration=max(0.0,float(expected.get("duration_seconds") or 0))
                        except (TypeError,ValueError):return {"status":"invalid_request","accepted":False}
                        if expected_duration>0:
                            try:timeline_cache=timeline_values(session)
                            except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
                                return {"status":"stale_session","accepted":False}
                            if abs(timeline_cache[0]["duration_seconds"]-expected_duration)>2.0:
                                return {"status":"stale_session","accepted":False}
                    if operation=="seek":
                        try:metadata,bounds=timeline_cache if timeline_cache is not None else timeline_values(session)
                        except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
                            return {"status":"timeline_unavailable","accepted":False}
                        if bounds is None:return {"status":"timeline_unavailable","accepted":False}
                        start,low,high=bounds
                        if command=="seek_relative":
                            argument+=int(Decimal(str(metadata["position_seconds"]))*10_000_000)
                        if not low<=argument<=high:
                            return {"status":"seek_out_of_range","accepted":False,
                                    "min_seek_seconds":metadata["min_seek_seconds"],"max_seek_seconds":metadata["max_seek_seconds"]}
                        argument+=start
                    elif command=="repeat":
                        argument=repeat_mode(argument)
                    method=getattr(session,ALL_OPERATIONS[operation][1])
                    if not self.active(generation):return {"status":"disabled","accepted":False}
                    dispatched=True
                    accepted=bool(await (method(argument) if operation in PARAMETER_OPERATIONS else method()))
                    return {"status":"accepted" if accepted else "rejected","accepted":accepted,"command":command,
                            "app_id":app_id(session),"playback_verified":False}
        except ImportError:return {"status":"dependency_unavailable","accepted":False}
        except (OSError,RuntimeError,TimeoutError,AttributeError,TypeError):
            return {"status":"outcome_unknown" if dispatched else "unavailable","accepted":None if dispatched else False,"retry_automatically":False}
