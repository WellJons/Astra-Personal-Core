"""Combine existing evidence, guidance and optionally published historical lessons."""
import sqlite3
from .evidence import assess, parse, schema
from .guides import guide
from .knowledge import search_published

def diagnostic_context(topic, observations_json="{}", scope="work", lesson_query=""):
    if scope not in ("work","development"):
        raise ValueError("Invalid diagnostic scope")
    if not isinstance(lesson_query,str) or len(lesson_query)>200:
        raise ValueError("Invalid lesson query")
    assessment=assess(topic,parse(observations_json))
    result={"status":"ok","topic":topic,"scope":scope,
            "assessment":assessment,"schema":schema(topic),"guide":guide(topic),
            "history":{"status":"not_requested","matches":[]},
            "executes":False,"network_called":False,"root_cause_confirmed":False,
            "note":"Use reported observations first. Historical lessons are reference only. Do not repeat passed checks without a reason or infer recovery. Keep credentials and client identifiers out of lesson_query."}
    if lesson_query.strip():
        try:
            history=search_published(scope,lesson_query)
            result["history"]={**history,"status":"ok"}
        except (ValueError,OSError,RuntimeError,sqlite3.Error):
            result["history"]={"status":"unavailable","matches":[]}
    return result
