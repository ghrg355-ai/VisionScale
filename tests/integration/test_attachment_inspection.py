import io,os,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from PIL import Image
from pypdf import PdfWriter
from app import app,db
from tests.integration.test_document_parser import archive
H={"X-Vision-Request":"1"}
class IntakeInspectionTests(unittest.TestCase):
    def test_all_formats(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"VISION_DB":tmp+"/db","VISION_LOCAL_HTTP":"1"}):
            with closing(db()) as con,con:
                con.execute("INSERT INTO auth_accounts(username,password_hash,role) VALUES ('admin',?,'admin')",(generate_password_hash("test-password-123"),))
            c=app.test_client()
            self.assertEqual(c.post("/api/auth/login",headers=H,json={"username":"admin","password":"test-password-123"}).status_code,200)
            cid=c.post("/api/conversations",headers=H,json={"title":"Inspection"}).get_json()["id"]
            samples={"txt":b"hello","csv":b"a,b\n1,2"}
            for ext,path in [("docx","word/document.xml"),("xlsx","xl/workbook.xml"),("pptx","ppt/presentation.xml")]:
                samples[ext]=archive({"[Content_Types].xml":"<Types/>",path:"<root><t>Hello</t></root>"})
            for ext,fmt in [("png","PNG"),("jpg","JPEG")]:
                b=io.BytesIO();Image.new("RGB",(4,5)).save(b,format=fmt);samples[ext]=b.getvalue()
            b=io.BytesIO();pdf=PdfWriter();pdf.add_blank_page(width=100,height=100);pdf.write(b);samples["pdf"]=b.getvalue()
            for ext,data in samples.items():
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
