import psycopg
from flask import current_app, g
from psycopg.rows import dict_row


class Database:
    @staticmethod
    def connection_settings():
        return {
            "host": current_app.config["DB_HOST"],
            "port": current_app.config["DB_PORT"],
            "dbname": current_app.config["DB_NAME"],
            "user": current_app.config["DB_USER"],
            "password": current_app.config["DB_PASSWORD"],
            "connect_timeout": 5,
        }

    @staticmethod
    def get_connection():
        if "db_conn" not in g:
            g.db_conn = psycopg.connect(**Database.connection_settings(), row_factory=dict_row)
            g.db_conn.autocommit = True
        return g.db_conn

    @staticmethod
    def close_connection(_error=None):
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()


def init_db(app):
    app.teardown_appcontext(Database.close_connection)
