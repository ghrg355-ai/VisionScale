"""Exercise the deployed staging file pipeline over HTTP from the app container."""
import hashlib
import io
import json
import os
import secrets
import tempfile
from contextlib import closing
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

from PIL import Image, ImageDraw, ImageFont
from werkzeug.security import generate_password_hash

from app import db
from database.recovery import copy_database

BASE = "http://127.0.0.1:8000"


def call(client, path, expect, *, method="GET", payload=None, multipart=None):
    headers = {"X-Vision-Request": "1"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    if multipart is not None:
        boundary = "visionscale-" + secrets.token_hex(12)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        body = multipart.replace(b"BOUNDARY", boundary.encode())
    try:
        response = client.open(Request(BASE + path, body, headers, method=method), timeout=165)
    except HTTPError as error:
        response = error
    with closing(response):
        data = response.read()
        assert response.status == expect, (method, path, response.status, data[:300])
        if path.endswith("/download") and expect == 200:
            return data
        return json.loads(data) if response.headers.get_content_type() == "application/json" else data


def main():
    password = secrets.token_urlsafe(32)
    with closing(db()) as con, con:
        for username, role in (("admin", "admin"), ("staging_viewer", "user")):
            con.execute(
                "INSERT INTO auth_accounts(username,password_hash,role) VALUES (?,?,?)",
                (username, generate_password_hash(password), role),
            )
        con.execute("UPDATE departments SET enabled=1 WHERE name='Communication'")

    admin, viewer, anonymous = (build_opener(HTTPCookieProcessor(CookieJar())) for _ in range(3))
    for client, name, expected in ((admin, "admin", 200), (viewer, "staging_viewer", 401)):
        call(client, "/api/auth/login", expected, method="POST", payload={"username": name, "password": password})
    cid = call(admin, "/api/conversations", 201, method="POST", payload={"title": "Staging files"})["id"]
    original = b"The project code is ORCHID."
    multipart = (
        b'--BOUNDARY\r\nContent-Disposition: form-data; name="conversation_id"\r\n\r\n'
        + cid.encode()
        + b'\r\n--BOUNDARY\r\nContent-Disposition: form-data; name="file"; filename="staging.txt"\r\n'
        + b"Content-Type: text/plain\r\n\r\n" + original + b"\r\n--BOUNDARY--\r\n"
    )
    attachment = call(admin, "/api/attachments", 201, method="POST", multipart=multipart)["id"]
    route = f"/api/attachments/{attachment}"
    call(admin, route + "/inspect", 409, method="POST", payload={})
    call(viewer, route + "/inspect", 401, method="POST", payload={})
    scan = call(admin, route + "/scan", 200, method="POST", payload={"confirmed": True})
    assert scan["verdict"] == "clean"
    call(admin, route + "/inspect", 200, method="POST", payload={})
    grant = call(admin, route + "/authorize-analysis", 200, method="POST", payload={"confirm_reviewed_text": True})
    analysis = call(admin, route + "/analyze", 200, method="POST", payload={
        "token": grant["token"], "mode": "question", "question": "What is the project code?"
    })
    assert "orchid" in analysis["answer"].casefold(), analysis["answer"]
    assert analysis["source"]["sha256"] == hashlib.sha256(original).hexdigest()
    history = call(admin, f"/api/conversations/{cid}/messages", 200)["messages"]
    assert any(x["request_id"] == analysis["request_id"] and x["response"] == analysis["answer"] for x in history)

    for extension in ("txt", "csv", "json", "pdf", "docx", "xlsx", "pptx"):
        exported = call(admin, "/api/generated-documents", 201, method="POST", payload={
            "conversation_id": cid, "request_id": analysis["request_id"],
            "format": extension, "title": "Staging export", "confirmed": True,
        })
        download = f"/api/generated-documents/{exported['id']}/download"
        if extension == "txt":
            text_download = download
        data = call(admin, download, 200)
        assert hashlib.sha256(data).hexdigest() == exported["sha256"]
        call(viewer, download, 401)
        call(anonymous, download, 401)

    with tempfile.TemporaryDirectory() as tmp:
        copy_database(os.environ["VISION_DB"], Path(tmp) / "staging-backup.db")
    call(admin, route, 200, method="DELETE", payload={})
    assert "orchid" in call(admin, text_download, 200).decode().casefold()
    for extension, image_format in (("png", "PNG"), ("jpg", "JPEG")):
        image = Image.new("RGB", (850, 240), "white")
        font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", 48)
        drawing = ImageDraw.Draw(image)
        drawing.text((35, 30), "Project code: ORCHID", fill="black", font=font)
        bengali_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf", 52,
            layout_engine=ImageFont.Layout.RAQM,
        )
        drawing.text((35, 120), "বাংলা ভাষা", fill="black", font=bengali_font, language="bn")
        buffer = io.BytesIO()
        image.save(buffer, format=image_format)
        image_upload = multipart.replace(b"staging.txt", f"staging.{extension}".encode()).replace(
            b"Content-Type: text/plain", f"Content-Type: image/{'jpeg' if extension == 'jpg' else 'png'}".encode()
        ).replace(original, buffer.getvalue())
        image_id = call(admin, "/api/attachments", 201, method="POST", multipart=image_upload)["id"]
        image_route = f"/api/attachments/{image_id}"
        assert call(admin, image_route + "/scan", 200, method="POST", payload={"confirmed": True})["verdict"] == "clean"
        preview = call(admin, image_route + "/inspect", 200, method="POST", payload={})["inspection"]
        assert preview["metadata"]["text_extraction"] == "tesseract"
        assert preview["metadata"]["ocr_languages"] == ["eng", "ben"]
        assert "orchid" in preview["text"].casefold(), preview["text"]
        assert "বাংলা" in preview["text"], preview["text"]
        token = call(admin, image_route + "/authorize-analysis", 200, method="POST",
                     payload={"confirm_reviewed_text": True})["token"]
        answer = call(admin, image_route + "/analyze", 200, method="POST", payload={
            "token": token, "mode": "question", "question": "What is the project code?"
        })
        assert "orchid" in answer["answer"].casefold(), answer["answer"]
        assert answer["source"]["text_extraction"] == "tesseract"
        assert answer["source"]["excerpt_sha256"] == hashlib.sha256(preview["text"].encode()).hexdigest()
    print("Live staging mixed Bengali and English OCR verified for PNG and JPG")

    for extension, image_format, color, shape in (
        ("png", "PNG", "red", "circle"),
        ("jpg", "JPEG", "blue", "square"),
    ):
        image = Image.new("RGB", (400, 400), "white")
        drawing = ImageDraw.Draw(image)
        if shape == "circle":
            drawing.ellipse((80, 80, 320, 320), fill=color)
        else:
            drawing.rectangle((80, 80, 320, 320), fill=color)
        buffer = io.BytesIO()
        image.save(buffer, format=image_format)
        original_image = buffer.getvalue()
        image_upload = multipart.replace(b"staging.txt", f"vision.{extension}".encode()).replace(
            b"Content-Type: text/plain", f"Content-Type: image/{'jpeg' if extension == 'jpg' else 'png'}".encode()
        ).replace(original, original_image)
        image_id = call(admin, "/api/attachments", 201, method="POST", multipart=image_upload)["id"]
        image_route = f"/api/attachments/{image_id}"
        approval = {"confirm_visual_analysis": True}
        call(admin, image_route + "/authorize-analysis", 409, method="POST", payload=approval)
        assert call(admin, image_route + "/scan", 200, method="POST", payload={"confirmed": True})["verdict"] == "clean"
        review = call(admin, image_route + "/inspect", 200, method="POST", payload={})
        assert review["visual_available"] is True
        assert not review["inspection"]["text"]
        grant = call(admin, image_route + "/authorize-analysis", 200, method="POST", payload=approval)
        assert grant["scope"] == "normalized_image_only"
        request = {
            "token": grant["token"], "mode": "visual",
            "question": "Describe the main object in one short phrase. Include both its fill color and its geometric shape.",
        }
        answer = call(admin, image_route + "/analyze", 200, method="POST", payload=request)
        description = answer["answer"].casefold()
        assert color in description and shape in description, (extension, description)
        assert answer["source"]["sha256"] == hashlib.sha256(original_image).hexdigest()
        normalized_digest = answer["source"]["normalized_sha256"]
        assert len(normalized_digest) == 64
        call(admin, image_route + "/analyze", 403, method="POST", payload=request)
        history = call(admin, f"/api/conversations/{cid}/messages", 200)["messages"]
        saved = next(record for record in history if record["request_id"] == answer["request_id"])
        assert saved["response"] == answer["answer"]
        assert normalized_digest in saved["prompt"]
        document = call(admin, "/api/generated-documents", 201, method="POST", payload={
            "conversation_id": cid, "request_id": saved["request_id"],
            "format": "txt", "title": f"Visual description {extension}", "confirmed": True,
        })
        exported = call(admin, f"/api/generated-documents/{document['id']}/download", 200)
        assert saved["response"].encode() in exported
        assert hashlib.sha256(exported).hexdigest() == document["sha256"]
    print("Live staging object recognition and export verified for PNG and JPG")
    print("Staging scan, live analysis, persistence, seven exports, access controls, backup and retention passed")


if __name__ == "__main__":
    main()
