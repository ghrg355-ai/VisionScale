from io import BytesIO
import pytest
from PIL import Image
from multimedia.image_budget import compress_to_budget


def fixture():
    out = BytesIO()
    Image.effect_noise((64,64), 80).convert("RGB").save(out, format="PNG")
    return out.getvalue()


def spec(fmt):
    return dict(kind="image",operation="compress",format=fmt,width=64,height=64)

@pytest.mark.parametrize("fmt", ["jpeg", "webp", "png"])
def test_budget_success(fmt):
    result=compress_to_budget(fixture(),spec(fmt),30000)
    assert result["output_bytes"] <= 30000
    assert result["target_met"] is True
    assert result["width"] == 64

@pytest.mark.parametrize("fmt", ["jpeg", "webp", "png"])
def test_impossible_budget(fmt):
    with pytest.raises(ValueError,match="not achievable"):
        compress_to_budget(fixture(),spec(fmt),1)

@pytest.mark.parametrize("target", [True, 0, -1, 33554433])
def test_bad_target(target):
    with pytest.raises(ValueError,match="Invalid target"):
        compress_to_budget(fixture(),spec("jpeg"),target)
