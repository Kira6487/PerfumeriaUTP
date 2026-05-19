from functools import wraps

from flask import abort, flash, redirect, session, url_for

from app.repositories.user_repository import UserRepository


class SessionIdentity:
    @staticmethod
    def current_user():
        user_id = session.get("user_id")
        if not user_id:
            return None
        return UserRepository().find_by_id(user_id)

    @staticmethod
    def login(user):
        session.clear()
        session["user_id"] = user.user_id
        session["is_admin"] = bool(user.admin)

    @staticmethod
    def logout():
        session.clear()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Inicia sesión para continuar.", "info")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = SessionIdentity.current_user()
        if not user:
            flash("Inicia sesión para continuar.", "info")
            return redirect(url_for("auth.login"))
        if not user.admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped
