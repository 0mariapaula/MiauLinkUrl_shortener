from functools import wraps

from flask import abort, session


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return abort(403)
        return view(*args, **kwargs)

    return wrapped
