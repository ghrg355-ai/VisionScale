"""Render bounded plain text, never execute model output."""
import io,csv,json
from xml.sax.saxutils import escape
FORMATS={"pdf":"application/pdf","docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document","xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","pptx":"application/vnd.openxmlformats-officedocument.presentationml.presentation","txt":"text/plain","csv":"text/csv","json":"application/json"}
def render(fmt,title,body,source):
    if fmt not in FORMATS or not isinstance(body,str) or not body.strip() or len(body)>16000: raise ValueError("Invalid content")
    body="".join(c for c in body if c in "\n\t" or ord(c)>=32 and not 0xD800<=ord(c)<=0xDFFF and ord(c) not in (0xFFFE,0xFFFF))
    lines=[title,*body.splitlines(), "Source: "+source]
    out=io.BytesIO()
    if fmt=="txt": return "\n".join(lines).encode()
    if fmt=="json": return json.dumps({"title":title,"content":body,"source":source},ensure_ascii=False).encode()
    if fmt=="csv":
        s=io.StringIO(newline="")
        w=csv.writer(s)
        for line in lines: w.writerow(["'"+line if line.lstrip().startswith(("=","+","-","@")) or line.startswith(("\t","\r")) else line])
        return s.getvalue().encode()
    if fmt=="pdf":
        from reportlab.platypus import SimpleDocTemplate,Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        styles=getSampleStyleSheet()
        SimpleDocTemplate(out).build([Paragraph(escape(line),styles["BodyText"]) for line in lines])
    elif fmt=="docx":
        from docx import Document
        d=Document();d.add_heading(title,0)
        for line in lines[1:]: d.add_paragraph(line)
        d.save(out)
    elif fmt=="xlsx":
        from openpyxl import Workbook
        w=Workbook();s=w.active
        for i,line in enumerate(lines,1):
            cell=s.cell(i,1,line);cell.data_type="s"
        s.column_dimensions["A"].width=80;w.save(out)
    elif fmt=="pptx":
        from pptx import Presentation
        from pptx.util import Pt
        p=Presentation()
        for i in range(0,len(body),650):
            slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text=title
            frame=slide.placeholders[1].text_frame;frame.text=body[i:i+650]
            for para in frame.paragraphs:
                for run in para.runs: run.font.size=Pt(18)
        slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text="Source";slide.placeholders[1].text=source;p.save(out)
    return out.getvalue()
