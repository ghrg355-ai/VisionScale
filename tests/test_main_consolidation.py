"""Source-level consolidation checks; not a substitute for runtime integration."""
import ast
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_combined_application_registrations():
    tree = ast.parse((ROOT / "app.py").read_text())
    calls = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    for name in ("install_research_knowledge", "install_research_commands", "install_research_scheduler", "install_skill_proposals", "install_skill_tests", "install_skill_reviews", "install_skill_registry", "install_skill_versions", "install_skill_recovery", "create_preview_blueprint"):
        assert calls.count(name) == 1, name
    functions = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert {"research_worker_once", "research_schedule_tick", "vision_service_worker", "pwa_icon"} <= functions

class Template(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.scripts = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "script" and "src" in attrs:
            self.scripts.append(attrs["src"])

def test_combined_assistant_template():
    parser = Template()
    parser.feed((ROOT / "apps/assistant/templates/assistant.html").read_text())
    assert len(parser.ids) == len(set(parser.ids))
    assert {"mobile-nav-toggle", "mobile-nav-panel", "main-content", "messages", "research-message", "research-confirm", "skill-review", "skill-review-submit"} <= set(parser.ids)
    for script in ("assistant/js/assistant.js", "assistant/js/research.js", "assistant/js/skill-review.js", "shared/js/pwa.js"):
        assert parser.scripts.count("/static/" + script) == 1
        assert (ROOT / "apps/static" / script).is_file()
