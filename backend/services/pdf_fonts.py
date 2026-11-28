"""Provisioned Noto fonts and script-aware ReportLab paragraphs."""
import os,threading
from xml.sax.saxutils import escape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
lock=threading.Lock()
FONTS={"Latin":"NotoSans-Regular.ttf","Bengali":"NotoSansBengali-Regular.ttf","Hindi":"NotoSansDevanagari-Regular.ttf"}
def provision():
    with lock:
        for name,file in FONTS.items():
            alias="Vision"+name
            if alias not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(alias,os.path.join(os.environ.get("VISION_FONT_DIR","/usr/share/fonts/truetype/noto"),file),shapable=True))
def script(ch):
    n=ord(ch)
    if 0x980<=n<=0x9ff: return "Bengali"
    if 0x900<=n<=0x97f: return "Hindi"
    if n<256: return "Latin"
    if n in (0x200c,0x200d): return None
    raise ValueError("Unsupported PDF script")
def paragraph(text,style):
    provision()
    runs=[]
    for ch in text:
        name=script(ch) or (runs[-1][0] if runs else "Latin")
        if runs and runs[-1][0]==name: runs[-1][1]+=ch
        else: runs.append([name,ch])
    style=style.clone(style.name+"Vision",fontName="VisionLatin",shaping=True)
    return Paragraph("".join('<font name="Vision'+name+'">'+escape(value)+'</font>' for name,value in runs),style)
