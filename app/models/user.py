from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    user_id: int
    user_name: str
    first_name: str
    last_name: str
    role_id: int
    role_name: str
    admin: bool
    second_name: str | None = None
    second_last_name: str | None = None
    email: str | None = None
    phone: str | None = None

    @property
    def full_name(self):
        return " ".join(part for part in [self.first_name, self.last_name] if part)

    @property
    def u_pnombre(self):
        return self.first_name

    @property
    def u_papellido(self):
        return self.last_name

    @property
    def u_correo(self):
        return self.email

    @classmethod
    def from_row(cls, row):
        return cls(
            user_id=row["user_id"],
            user_name=row["user_name"],
            first_name=row["u_pnombre"],
            second_name=row.get("u_snombre"),
            last_name=row["u_papellido"],
            second_last_name=row.get("u_sapellido"),
            email=row.get("u_correo"),
            phone=row.get("u_telefono"),
            role_id=row["role_id"],
            role_name=row["role_name"],
            admin=bool(row["admin"]),
        )
