import io,os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from PIL import Image
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches
from reportlab.pdfgen.canvas import Canvas
from app import app,db
H={"X-Vision-Request":"1"}
SAMPLE_TEXT = "VisionScale analysis sample"


def document_samples():
    docx = Document()
    docx.add_paragraph(SAMPLE_TEXT)
    xlsx = Workbook()
    xlsx.active["A1"] = SAMPLE_TEXT
    pptx = Presentation()
    slide = pptx.slides.add_slide(pptx.slide_layouts[6])
    slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text = SAMPLE_TEXT

    samples = {"txt": SAMPLE_TEXT.encode(), "csv": f"label,value\n{SAMPLE_TEXT},1".encode()}
    for extension, document in (("docx", docx), ("xlsx", xlsx), ("pptx", pptx)):
        buffer = io.BytesIO()
        document.save(buffer)
        samples[extension] = buffer.getvalue()

    buffer = io.BytesIO()
    pdf = Canvas(buffer)
    pdf.drawString(72, 720, SAMPLE_TEXT)
    pdf.save()
    samples["pdf"] = buffer.getvalue()

    for extension, image_format in (("png", "PNG"), ("jpg", "JPEG")):
        buffer = io.BytesIO()
        Image.new("RGB", (4, 5)).save(buffer, format=image_format)
        samples[extension] = buffer.getvalue()

    return samples


class IntakeInspectionTests(unittest.TestCase):
    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            with closing(db()) as con,con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
                con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",headers=H,json={"username":"admin","password":"test-password-123"}).status_code,200)
            cid=c.post("/api/conversations",headers=H,json={"title":"Inspection"}).get_json()["id"]
            for ext,data in document_samples().items():
                with self.subTest(ext=ext):
                    response=c.post("/api/attachments",headers=H,data={"conversation_id":cid,"file":(io.BytesIO(data),"sample."+ext)})
                    self.assertEqual(response.status_code,201)
                    aid=response.get_json()["id"]
                    url="/api/attachments/"+aid+"/inspect"
                    self.assertEqual(c.post(url,headers=H,json={}).status_code,409)
                    with patch("backend.services.malware_scan.scan",return_value="clean"):
                        self.assertEqual(c.post(url.rsplit("/",1)[0]+"/scan",headers=H,json={"confirmed":True}).status_code,200)
                    result=c.post(url,headers=H,json={})
                    self.assertEqual(result.status_code,200)
                    self.assertEqual(result.get_json()["status"],"quarantined")
                    self.assertEqual(app.test_client().post(url,headers=H,json={}).status_code,401)
                    with closing(db()) as con:
                        self.assertTrue(con.execute("SELECT 1 FROM attachment_audit WHERE attachment_id=? AND event='inspected'",(aid,)).fetchone())

                    attachment_url = url.removesuffix("/inspect")
                    grant = c.post(
                        f"{attachment_url}/authorize-analysis",
                        headers=H,
                        json={"confirm_reviewed_text": True},
                    )
                    self.assertEqual(grant.status_code, 200, grant.get_json())
                    with patch(
                        "backend.controllers.document_analysis.generate",
                        return_value=SAMPLE_TEXT,
                    ) as generate:
                        analysis = c.post(
                            f"{attachment_url}/analyze",
                            headers=H,
                            json={"token": grant.get_json()["token"], "mode": "summary", "question": ""},
                        )

                    if ext in ("png", "jpg"):
                        self.assertEqual(analysis.status_code, 422, analysis.get_json())
                        generate.assert_not_called()
                    else:
                        self.assertEqual(analysis.status_code, 200, analysis.get_json())
                        generate.assert_called_once()
                        self.assertIn(SAMPLE_TEXT, generate.call_args.args[0])
                        self.assertEqual(analysis.get_json()["conversation_id"], cid)
                        self.assertEqual(analysis.get_json()["answer"], SAMPLE_TEXT)
