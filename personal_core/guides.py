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

GUIDES.update({
    "dns": {"goal":"Separate resolver, name record and application connectivity issues.","checks":["Проверить доступность настроенного DNS и используемый резолвер.","Сравнить A/AAAA/CNAME для нужного имени, учитывать TTL.","Сравнить ответ на затронутом клиенте и контрольном узле.","Проверить нужный порт по полученному адресу, не подменяя имя в TLS."],"evidence":["resolver and client context","record type and TTL","redacted DNS response","endpoint reachability if relevant"],"caution":"Do not change DNS configuration or clear caches before recording evidence."},
    "https": {"goal":"Separate DNS, transport, TLS, HTTP responses and media delivery.","checks":["Проверить DNS с затронутого клиента.","Проверить доступность настроенного порта.","Сверить имя сертификата, цепочку и время клиента.","Проверить код ответа и перенаправления без раскрытия токенов.","Для HLS проверить получение плейлиста и обновление сегментов.","Для HLS проверить доступность актуального сегмента и воспроизведение."],"evidence":["client and network","redacted HTTP status","certificate validation result","manifest/segment status when relevant"],"caution":"Do not disable TLS validation or expose signed URLs; HTTP success alone does not establish video playback."},
    "wifi": {"goal":"Separate association, signal quality, local loss and upstream connectivity.","checks":["Проверить ассоциацию, диапазон и точку доступа.","Снять RSSI, SNR и загрузку канала, если доступны.","Сравнить потери и задержку до локального шлюза.","Сравнить доступность нужного сервиса с проводной сетью.","Сравнить повторные измерения в период сбоя."],"evidence":["band and AP","signal and channel metrics if available","local loss","wired comparison","disconnect timestamps"],"caution":"Do not change channel, bandwidth or restart the access point before recording baseline and obtaining approval."},
    "windows_app": {"goal":"Separate process startup, application response and system resource issues.","checks":["Проверить запущен ли нужный зарегистрированный процесс.","Проверить фактический отклик приложения, а не только PID.","Проверить свободное место и доступные показатели CPU/RAM.","Сопоставить время сбоя с подходящими событиями или журналом приложения.","Подтвердить состояние приложения после согласованного действия."],"evidence":["process status and time","application response","resource snapshot","redacted error or event ID"],"caution":"Do not terminate processes, restart services or clear logs without separate approval."},
    "clock": {"goal":"Separate incorrect system time, time-source reachability and media timestamps.","checks":["Сравнить время и часовой пояс затронутого узла с доверенным источником.","Проверить состояние синхронизации и доступность настроенного источника.","Зафиксировать смещение и повторяемость измерения.","Если проблема медийная, сравнить PTS/DTS и время приёма.","Проверить смещение и симптом после согласованного исправления."],"evidence":["UTC and timezone","sync source and offset","redacted timestamp evidence","repeat result"],"caution":"Do not set the clock, alter NTP configuration or change media processing automatically."},
})
GUIDE_NAMES=tuple(GUIDES)

def guide(topic):
    if topic not in GUIDES: raise ValueError("Unknown topic")
    return {"status":"ok","topic":topic,**deepcopy(GUIDES[topic]),"executes":False,"actual_measurements":False,"execution":"Use native tools with normal authorization; report observed facts separately."}
