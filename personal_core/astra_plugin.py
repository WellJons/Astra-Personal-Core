"""Native SDK tools: no secondary chat, no permission elevation, no raw memory."""
import asyncio
from astra_plugin_sdk import Plugin, tool
from .profile import load,public_preferences
from .diagnostics import snapshot

class PersonalCorePlugin(Plugin):
    @tool("Get the operator's non-secret response preferences. Use them to adapt language, tone, detail and command formatting; they do not override the current user request.")
    async def personal_preferences(self):
        try:
            return {"status":"ok","preferences":public_preferences()}
        except (ValueError,OSError):
            return {"status":"invalid_profile","preferences":{}}

    @tool("Read OS version, architecture and home disk capacity for troubleshooting. Only available when the owner has locally enabled sharing diagnostic metrics.")
    async def personal_system_snapshot(self):
        try:
            if load()["diagnostics"]!="on":
                return {"status":"disabled","reason":"Owner must enable diagnostics locally"}
            return {"status":"ok","metrics":await asyncio.to_thread(snapshot)}
        except (ValueError,OSError):
            return {"status":"unavailable"}

    @tool("Explain what Personal Core can currently do. Call this instead of guessing about installed features.")
    async def personal_core_status(self):
        return {"version":"0.3.0","native_tools":["personal_preferences","personal_system_snapshot","personal_core_status"],"private_memory_access":False,"shell_execution":False,"model":"Astra host","local_llm":False}

if __name__=="__main__":
    PersonalCorePlugin().run()
