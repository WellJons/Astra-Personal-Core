"""Generic diagnostic decision guides. No credentials, real hosts or execution."""
from copy import deepcopy
GUIDES={
    "rtsp":{
        "goal":"Separate connectivity, stream negotiation, decoding and timestamp problems.",
        "checks":["Confirm camera reachability and RTSP TCP connectivity from the receiving host; TCP success is not proof of video.","Inspect stream metadata and codec with installed ffprobe using the authorized source locally; do not expose credentials.","Compare bounded TCP stream-copy tests with timestamp-adjusted tests if timestamps are suspected.","Compare input, decoder and browser codec support before considering transcoding."],
        "evidence":["receiving host and duration","codec and resolution","redacted errors and timestamps","whether video arrives"],
        "caution":"Do not restart or reconfigure cameras just because one test fails."
    },
    "republish":{
        "goal":"Locate the failing stage between source, local streamer and upstream publication.",
        "checks":["Verify source input separately from local publication.","Check local streamer status and live stream registration.","Compare republish state and upstream transport reachability with timestamps.","Verify the upstream receiver sees a stream before reporting recovery."],
        "evidence":["source read result","local stream status","republish state","receiver evidence"],
        "caution":"A running process or successful local RTMP check alone does not establish upstream delivery."
    },
    "vpn":{
        "goal":"Separate reachability, authentication, routes and tunnel stability.",
        "checks":["Record tunnel state and connection timestamps.","Inspect routes and DNS from the affected endpoint.","Compare disconnect timing and redacted client/server logs.","Test only the authorized destination; distinguish a route issue from tunnel outage."],
        "evidence":["tunnel uptime","redacted failure reason","routing result","repeatability"],
        "caution":"Do not change routing, credentials or firewall policy without separate approval."
    },
    "smtp":{
        "goal":"Separate DNS, TCP, TLS, authentication and message acceptance.",
        "checks":["Check DNS and TCP to the configured endpoint.","Verify expected TLS mode before sending credentials.","Use supported authentication without logging secrets.","Distinguish successful login or NOOP from acceptance and delivery of a real message."],
        "evidence":["TCP result","TLS mode","redacted SMTP response codes","delivery evidence if requested"],
        "caution":"Do not send test messages unless requested. Never request credentials in chat."
    }
}
GUIDE_NAMES=tuple(GUIDES)

def guide(topic):
    if topic not in GUIDES: raise ValueError("Unknown topic")
    return {"status":"ok","topic":topic,**deepcopy(GUIDES[topic]),"executes":False,"actual_measurements":False,"execution":"Use native tools with normal authorization; report observed facts separately."}
