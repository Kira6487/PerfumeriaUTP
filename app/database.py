import psycopg
from flask import current_app, g
from psycopg.rows import dict_row


def _conninfo():
    return {
        "host": current_app.config["DB_HOST"],
        "port": current_app.config["DB_PORT"],
        "dbname": current_app.config["DB_NAME"],
        "user": current_app.config["DB_USER"],
        "password": current_app.config["DB_PASSWORD"],
        "connect_timeout": 5,
    }


def get_db():
    if "db_conn" not in g:
        g.db_conn = psycopg.connect(**_conninfo(), row_factory=dict_row)
    return g.db_conn


def close_db(_error=None):
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def init_db(app):
    app.teardown_appcontext(close_db)
