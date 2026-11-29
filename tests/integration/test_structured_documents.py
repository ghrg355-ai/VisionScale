import io,json,pytest
from openpyxl import load_workbook
from backend.services.structured_documents import validate,render_structured
def test_structured_formats():
    raw=json.dumps({"sections":[{"heading":"Sales","paragraphs":["Report"],"rows":[["Item","Amount"],["=BAD",10],["B",20]],"sum_columns":[1]}]})
    for fmt in ("pdf","docx","xlsx","pptx","txt","csv","json"): assert render_structured(fmt,"Report",raw,"source")
    ws=load_workbook(io.BytesIO(render_structured("xlsx","Report",raw,"source"))).active
    assert ws["A4"].data_type=="s"
    assert ws["B6"].value=="=SUM(B4:B5)"
    with pytest.raises(ValueError): validate('{"sections":[{"heading":"x","paragraphs":[],"rows":[["x"]],"sum_columns":[99]}]}')
    with pytest.raises(ValueError): validate('{"sections":[],"execute":"command"}')
