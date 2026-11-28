"""Bounded document schema; model content is data, not executable instructions."""
import io,json,csv,math
from xml.sax.saxutils import escape
def validate(raw):
    d=json.loads(raw)
    def text(v,n):
        return isinstance(v,str) and len(v)<=n and all(ord(c)>=32 or c in "\n\t" for c in v) and not any(0xD800<=ord(c)<=0xDFFF or ord(c) in (65534,65535) for c in v)
    if not isinstance(d,dict) or set(d)!={"sections"} or not isinstance(d["sections"],list) or not 1<=len(d["sections"])<=12: raise ValueError("Invalid sections")
    for s in d["sections"]:
        if not isinstance(s,dict) or set(s)!={"heading","paragraphs","rows","sum_columns"} or not text(s["heading"],80) or not s["heading"].strip(): raise ValueError("Invalid heading")
        if not isinstance(s["paragraphs"],list) or len(s["paragraphs"])>20 or not all(text(p,1000) for p in s["paragraphs"]): raise ValueError("Invalid paragraphs")
        rows=s["rows"]
        if not isinstance(rows,list) or len(rows)>100: raise ValueError("Invalid rows")
        width=len(rows[0]) if rows and isinstance(rows[0],list) else 0
        if rows and not 1<=width<=8: raise ValueError("Invalid width")
        for row in rows:
            if not isinstance(row,list) or len(row)!=width or not all(text(v,200) or type(v) in (int,float) and abs(v)<=1e12 for v in row): raise ValueError("Invalid cell")
        cols=s["sum_columns"]
        if not isinstance(cols,list) or len(cols)>8 or any(type(i) is not int or not 0<=i<width for i in cols) or len(set(cols))!=len(cols): raise ValueError("Invalid totals")
        for i in cols:
            if len(rows)<2 or any(type(row[i]) not in (int,float) for row in rows[1:]): raise ValueError("Non-numeric total")
    return d
def render_structured(fmt,title,raw,source):
    d=validate(raw);out=io.BytesIO()
    sections=d["sections"]
    if fmt=="json": return json.dumps({"title":title,**d,"source":source},ensure_ascii=False).encode()
    if fmt=="txt": return ("\n".join([title]+[line for s in sections for line in [s["heading"],*s["paragraphs"],*[" | ".join(map(str,row)) for row in s["rows"]]]]+[source])).encode()
    if fmt=="csv":
        buf=io.StringIO(newline="");w=csv.writer(buf)
        def safe(v): return "'"+v if isinstance(v,str) and (v.lstrip().startswith(("=","+","-","@")) or v.startswith(("\t","\r"))) else v
        for s in sections:
            w.writerow([safe(s["heading"])])
            for p in s["paragraphs"]: w.writerow([safe(p)])
            for row in s["rows"]: w.writerow([safe(v) for v in row])
        w.writerow([safe(source)]);return buf.getvalue().encode()
    if fmt=="docx":
        from docx import Document
        from docx.oxml.ns import qn
        doc=Document()
        style=doc.styles["Normal"];style.font.name="Noto Sans"
        style.element.get_or_add_rPr().rFonts.set(qn("w:cs"),"Nirmala UI")
        doc.add_heading(title,0)
        for s in sections:
            doc.add_heading(s["heading"],1)
            for p in s["paragraphs"]: doc.add_paragraph(p)
            if s["rows"]:
                table=doc.add_table(rows=0,cols=len(s["rows"][0]));table.style="Table Grid"
                for row in s["rows"]:
                    for cell,v in zip(table.add_row().cells,row): cell.text=str(v)
        doc.add_paragraph(source);doc.save(out)
    elif fmt=="xlsx":
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter
        book=Workbook();book.remove(book.active)
        for i,s in enumerate(sections,1):
            ws=book.create_sheet("Section "+str(i))
            def add(row):
                ws.append(row)
                for cell in ws[ws.max_row]:
                    if isinstance(cell.value,str): cell.data_type="s"
                    cell.font=Font(name="Nirmala UI")
            add([s["heading"]])
            for p in s["paragraphs"]: add([p])
            start=ws.max_row+1
            for row in s["rows"]: add(row)
            end=ws.max_row
            if s["sum_columns"]:
                for col in s["sum_columns"]:
                    letter=get_column_letter(col+1)
                    ws.cell(end+1,col+1,"=SUM("+letter+str(start+1)+":"+letter+str(end)+")")
            add([source])
        book.save(out)
    elif fmt=="pptx":
        from pptx import Presentation
        from pptx.util import Pt
        p=Presentation()
        for s in sections:
            lines=s["paragraphs"]+[" | ".join(map(str,row)) for row in s["rows"]]
            for line in lines or [""]:
                for i in range(0,max(1,len(line)),500):
                    slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text=s["heading"];frame=slide.placeholders[1].text_frame;frame.text=line[i:i+500]
                    for para in frame.paragraphs:
                        for run in para.runs: run.font.name="Nirmala UI";run.font.size=Pt(18)
        slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text="Source";slide.placeholders[1].text=source;p.save(out)
    elif fmt=="pdf":
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        styles=getSampleStyleSheet()
        # Fail closed rather than silently generate broken Indic glyphs.
        if any(ord(ch)>255 for ch in title+raw): raise ValueError("Unicode PDF font configuration required")
        story=[Paragraph(escape(title),styles["Title"])]
        for s in sections:
            story.append(Paragraph(escape(s["heading"]),styles["Heading1"]))
            story.extend(Paragraph(escape(p),styles["BodyText"]) for p in s["paragraphs"])
            if s["rows"]:
                table=Table([[Paragraph(escape(str(v)),styles["BodyText"]) for v in row] for row in s["rows"]],colWidths=[450/len(s["rows"][0])]*len(s["rows"][0]),repeatRows=1)
                table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.5,colors.grey)]));story.append(table)
        story.append(Paragraph(escape(source),styles["BodyText"]));SimpleDocTemplate(out).build(story)
    else: raise ValueError("Invalid format")
    return out.getvalue()
