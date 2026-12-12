"""Native SDK tools: no secondary chat, no permission elevation, no raw memory."""
import asyncio
from astra_plugin_sdk import Plugin, tool
from .profile import load,public_preferences
from .diagnostics import snapshot
from .plans import describe, CATALOG
from .runbooks import plan as ssh_plan, RUNBOOKS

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

    @tool("List available reviewed diagnostic scenarios. This is a preview only, not permission to execute commands. Select a scenario appropriate to the user's task.")
    async def personal_diagnostic_catalog(self):
        return {"local":[describe(name) for name in sorted(CATALOG)],"ssh":[{"name":name,"step_count":len(RUNBOOKS[name]),"operator_only":True} for name in sorted(RUNBOOKS)],"executes":False}

    @tool("Preview one named diagnostic scenario: local-health, linux-health, or linux-network. No commands run and no SSH connection is made.")
    async def personal_diagnostic_preview(self, name: str):
        if name in CATALOG:
            return {"status":"ok","preview":describe(name),"executes":False}
        if name in RUNBOOKS:
            return {"status":"ok","preview":ssh_plan(name),"executes":False}
        return {"status":"unknown_scenario","executes":False}

    @tool("Explain what Personal Core can currently do. Call this instead of guessing about installed features.")
    async def personal_core_status(self):
        return {"version":"0.4.0","native_tools":["personal_preferences","personal_system_snapshot","personal_core_status","personal_diagnostic_catalog","personal_diagnostic_preview"],"private_memory_access":False,"shell_execution":False,"model":"Astra host","local_llm":False}

if __name__=="__main__":
    PersonalCorePlugin().run()
