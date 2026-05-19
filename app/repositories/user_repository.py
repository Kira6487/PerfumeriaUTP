from datetime import date

from werkzeug.security import check_password_hash

from app.models import Gender, User

from .base_repository import BaseRepository


class UserRepository(BaseRepository):
    def find_by_id(self, user_id):
        with self.conn.cursor() as cur:
            cur.execute(
                """
                select u.user_id, u.user_name, u.u_pnombre, u.u_snombre, u.u_papellido,
                       u.u_sapellido, u.u_correo, u.u_telefono, u.role_id,
                       r.role_name, r.admin
                from usuarios u
                join roles r on r.role_id = u.role_id
                where u.user_id = %s
                """,
                (user_id,),
            )
            row = cur.fetchone()
        return User.from_row(row) if row else None

    def authenticate(self, username, password):
        with self.conn.cursor() as cur:
            cur.execute(
                """
                select u.*, r.role_name, r.admin
                from usuarios u
                join roles r on r.role_id = u.role_id
                where lower(u.user_name) = lower(%s)
                """,
                (username,),
            )
            row = cur.fetchone()

        if row and self._password_matches(row["user_password"], password):
            return User.from_row(row)
        return None

    def list_genders(self):
        with self.conn.cursor() as cur:
            cur.execute("select gender_id, gender_name from gender order by gender_name")
            return [Gender.from_row(row) for row in cur.fetchall()]

    def create_customer(self, data):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                self._validate_unique_user(cur, data)

                cur.execute("select role_id from roles where admin = false order by role_id limit 1")
                role = cur.fetchone()
                if not role:
                    raise ValueError("No existe un rol de usuario en la base de datos.")

                birthdate = data.get("u_fechanacimiento")
                cur.execute(
                    """
                    insert into usuarios (
                        user_name, user_password, u_pnombre, u_snombre,
                        u_papellido, u_sapellido, u_fechanacimiento, u_edad,
                        gender_id, u_correo, u_telefono, u_estudianteutp, role_id
                    )
                    values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    returning user_id
                    """,
                    (
                        data["user_name"],
                        data["user_password"],
                        data["u_pnombre"],
                        data.get("u_snombre") or None,
                        data["u_papellido"],
                        data.get("u_sapellido") or None,
                        birthdate,
                        self._calculate_age(birthdate),
                        data.get("gender_id") or None,
                        data.get("u_correo") or None,
                        data.get("u_telefono") or None,
                        bool(data.get("u_estudianteutp", True)),
                        role["role_id"],
                    ),
                )
                return cur.fetchone()["user_id"]

    def _validate_unique_user(self, cur, data):
        cur.execute("select 1 from usuarios where lower(user_name) = lower(%s)", (data["user_name"],))
        if cur.fetchone():
            raise ValueError("El usuario ya existe.")

        if data.get("u_correo"):
            cur.execute("select 1 from usuarios where lower(u_correo) = lower(%s)", (data["u_correo"],))
            if cur.fetchone():
                raise ValueError("El correo ya está registrado.")

    @staticmethod
    def _password_matches(stored_password, candidate):
        if not stored_password:
            return False
        if stored_password.startswith(("scrypt:", "pbkdf2:", "argon2:")):
            return check_password_hash(stored_password, candidate)
        return stored_password == candidate

    @staticmethod
    def _calculate_age(birthdate):
        if not birthdate:
            return None
        today = date.today()
        return today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
