"""Run inside a separate network-disabled resource-limited container."""
import json
import sys
from pathlib import Path
from backend.services.media_image_validation import validate_image
from backend.services.media_video_validation import validate_video

def main():
    if len(sys.argv)!=2:
        raise ValueError("Expected preview MIME")
    mime=sys.argv[1]
    path=Path("/verify/preview")
    if not 0<path.stat().st_size<=8*1024*1024:
        raise ValueError("Invalid preview size")
    if mime=="image/jpeg":
        with path.open("rb") as stream:
            meta=validate_image(stream,mime)
        if max(meta["width"],meta["height"])>480:
            raise ValueError("Oversized thumbnail")
    elif mime=="video/mp4":
        meta=validate_video(path,mime)
        if meta["width"]>640 or meta["height"]>360 or meta["duration"]>15.1 or meta["fps"]>24.1:
            raise ValueError("Invalid preview limits")
    else:
        raise ValueError("Unsupported preview")
    print(json.dumps(meta,allow_nan=False))

if __name__=="__main__":
    main()
