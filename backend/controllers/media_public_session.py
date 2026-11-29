import hashlib
import secrets
from flask import Blueprint, request, jsonify, abort
from itsdangerous import URLSafeTimedSerializer, BadData

def public_sessions(secret, secure=True):
    if not isinstance(secret,str) or len(secret)<32:
        raise ValueError("Media session secret required")
    signer = URLSafeTimedSerializer(secret, salt="vision-media-public-v1")
    blueprint = Blueprint("media_public_session", __name__, url_prefix="/api/media")
    def owner():
        token = request.cookies.get("vision_media_session", "")
        if not token or len(token)>512:
            return None
        try:
            value = signer.loads(token, max_age=3600)
        except BadData:
            return None
        if not isinstance(value,str) or len(value)!=43:
            return None
        return "public:"+hashlib.sha256(value.encode()).hexdigest()
    @blueprint.post("/session")
    def establish():
        if request.headers.get("X-Vision-Request")!="1":
            abort(403)
        response = jsonify(status="ready")
        response.headers["Cache-Control"]="no-store"
        if not owner():
            response.set_cookie("vision_media_session",signer.dumps(secrets.token_urlsafe(32)),max_age=3600,httponly=True,secure=secure,samesite="Strict",path="/api/media")
        return response
    return blueprint, owner
