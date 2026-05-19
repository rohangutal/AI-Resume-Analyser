from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
from flask import current_app, g, jsonify, redirect, request, url_for

from models import User


JWT_COOKIE_NAME = "access_token"


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(days=current_app.config.get("JWT_EXPIRATION_DAYS", 7)),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def get_token_from_request():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return request.cookies.get(JWT_COOKIE_NAME)


def decode_access_token(token):
    if not token:
        return None
    try:
        payload = jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        return None


def get_current_user():
    user_id = decode_access_token(get_token_from_request())
    if not user_id:
        return None
    return User.query.get(user_id)


def jwt_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if not user:
            wants_json = request.path.startswith("/user_") or request.accept_mimetypes.best == "application/json"
            if wants_json:
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("login", next=request.path))
        g.current_user = user
        return view(*args, **kwargs)

    return wrapped
