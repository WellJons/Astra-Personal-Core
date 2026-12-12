"""Native-host music handoff and read-only verification of reported Windows playback."""
import unicodedata
from .companion import music_search_link
from .music_library import clean

def _norm(value):
    return " ".join(unicodedata.normalize("NFKC",value).casefold().split())

def playback_request(service,title,artist="",destination="desktop"):
    if destination not in ("desktop","browser"):raise ValueError("Invalid playback destination")
    title=clean(title,140);artist=clean(artist,90,False)
    query=" ".join(x for x in (artist,title) if x)
    # Keep the entire title. Fall back to the title for unusually long queries.
    if len(query)>200:query=title
    result=music_search_link(service,query)
    return {**result,"status":"ready","title":title,"artist":artist,"query":query,
            "destination":destination,"browser_fallback_allowed":destination=="browser",
            "desktop_app_id_hint":"ru.yandex.desktop.music" if service=="yandex" and destination=="desktop" else None,
            "host_actions_required":True,"account_access":False,"service_verified":False,
            "steps":[
                "For desktop destination, use the installed service app: use desktop_candidates when supplied, or personal_desktop_windows with the app name to find its existing window; use the native app launcher if absent after checking. A missing Windows media session does not mean the app is closed. Restore a minimized window using native host actions when requested. Use personal_desktop_inspect or personal_desktop_controls once; if the plugin provider returns no controls, use native UIA without repeated plugin scans. Search inside that app using native accessibility invocation, Unicode text insertion or supported paste. If enabled, personal_desktop_text can set and verify the exact focused search Edit field without typing keys. If the owner saved a relevant music search scenario, prepare it with the current search text and check the current app before acting. When enabled and exact controls are known, personal_desktop_batch can combine opening search, waiting for the Edit and setting verified text in one window; then inspect actual results before choosing a song. For duplicate play buttons, use the actual observed ancestor or relative region, only if the resulting match is unique. An invoked button does not establish playback. Check actual search text before selecting a result; never rely on layout-dependent key typing. Prefer the selected app's media session for transport. Do not open the URL in a browser unless the user requests browser playback.",
                "For browser destination only, use the supplied URL with authorized native browser tools. In either destination choose the matching title and artist, not an arbitrary first result. If no suitable desktop controls exist, report the specific blocker instead of silently switching destinations.",
                "Inspect the visible player or use personal_music_verify with the actual selected media target and expected title/artist. Browser media metadata does not prove which site is playing.",
                "If login, a payment, an unavailable tool or ambiguous results prevent playback, report that blocker; do not claim success or request credentials."
            ],"note":"This packet prepares a native workflow; no click, browser launch, catalogue search or playback has happened."}

def verify_playback(snapshot,title,artist=""):
    title=clean(title,140);artist=clean(artist,90,False)
    base={"executes":False,"service_verified":False,"account_access":False,"audio_audibility_verified":False}
    if snapshot.get("status")!="ok":
        return {"status":snapshot.get("status","unavailable"),"playback_verified":False,**base}
    rows=snapshot.get("sessions",[])
    if len(rows)!=1 or rows[0].get("ambiguous_app_id"):
        return {"status":"ambiguous_or_missing_session","playback_verified":False,**base}
    row=rows[0]
    actual_title=row.get("title","");actual_artist=row.get("artist","")
    state=str(row.get("playback","unknown")).upper()
    result={**base,"app_id":row.get("app_id"),"title":actual_title,"artist":actual_artist,"playback":state,
            "expected_title":title,"expected_artist":artist,"playback_verified":False}
    if not isinstance(actual_title,str) or not actual_title.strip():
        return {**result,"status":"metadata_unavailable"}
    if _norm(actual_title)!=_norm(title):
        return {**result,"status":"track_mismatch"}
    if artist:
        if not isinstance(actual_artist,str) or not actual_artist.strip():
            return {**result,"status":"artist_unavailable"}
        if _norm(actual_artist)!=_norm(artist):
            return {**result,"status":"artist_mismatch"}
    if state!="PLAYING":
        return {**result,"status":"matching_track_not_playing"}
    return {**result,"status":"matching_track_playing" if artist else "matching_title_playing",
            "playback_verified":bool(artist),"title_playing_reported":True,
            "note":"Windows reports playback of the matching metadata. This does not verify audible sound or the streaming service; title alone does not establish exact track identity."}
