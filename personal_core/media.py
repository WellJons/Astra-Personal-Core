"""Opt-in Windows GSMTC fallback. No service login, browser access or keystrokes."""
import asyncio
import sys

OPERATIONS={"play":("is_play_enabled","try_play_async"),"pause":("is_pause_enabled","try_pause_async"),
            "next":("is_next_enabled","try_skip_next_async"),"previous":("is_previous_enabled","try_skip_previous_async"),
            "stop":("is_stop_enabled","try_stop_async"),"toggle":("is_play_pause_toggle_enabled","try_toggle_play_pause_async")}
def app_id(session): return session.source_app_user_model_id
def supported(session):
    info=session.get_playback_info()
    controls=info.controls if info is not None else None
    return [key for key,(prop,_) in OPERATIONS.items() if controls is not None and getattr(controls,prop,False)]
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
    async def sessions(self):
        unavailable=self.available()
        if unavailable:return {"status":unavailable,"sessions":[]}
        generation=self.generation
        try:
            async with self.lock:
                async with asyncio.timeout(12):
                    if not self.active(generation): return {"status":"disabled","sessions":[]}
                    m=await self.get_manager()
                    sessions=list(m.get_sessions() or [])
                    current=m.get_current_session()
                    rows=[]
                    for s in sessions[:24]:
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
                            timeline=s.get_timeline_properties()
                            row["position_seconds"]=max(0.0,float(timeline.position.total_seconds()))
                            row["duration_seconds"]=max(0.0,float((timeline.end_time-timeline.start_time).total_seconds()))
                        except (OSError,RuntimeError,AttributeError,TypeError,ValueError):
                            pass
                        rows.append(row)
                    if not self.active(generation):return {"status":"disabled","sessions":[]}
                    return {"status":"ok","sessions":rows,"truncated":len(sessions)>24,"reference_only":True}
        except ImportError:return {"status":"dependency_unavailable","sessions":[]}
        except (OSError,RuntimeError,TimeoutError,AttributeError,TypeError):return {"status":"unavailable","sessions":[]}
    async def control(self,identifier,command):
        unavailable=self.available()
        if unavailable:return {"status":unavailable,"accepted":False}
        if not isinstance(command,str) or command not in OPERATIONS or not isinstance(identifier,str) or not 1<=len(identifier)<=512 or any(ord(c)<32 for c in identifier):
            return {"status":"invalid_request","accepted":False}
        if identifier=='preferred':
            if not self.preferred_app:return {'status':'preferred_not_configured','accepted':False}
            identifier=self.preferred_app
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
                    if command not in supported(session):return {"status":"unsupported_command","accepted":False}
                    if not self.active(generation):return {"status":"disabled","accepted":False}
                    dispatched=True
                    accepted=bool(await getattr(session,OPERATIONS[command][1])())
                    return {"status":"accepted" if accepted else "rejected","accepted":accepted,"command":command,
                            "app_id":app_id(session),"playback_verified":False}
        except ImportError:return {"status":"dependency_unavailable","accepted":False}
        except (OSError,RuntimeError,TimeoutError,AttributeError,TypeError):
            return {"status":"outcome_unknown" if dispatched else "unavailable","accepted":None if dispatched else False,"retry_automatically":False}
