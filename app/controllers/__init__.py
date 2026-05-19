from .admin_controller import admin_bp
from .auth_controller import auth_bp
from .customer_controller import customer_bp
from .home_controller import home_bp


def register_blueprints(app):
    app.register_blueprint(home_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
