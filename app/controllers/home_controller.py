from flask import Blueprint, redirect, url_for

from app.libraries.security import SessionIdentity


class HomeController:
    def __init__(self):
        self.blueprint = Blueprint("home", __name__)
        self.blueprint.add_url_rule("/", endpoint="index", view_func=self.index)

    def index(self):
        user = SessionIdentity.current_user()
        if not user:
            return redirect(url_for("auth.login"))
        return redirect(url_for("admin.dashboard" if user.admin else "customer.dashboard"))


home_bp = HomeController().blueprint
