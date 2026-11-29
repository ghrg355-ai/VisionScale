import io,json
from pypdf import PdfReader
from backend.services.structured_documents import render_structured
from backend.services.pdf_fonts import provision
from reportlab.pdfbase import pdfmetrics
def test_indic_pdf():
    provision()
    for name in ("Latin","Bengali","Hindi"):
        assert pdfmetrics.getFont("Vision"+name).shapable
    raw=json.dumps({"sections":[{"heading":"বাংলা हिन्दी English","paragraphs":["বাংলা যুক্তাক্ষর","हिन्दी क्षत्रिय","English report"],"rows":[["বাংলা","हिन्दी"],["শিক্ষা","शिक्षा"]],"sum_columns":[]}]},ensure_ascii=False)
    pdf=PdfReader(io.BytesIO(render_structured("pdf","Report",raw,"source")))
    assert len(pdf.pages)>=1
    fonts=pdf.pages[0]["/Resources"]["/Font"].get_object()
    names=[str(f.get_object().get("/BaseFont","")) for f in fonts.values()]
    assert any("Bengali" in n for n in names)
    assert any("Devanagari" in n for n in names)

def test_indic_raster(tmp_path):
    import subprocess
    from PIL import Image,ImageChops
    from reportlab.pdfbase.ttfonts import shapeStr
    provision()
    for name,word in (("Bengali","শিক্ষা"),("Hindi","क्षत्रिय")):
        shaped=shapeStr(word,"Vision"+name,20)
        assert hasattr(shaped,"__shapeData__")
        raw=json.dumps({"sections":[{"heading":word,"paragraphs":[word],"rows":[],"sum_columns":[]}]},ensure_ascii=False)
        path=tmp_path/(name+".pdf")
        path.write_bytes(render_structured("pdf","Report",raw,"source"))
        prefix=tmp_path/name
        subprocess.run(["pdftoppm","-f","1","-l","1","-r","150","-png",str(path),str(prefix)],check=True,timeout=20)
        with Image.open(str(prefix)+"-1.png") as image:
            gray=image.convert("L")
            assert ImageChops.difference(gray,Image.new("L",gray.size,255)).getbbox()
