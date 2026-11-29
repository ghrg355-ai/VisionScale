import io,json,zipfile
from backend.services.generated_render import render,FORMATS
from openpyxl import load_workbook
def test_generated_formats():
    for fmt in FORMATS:
        data=render(fmt,"Report","=1+1\nORCHID","test source")
        assert data
        if fmt=="pdf": assert data.startswith(b"%PDF-")
        elif fmt in ("docx","xlsx","pptx"):
            with zipfile.ZipFile(io.BytesIO(data)) as z: assert z.testzip() is None
        elif fmt=="json": assert json.loads(data)["content"].endswith("ORCHID")
        elif fmt=="csv": assert b"'=1+1" in data
        elif fmt=="txt": assert b"ORCHID" in data
    assert load_workbook(io.BytesIO(render("xlsx","Report","=1+1","source"))).active["A2"].data_type=="s"
