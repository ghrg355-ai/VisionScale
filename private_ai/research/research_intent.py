"""Recognize explicit English/Bengali request prefixes without executing actions."""
import re
from .admin_commands import parse_command

PREFIXES = (
    ("skill-research", r"(?:research (?:how to )?(?:improve|develop) (?:the )?skill|স্কিল উন্নয়নের জন্য গবেষণা করুন)"),
    ("research", r"(?:research|search the internet for|research online|ইন্টারনেটে খুঁজুন|গবেষণা করুন|অনলাইনে গবেষণা করুন)"),
    ("knowledge", r"(?:search (?:stored |approved )?knowledge for|look up stored knowledge about|সংরক্ষিত জ্ঞান থেকে খুঁজুন)"),
)

def suggest_intent(message):
    if not isinstance(message,str) or not 1<=len(message)<=4010:
        raise ValueError("Invalid message")
    message=message.strip()
    if message.startswith("/"):
        parsed=parse_command(message)
        if parsed is None:
            return None
        return {**parsed,"origin":"explicit_command","confirmation_required":True}
    for command, prefix in PREFIXES:
        match=re.fullmatch(prefix+r"[ :：]+([^\r\n]+)",message,flags=re.IGNORECASE)
        if match:
            topic=match.group(1).strip()
            if not topic or len(topic)>4000:
                return None
            return {"command":command,"topic":topic,"origin":"natural_language",
                    "confirmation_required":True}
    return None
