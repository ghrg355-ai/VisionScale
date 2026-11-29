"""Explicit research commands; no implicit network or skill execution."""
from .multi_source import collect_research

def parse_command(message):
    if not isinstance(message,str) or len(message)>4010:
        raise ValueError("Invalid command")
    command, separator, argument = message.strip().partition(" ")
    if command not in ("/research", "/knowledge", "/skill-research"):
        return None
    argument = argument.strip()
    if not separator or not argument or len(argument)>4000:
        raise ValueError("Command requires a topic")
    return {"command":command[1:], "topic":argument}

def dispatch_command(message, *, provider=None, fetcher=None, allow_network=False,
                     knowledge_lookup=None):
    parsed=parse_command(message)
    if parsed is None:
        raise ValueError("Unknown research command")
    if parsed["command"]=="knowledge":
        if not callable(knowledge_lookup):
            raise ValueError("Knowledge lookup unavailable")
        if len(parsed["topic"])>500:
            raise ValueError("Knowledge query too long")
        return {"kind":"knowledge", "entries":knowledge_lookup(parsed["topic"])}
    if allow_network is not True or provider is None or not callable(fetcher):
        raise PermissionError("Explicit network authorization and retrieval worker required")
    report=collect_research(parsed["topic"],provider,fetcher=fetcher,limit=5)
    return {"kind":parsed["command"],"report":report,"status":"draft",
            "approval_required":True,"skill_installation_allowed":False,
            "knowledge_promotion_allowed":False}
