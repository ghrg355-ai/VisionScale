"""Worker entry point; input must be a trusted staged file, not a client path."""
from pathlib import Path
from backend.services.media_preview import image_preview
from backend.services.media_video_preview import video_thumbnail
from backend.services.media_preview_clip import preview_clip

def create_preview(storage, owner, path, mime, *, kind="thumbnail"):
    storage.check_owner(owner)
    path = Path(path).resolve(strict=True)
    if not path.is_file() or not 0 < path.stat().st_size <= 64*1024*1024:
        raise ValueError("Invalid staged media")
    if mime in ("image/png","image/jpeg","image/webp") and kind=="thumbnail":
        with path.open("rb") as stream:
            result = image_preview(stream,mime)
        output_type = result["preview_type"]
    elif mime in ("video/mp4","video/webm"):
        if kind=="thumbnail":
            result = video_thumbnail(path,mime)
            output_type = result["preview_type"]
        elif kind=="clip":
            result = preview_clip(path,mime)
            output_type = result["content_type"]
        else:
            raise ValueError("Unsupported preview kind")
    else:
        raise ValueError("Unsupported media")
    data = result.pop("preview_bytes")
    key = storage.put(owner,output_type,data)
    return {"preview_id":key,"content_type":output_type,"metadata":result}
