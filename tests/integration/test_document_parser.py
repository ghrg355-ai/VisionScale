import io,zipfile,unittest
from backend.services.document_inspection import inspect
def archive(parts):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,v in parts.items(): z.writestr(n,v)
    return b.getvalue()
class ParserTests(unittest.TestCase):
    def test_text_csv(self):
        self.assertEqual(inspect("a.txt",b"hello")["text"],"hello")
        self.assertEqual(inspect("a.csv",b"a,b\n1,2")["metadata"]["rows"],2)
        self.assertEqual(len(inspect("a.txt",b"x"*30000)["text"]),20000)
    def test_office(self):
        for ext,path in [("docx","word/document.xml"),("xlsx","xl/workbook.xml"),("pptx","ppt/presentation.xml")]:
            data=archive({"[Content_Types].xml":"<Types/>",path:"<root><t>Hello</t></root>"})
            self.assertEqual(inspect("a."+ext,data)["text"],"Hello")
        for extra in ["../bad","word/vbaProject.bin","word/embeddings/x"]:
            with self.assertRaises(ValueError): inspect("a.docx",archive({"[Content_Types].xml":"<Types/>","word/document.xml":"<root/>",extra:"x"}))
    def test_image_pdf(self):
        from PIL import Image
        from pypdf import PdfWriter
        for ext,fmt in [("png","PNG"),("jpg","JPEG")]:
            b=io.BytesIO();Image.new("RGB",(4,5)).save(b,format=fmt)
            self.assertEqual(inspect("a."+ext,b.getvalue())["metadata"]["width"],4)
        b=io.BytesIO();p=PdfWriter();p.add_blank_page(width=100,height=100);p.write(b)
        self.assertEqual(inspect("a.pdf",b.getvalue())["metadata"]["pages"],1)
        with self.assertRaises(ValueError): inspect("a.pdf",b"%PDF-fake")
