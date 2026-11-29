"""Local bounded inspection child. Never opens archive members on disk."""
import io,os,re,sys,json,csv,zipfile,resource,stat
from pathlib import PurePosixPath
MAX=20000

def office(data,ext):
    from defusedxml.ElementTree import fromstring
    roots={".docx":"word/document.xml",".xlsx":"xl/workbook.xml",".pptx":"ppt/presentation.xml"}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        if len(infos)>500 or sum(i.file_size for i in infos)>32*1024*1024: raise ValueError()
        names=set()
        for i in infos:
            n=i.filename
            if n in names or n.startswith("/") or "\\" in n or ".." in PurePosixPath(n).parts or ":" in n or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1 or i.compress_type not in (0,8) or i.file_size>8*1024*1024 or i.file_size>100*max(1,i.compress_size): raise ValueError()
            if any(x in n.lower() for x in ("vbaproject","/embeddings/","/activex/","/externallinks/")): raise ValueError()
            names.add(n)
        if roots[ext] not in names or "[Content_Types].xml" not in names: raise ValueError()
        for n in names:
            if n.endswith(".rels"):
                root=fromstring(z.read(n))
                if any(e.get("TargetMode","").lower()=="external" for e in root.iter()): raise ValueError()
        parts=[roots[ext]]
        if ext==".xlsx": parts+=sorted(n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",n) or n=="xl/sharedStrings.xml")
        if ext==".pptx": parts+=sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml",n))
        chunks=[];count=0
        for n in parts[:100]:
            root=fromstring(z.read(n))
            for e in root.iter():
                if e.tag.rsplit("}",1)[-1] in ("t","v") and e.text and count<MAX:
                    value=e.text[:MAX-count];chunks.append(value);count+=len(value)+1
        return {"text":"\n".join(chunks)[:MAX],"metadata":{"parts":len(parts),"archive_members":len(infos)}}
def parse(ext,data):
    if ext in (".docx",".xlsx",".pptx"): return office(data,ext)
    if ext in (".txt",".csv"):
        text=data.decode("utf-8")
        if "\x00" in text: raise ValueError()
        meta={}
        if ext==".csv":
            csv.field_size_limit(65536)
            rows=csv.reader(io.StringIO(text),strict=True)
            meta={"rows":0,"max_columns":0}
            for row in rows:
                meta["rows"]+=1;meta["max_columns"]=max(meta["max_columns"],len(row))
                if meta["rows"]>100000 or len(row)>1024: raise ValueError()
        return {"text":text[:MAX],"metadata":meta}
    if ext==".pdf":
        from pypdf import PdfReader
        p=PdfReader(io.BytesIO(data),strict=True)
        if p.is_encrypted or len(p.pages)>100: raise ValueError()
        return {"text":"\n".join((page.extract_text() or "")[:MAX] for page in p.pages)[:MAX],"metadata":{"pages":len(p.pages)}}
    if ext in (".png",".jpg",".jpeg"):
        from PIL import Image
        Image.MAX_IMAGE_PIXELS=20000000
        with Image.open(io.BytesIO(data), formats=["PNG" if ext==".png" else "JPEG"]) as im:
            if im.format!=("PNG" if ext==".png" else "JPEG") or im.width*im.height>20000000: raise ValueError()
            meta={"width":im.width,"height":im.height,"format":im.format}
            im.verify()
        return {"text":"","metadata":meta}
    raise ValueError()
def normalize_image(ext, data):
    from PIL import Image, ImageOps

    formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}
    Image.MAX_IMAGE_PIXELS = 20_000_000
    with Image.open(io.BytesIO(data), formats=[formats[ext]]) as source:
        if source.width * source.height > 20_000_000 or getattr(source, "n_frames", 1) != 1:
            raise ValueError("Unsupported image")
        oriented = ImageOps.exif_transpose(source)
        oriented.thumbnail((768, 768))
        pixels = oriented.convert("RGBA")
        sanitized = Image.new("RGB", pixels.size, "white")
        sanitized.paste(pixels, mask=pixels.getchannel("A"))
        sanitized.save(sys.stdout.buffer, format="PNG")


if __name__=="__main__":
    # Defense in depth: prevent privilege elevation and deny Python-level networking
    # and process creation. This is not a native-code sandbox.
    import ctypes
    if ctypes.CDLL(None,use_errno=True).prctl(38,1,0,0,0)!=0: sys.exit(2)
    def guard(event,args):
        if event.startswith("socket.") or event in ("subprocess.Popen","os.system","os.exec","os.posix_spawn","os.fork","os.forkpty"):
            raise PermissionError("Parser operation denied")
    sys.addaudithook(guard)
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    try:
        data=sys.stdin.buffer.read(5*1024**2+1)
        if len(data)>5*1024**2: raise ValueError()
        if len(sys.argv) == 3 and sys.argv[2] == "--visual":
            normalize_image(sys.argv[1], data)
        else:
            print(json.dumps(parse(sys.argv[1],data)))
    except Exception: sys.exit(2)
