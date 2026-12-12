"""Deterministic interpretation of caller-supplied diagnostic observations.

No host connections, credentials, command execution or automatic root-cause claims.
"""
import argparse
import json

STAGES={
    "rtsp":(
        ("tcp","TCP-доступность RTSP","Проверить TCP с принимающего узла."),
        ("negotiation","Согласование RTSP","Проверить согласование с источником; не выводить пароль."),
        ("stream_copy","Приём видеопотока","Выполнить ограниченный по времени тест stream-copy."),
        ("decode","Декодирование","Проверить декодирование и поддержку кодека."),
        ("playback","Воспроизведение","Проверить воспроизведение в целевом клиенте."),
    ),
    "republish":(
        ("source","Входной поток","Проверить чтение источника."),
        ("local_stream","Локальный поток","Проверить регистрацию живого потока на сервере."),
        ("transport","Транспорт до получателя","Проверить доступность настроенного адреса назначения."),
        ("republish","Состояние републикации","Проверить статус отправки и журнал ошибок."),
        ("receiver","Получатель","Проверить фактическое наличие видео у получателя."),
    ),
    "vpn":(
        ("transport","Транспорт","Проверить доступность настроенного VPN-сервера."),
        ("auth","Авторизация","Проверить результат авторизации без вывода секретов."),
        ("tunnel","Туннель","Проверить состояние туннеля."),
        ("route","Маршрут","Проверить маршрут до согласованного назначения."),
        ("dns","DNS","Проверить DNS с затронутого узла."),
        ("stability","Стабильность","Сравнить повторные измерения за подходящий интервал."),
    ),
    "smtp":(
        ("dns","DNS","Проверить разрешение имени настроенного SMTP-сервера."),
        ("tcp","TCP","Проверить доступность порта."),
        ("tls","TLS","Сверить режим TLS с конфигурацией сервера."),
        ("auth","Авторизация","Проверить механизм авторизации без публикации секрета."),
        ("acceptance","Приём сообщения","Если разрешена отправка теста, проверить ответ на приём сообщения."),
        ("delivery","Доставка","При необходимости подтвердить получение сообщения."),
    ),
}

STAGES.update({
    "dns": (
        ("resolver","DNS-сервер","Проверить доступность настроенного DNS и используемый резолвер."),
        ("record","DNS-запись","Сравнить A/AAAA/CNAME для нужного имени, учитывать TTL."),
        ("client","Результат на клиенте","Сравнить ответ на затронутом клиенте и контрольном узле."),
        ("endpoint","Доступность сервиса","Проверить нужный порт по полученному адресу, не подменяя имя в TLS."),
    ),
    "https": (
        ("dns","Разрешение имени","Проверить DNS с затронутого клиента."),
        ("tcp","TCP","Проверить доступность настроенного порта."),
        ("tls","TLS","Сверить имя сертификата, цепочку и время клиента."),
        ("http","HTTP-ответ","Проверить код ответа и перенаправления без раскрытия токенов."),
        ("manifest","Манифест HLS","Для HLS проверить получение плейлиста и обновление сегментов."),
        ("segments","Медиасегменты","Для HLS проверить доступность актуального сегмента и воспроизведение."),
    ),
    "wifi": (
        ("association","Подключение к точке","Проверить ассоциацию, диапазон и точку доступа."),
        ("signal","Радиоканал","Снять RSSI, SNR и загрузку канала, если доступны."),
        ("local_loss","Локальные потери","Сравнить потери и задержку до локального шлюза."),
        ("upstream","Внешний маршрут","Сравнить доступность нужного сервиса с проводной сетью."),
        ("stability","Стабильность","Сравнить повторные измерения в период сбоя."),
    ),
    "windows_app": (
        ("process","Процесс","Проверить запущен ли нужный зарегистрированный процесс."),
        ("response","Отклик приложения","Проверить фактический отклик приложения, а не только PID."),
        ("resources","Ресурсы","Проверить свободное место и доступные показатели CPU/RAM."),
        ("events","События","Сопоставить время сбоя с подходящими событиями или журналом приложения."),
        ("retest","Повторная проверка","Подтвердить состояние приложения после согласованного действия."),
    ),
    "clock": (
        ("clock","Системное время","Сравнить время и часовой пояс затронутого узла с доверенным источником."),
        ("source","Источник времени","Проверить состояние синхронизации и доступность настроенного источника."),
        ("offset","Смещение","Зафиксировать смещение и повторяемость измерения."),
        ("timestamps","Метки потока","Если проблема медийная, сравнить PTS/DTS и время приёма."),
        ("retest","Повторное измерение","Проверить смещение и симптом после согласованного исправления."),
    ),
})
VALUES=("pass","fail","unknown","not_applicable")
OPTIONAL={"rtsp":frozenset(),"republish":frozenset(),"vpn":frozenset(("dns",)),"smtp":frozenset(("acceptance","delivery"))}

