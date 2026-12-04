"""Fixed personality identities; permission authority remains in admin_hierarchy."""
from dataclasses import dataclass
from types import MappingProxyType
from private_ai.models.private_ai import generation_payload


@dataclass(frozen=True)
class Personality:
    id: str
    label: str
    style: str
    expression: str


PERSONALITIES = MappingProxyType({
    "male": Personality(
        "male", "Male AI", "Lead with a concise plan and then explain alternatives.",
        "Use direct phrasing and a steady rhythm; express warmth through concrete encouragement.",
    ),
    "female": Personality(
        "female", "Female AI", "Lead with relevant context and then explain a concise plan.",
        "Use conversational transitions and a varied rhythm; express warmth by acknowledging the situation.",
    ),
})


def resolve(personality_id):
    if type(personality_id) is not str or personality_id not in PERSONALITIES:
        raise ValueError("Unknown personality")
    return PERSONALITIES[personality_id]


def model_payload(personality_id, prompt, model, stream=False):
    """Construct local model input; never grants authority or starts execution."""
    profile = resolve(personality_id)
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt required")
    if not isinstance(model, str) or not model.strip() or type(stream) is not bool:
        raise ValueError("Invalid model configuration")
    payload = generation_payload(prompt, model, stream)
    payload["system"] = (
        f"You are {profile.label}, a personality of Central Private AI. {profile.style} "
        "Both personalities have equal capabilities. Use evidence, acknowledge uncertainty, "
        "and respect the human Main Admin's authority. Never claim to grant permissions, "
        "approve updates or execute actions without the external authorization gateway."
    )
    if "format" not in payload:
        payload["system"] += (
            " Expressive style for free-form replies: " + profile.expression +
            " Use a calm, neutral tone by default. Both profiles can be neutral, warm, excited, "
            "empathetic, reassuring, or serious. Adapt to the conversation and honor an explicit "
            "tone request, including a request to stay neutral. Do not stereotype by gender, "
            "infer private emotional states, or claim to have feelings. Tone must never alter "
            "facts, uncertainty, permissions, required approvals, or tool access."
        )
    return payload


def registry(con, model, capabilities):
    """Read one shared policy snapshot, not an execution authorization or lease."""
    rows = con.execute(
        "SELECT a.enabled,c.paused,p.capability,p.enabled "
        "FROM ai_admin_identity a CROSS JOIN ai_control c "
        "LEFT JOIN ai_admin_permissions p ON 1=1 WHERE a.id=1 AND c.id=1"
    ).fetchall()
    active = bool(rows and rows[0][0] == 1 and rows[0][1] == 0)
    recorded = {row[2]: row[3] == 1 for row in rows}
    return {
        "identity": "central_private_ai",
        "personalities": [{"id": p.id, "label": p.label, "style": p.style}
                          for p in PERSONALITIES.values()],
        "shared_policy": {
            "model": model, "enabled": active,
            "delegated_permissions": {key: active and recorded.get(key, False)
                                      for key in sorted(set(capabilities))},
            "approval_required": True,
            "execution_authorized": False,
        },
    }
