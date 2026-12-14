from functools import wraps

from flask import abort, session

from ..extensions import db
from ..models import AdminUser, User


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        admin_id = session.get("admin_id")
        admin = db.session.get(AdminUser, admin_id) if admin_id else None
        if admin is None or not admin.is_active:
            return abort(403)
        return view(*args, **kwargs)

    return wrapped


def user_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id or db.session.get(User, user_id) is None:
            return abort(403)
        return view(*args, **kwargs)

    return wrapped


def current_user_id():
    return session.get("user_id")