OPTIONAL.update({
    "dns": frozenset(["endpoint"]),
    "https": frozenset(["tls","manifest","segments"]),
    "wifi": frozenset(["signal"]),
    "windows_app": frozenset(["events","retest"]),
    "clock": frozenset(["timestamps","retest"]),
})

def _topic(topic):
    if not isinstance(topic,str) or topic not in STAGES: raise ValueError("Unknown topic")
    return STAGES[topic]

def schema(topic):
    return {"topic":topic,"observations":[{"id":key,"label":label,"allowed":list(VALUES if key in OPTIONAL[topic] else VALUES[:3])} for key,label,_ in _topic(topic)],"requires_actual_observations":True,"executes":False}

def parse(text):
    if not isinstance(text,str) or len(text)>4096: raise ValueError("Invalid observations JSON")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result: raise ValueError("Duplicate observation")
            result[k]=v
        return result
    try: return json.loads(text,object_pairs_hook=unique)
    except (ValueError,RecursionError) as exc: raise ValueError("Invalid observations JSON") from exc

def assess(topic,observations):
    stages=_topic(topic)
    ids={key for key,_,_ in stages}
    if not isinstance(observations,dict) or set(observations)-ids: raise ValueError("Unknown observation")
    for key,value in observations.items():
        if not isinstance(value,str) or value not in VALUES: raise ValueError("Invalid observation value")
        if value=="not_applicable" and key not in OPTIONAL[topic]: raise ValueError("Required stage cannot be omitted")
    rows=[{"id":key,"label":label,"result":observations.get(key,"unknown"),"next_check":check} for key,label,check in stages]
    failed=[row["id"] for row in rows if row["result"]=="fail"]
    missing=[row["id"] for row in rows if row["result"]=="unknown"]
    skipped=[row["id"] for row in rows if row["result"]=="not_applicable"]
    # Independent observations can disagree (different time, path or endpoint).
    # Never infer that a later success proves an earlier stage succeeded.
    conflicts=[]
    prior_fail=[]
    for row in rows:
        if row["result"]=="fail": prior_fail.append(row["id"])
        elif row["result"]=="pass" and prior_fail:
            conflicts.append({"failed_before":list(prior_fail),"later_pass":row["id"]})
    if failed: status="reported_failure"
    elif missing: status="incomplete"
    else: status="reported_checks_passed"
    if conflicts:
        next_check="Сверить время, маршрут и узел измерений: результаты разных проверок могут не относиться к одной сессии."
    else:
        first=next((row for row in rows if row["result"] in ("unknown","fail")),None)
        next_check=first["next_check"] if first else None
    return {"topic":topic,"status":status,"stages":rows,"failed":failed,"missing":missing,"not_applicable":skipped,
            "consistency_review":conflicts,"next_check":next_check,"root_cause_confirmed":False,
            "independently_measured":False,"executes":False,
            "note":"Оценка только переданных наблюдений. Не подменяет измерения, не доказывает первопричину или восстановление услуги."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("topic",choices=STAGES)
    p.add_argument("--observations",help="JSON object of known stage IDs and statuses; omit to show schema")
    a=p.parse_args()
    try: result=schema(a.topic) if a.observations is None else assess(a.topic,parse(a.observations))
    except ValueError as exc: p.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
