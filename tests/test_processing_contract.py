import pytest
from multimedia.processing_contract import validate_request

BASE = dict(kind="image", operation="resize", format="png", width=800, height=600)

def test_contract_does_not_grant_authority():
    assert validate_request(BASE)["execution_authorized"] is False

@pytest.mark.parametrize("changes", [
    {"kind": []}, {"operation": "shell"}, {"format": "mp4"},
    {"width": True}, {"height": 0}, {"width": 12000, "height": 12000},
    {"execution_authorized": True}, {"kind": "video", "format": "mp4", "width": 4000},
])
def test_reject_invalid_request(changes):
    with pytest.raises(ValueError):
        validate_request(dict(BASE, **changes))

def test_video_request():
    assert validate_request(dict(BASE, kind="video", format="mp4", width=1920, height=1080))["kind"] == "video"
