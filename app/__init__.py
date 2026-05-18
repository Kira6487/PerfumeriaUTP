from flask import Flask

from .config import Config
from .database import init_db
from .routes import register_routes


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    init_db(app)
    register_routes(app)

    return app
