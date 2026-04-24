from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProviderSummary(BaseModel):
    id: int
    first_name: str | None = None
    last_name: str | None = None
    clinic_name: str | None = None
    location: str | None = None
    speciality: str | None = None
    score: float = Field(description="Combined hybrid relevance score")


class ProviderOut(BaseModel):
    id: int
    source_key: str
    first_name: str | None = None
    last_name: str | None = None
    clinic_name: str | None = None
    location: str | None = None
    speciality: str | None = None
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    postal_code: str | None = None
    county: str | None = None
    years_experience: int | None = None
    education: str | None = None
    languages: list[str] | None = None
    availability: str | None = None
    rating: float | None = None

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> ProviderOut:
        langs = row.get("languages")
        if isinstance(langs, str):
            langs = None
        return cls(
            id=row["id"],
            source_key=row["source_key"],
            first_name=row.get("first_name"),
            last_name=row.get("last_name"),
            clinic_name=row.get("clinic_name"),
            location=row.get("location"),
            speciality=row.get("speciality"),
            address=row.get("address"),
            phone=row.get("phone"),
            email=row.get("email"),
            postal_code=row.get("postal_code"),
            county=row.get("county"),
            years_experience=row.get("years_experience"),
            education=row.get("education"),
            languages=list(langs) if isinstance(langs, list) else None,
            availability=row.get("availability"),
            rating=float(row["rating"]) if row.get("rating") is not None else None,
        )
