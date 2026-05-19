from dataclasses import dataclass


@dataclass(frozen=True)
class Gender:
    gender_id: int
    gender_name: str

    @classmethod
    def from_row(cls, row):
        return cls(gender_id=row["gender_id"], gender_name=row["gender_name"])
