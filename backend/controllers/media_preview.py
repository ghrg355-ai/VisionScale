"""Register only with a trusted server-side identity resolver and private storage."""
from flask import Blueprint, Response, abort
from uuid import UUID

def create_preview_blueprint(storage, resolve_owner):
    blueprint = Blueprint("media_previews", __name__, url_prefix="/api/media/previews")

    @blueprint.get("/<preview_id>")
    def retrieve(preview_id):
        owner = resolve_owner()
        if not owner:
            abort(401)
        try:
            if UUID(preview_id).hex != preview_id:
                abort(404)
            mime, data = storage.get(owner, preview_id)
        except (ValueError, LookupError):
            abort(404)
        if mime not in ("image/jpeg", "video/mp4"):
            abort(404)
        response = Response(data, mimetype=mime)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return response

    return blueprint
