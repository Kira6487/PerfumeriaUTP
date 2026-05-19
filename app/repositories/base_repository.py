from app.libraries.database import Database


class BaseRepository:
    @property
    def conn(self):
        return Database.get_connection()
