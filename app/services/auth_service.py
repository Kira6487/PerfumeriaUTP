from app.repositories import UserRepository


class AuthService:
    def __init__(self, users=None):
        self.users = users or UserRepository()

    def authenticate(self, username, password):
        return self.users.authenticate(username.strip(), password)

    def genders(self):
        return self.users.list_genders()

    def register_customer(self, data):
        self._validate_registration(data)
        return self.users.create_customer(data)

    @staticmethod
    def _validate_registration(data):
        required_fields = {
            "user_name": "Usuario",
            "user_password": "Contraseña",
            "u_pnombre": "Primer nombre",
            "u_papellido": "Primer apellido",
        }
        missing = [label for field, label in required_fields.items() if not data.get(field)]
        if missing:
            raise ValueError("Completa los campos obligatorios: " + ", ".join(missing) + ".")
