"""Deterministic intent suggestions, never authorization or execution."""
import re
from private_ai.core.central_intelligence import classify
COMMANDS = (
    ("update", r"^(?:please\s+)?(?:update|upgrade|improve)\s+(?:your|yourself|the system|visionScale)\b"),
    ("correction", r"^(?:please\s+)?(?:fix|correct|repair)\s+(?:your|yourself|the system)\b"),
    ("learning", r"^(?:please\s+)?(?:learn|remember|memorize)\b"),
    ("automation", r"^(?:please\s+)?(?:automate|schedule|run every)\b"),
    ("multimedia", r"^(?:please\s+)?(?:generate|create|render|edit)\s+(?:an?\s+|the\s+)?(?:image|video|movie|music|voice|animation|photo)\b"),
)
DEPARTMENTS={"update":"Self Improvement","correction":"Self Correction","learning":"Learning","automation":"Automation","multimedia":"Multimedia"}
def interpret(prompt):
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2000:
        raise ValueError("Invalid instruction")
    for kind,pattern in COMMANDS:
        if re.search(pattern,prompt.strip(),re.I):
            return {"intent":kind,"department":DEPARTMENTS[kind],"confirmation_required":True,"execution_enabled":False}
    return {"intent":"chat","department":classify(prompt),"confirmation_required":False,"execution_enabled":False}
