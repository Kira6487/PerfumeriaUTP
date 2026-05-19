from flask import Flask

from .config import Config
from .controllers import register_blueprints
from .libraries.database import init_db
from .libraries.formatters import register_template_filters
from .libraries.security import SessionIdentity


def create_app(config_class=Config):
    app = Flask(__name__, template_folder="views/templates", static_folder="views/static")
    app.config.from_object(config_class)

    init_db(app)
    register_template_filters(app)
    register_blueprints(app)

    @app.context_processor
    def inject_user():
        return {"current_user": SessionIdentity.current_user()}

    return app
