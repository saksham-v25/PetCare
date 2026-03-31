from datetime import date, datetime, time
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, AliasChoices, field_validator, model_validator


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str
    location: Optional[str] = Field(default=None, max_length=120)
    clinic_name: Optional[str] = Field(default=None, max_length=120)
    specialization: Optional[str] = Field(default=None, max_length=120)
    shelter_name: Optional[str] = Field(default=None, max_length=120)
    experience_years: Optional[int] = Field(default=None, ge=0, le=80)
    consultation_fee: Optional[int] = Field(default=None, ge=0)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    location: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    bio: Optional[str] = Field(default=None, max_length=1000)
    clinic_name: Optional[str] = Field(default=None, max_length=120)
    specialization: Optional[str] = Field(default=None, max_length=120)
    shelter_name: Optional[str] = Field(default=None, max_length=120)
    consultation_fee: Optional[int] = Field(default=None, ge=0)
    experience_years: Optional[int] = Field(default=None, ge=0, le=80)


class AuthResponse(BaseModel):
    token: str
    user: dict


class PetCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    species: Literal["dog", "cat", "other"] = "dog"
    breed: str = Field(min_length=1, max_length=120)
    age: int = Field(ge=0, le=40)
    gender: Literal["male", "female", "unknown"] = "unknown"
    size: Literal["small", "medium", "large", "xlarge", "unknown"] = "unknown"
    color: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = Field(default=None, max_length=2000)
    temperament_tags: List[str] = Field(default_factory=list)
    vaccination_status: Literal["unknown", "pending", "partial", "complete"] = "unknown"
    sterilization_status: Literal["unknown", "not_sterilized", "sterilized"] = "unknown"
    deworming_status: Literal["unknown", "pending", "complete"] = "unknown"
    health_notes: Optional[str] = Field(default=None, max_length=2000)
    adoption_fee: int = Field(default=0, ge=0, le=1000000)
    location: Optional[str] = Field(default=None, max_length=120)
    availability_status: Literal["available", "reserved", "adopted", "unavailable"] = "available"
    image_urls: List[str] = Field(default_factory=list)

    @field_validator("temperament_tags")
    @classmethod
    def trim_tags(cls, value: List[str]) -> List[str]:
        return [item.strip() for item in value if item and item.strip()][:20]


class PetUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    species: Optional[Literal["dog", "cat", "other"]] = None
    breed: Optional[str] = Field(default=None, min_length=1, max_length=120)
    age: Optional[int] = Field(default=None, ge=0, le=40)
    gender: Optional[Literal["male", "female", "unknown"]] = None
    size: Optional[Literal["small", "medium", "large", "xlarge", "unknown"]] = None
    color: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = Field(default=None, max_length=2000)
    temperament_tags: Optional[List[str]] = None
    vaccination_status: Optional[Literal["unknown", "pending", "partial", "complete"]] = None
    sterilization_status: Optional[Literal["unknown", "not_sterilized", "sterilized"]] = None
    deworming_status: Optional[Literal["unknown", "pending", "complete"]] = None
    health_notes: Optional[str] = Field(default=None, max_length=2000)
    adoption_fee: Optional[int] = Field(default=None, ge=0, le=1000000)
    location: Optional[str] = Field(default=None, max_length=120)
    availability_status: Optional[Literal["available", "reserved", "adopted", "unavailable"]] = None
    image_urls: Optional[List[str]] = None


class AdoptionRequestCreate(BaseModel):
    pet_id: str = Field(min_length=1)
    message: Optional[str] = Field(default=None, max_length=1000)


class AppointmentCreateRequest(BaseModel):
    vet_id: str = Field(min_length=1)
    pet_id: Optional[str] = None
    pet_name: str = Field(min_length=1, max_length=120)
    appointment_type: Literal["consultation", "vaccination", "follow_up", "emergency"] = "consultation"
    symptoms: Optional[str] = Field(default=None, max_length=2000)
    reason: Optional[str] = Field(default=None, max_length=2000)
    appointment_date: Optional[date] = None
    appointment_time: Optional[str] = Field(default=None, min_length=3, max_length=10)
    date: Optional[date] = None
    time: Optional[str] = Field(default=None, min_length=3, max_length=10)

    @field_validator("appointment_time", "time")
    @classmethod
    def valid_time(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        time.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def normalize_legacy_fields(self):
        if self.appointment_date is None and self.date is not None:
            self.appointment_date = self.date
        if self.appointment_time is None and self.time is not None:
            self.appointment_time = self.time
        if self.appointment_date is None or self.appointment_time is None:
            raise ValueError("appointment_date and appointment_time are required")
        return self


class AppointmentRescheduleRequest(BaseModel):
    appointment_date: date
    appointment_time: str

    @field_validator("appointment_time")
    @classmethod
    def valid_time(cls, value: str) -> str:
        time.fromisoformat(value)
        return value


class AppointmentNotesRequest(BaseModel):
    consultation_notes: str = Field(min_length=2, max_length=4000)
    follow_up_recommendation: Optional[str] = Field(default=None, max_length=2000)


class VetAvailabilityCreateRequest(BaseModel):
    date: date
    start_time: str
    end_time: str
    slot_minutes: int = Field(default=30, ge=10, le=180)
    is_active: bool = True

    @field_validator("start_time", "end_time")
    @classmethod
    def valid_time(cls, value: str) -> str:
        time.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def validate_range(self):
        if time.fromisoformat(self.end_time) <= time.fromisoformat(self.start_time):
            raise ValueError("end_time must be after start_time")
        return self


class NotificationReadRequest(BaseModel):
    read: bool = True


class MedicalRecordCreateRequest(BaseModel):
    pet_id: str = Field(min_length=1)
    diagnosis: str = Field(min_length=2, max_length=2000)
    prescription: Optional[str] = Field(default=None, max_length=2000)
    vaccination_date: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=2000)


class SmartMatchRequest(BaseModel):
    preferred_breed: Optional[str] = Field(default=None, max_length=120)
    preferred_age: Optional[str] = Field(default=None, max_length=40, validation_alias=AliasChoices("preferred_age", "age"))
    home_type: Optional[str] = Field(default=None, max_length=40, validation_alias=AliasChoices("home_type", "home", "living_type"))
    activity_level: Optional[str] = Field(default=None, max_length=40, validation_alias=AliasChoices("activity_level", "energy"))
    experience_level: Optional[str] = Field(default=None, max_length=40, validation_alias=AliasChoices("experience_level", "experience"))
    has_kids: Optional[bool] = Field(default=None, validation_alias=AliasChoices("has_kids", "kids"))
    has_other_pets: Optional[bool] = Field(default=None, validation_alias=AliasChoices("has_other_pets", "otherPets"))
    away_hours_per_day: Optional[int] = Field(default=None, ge=0, le=24)
    location: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=1000)
    budget_range: Optional[str] = Field(default=None, max_length=40, validation_alias=AliasChoices("budget_range", "budget"))
    preferred_size: Optional[str] = Field(default=None, max_length=20, validation_alias=AliasChoices("preferred_size", "size"))
    preferred_species: Optional[str] = Field(default=None, max_length=20, validation_alias=AliasChoices("preferred_species", "species"))
    grooming_tolerance: Optional[str] = Field(default=None, max_length=20, validation_alias=AliasChoices("grooming_tolerance", "grooming"))
    time_available_daily: Optional[str] = Field(default=None, max_length=20, validation_alias=AliasChoices("time_available_daily", "time"))
    allergy_sensitivity: Optional[bool] = Field(default=None, validation_alias=AliasChoices("allergy_sensitivity", "allergies"))

    @field_validator(
        "preferred_age",
        "home_type",
        "activity_level",
        "experience_level",
        "budget_range",
        "preferred_size",
        "preferred_species",
        "grooming_tolerance",
        "time_available_daily",
    )
    @classmethod
    def trim_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if isinstance(value, str) else value


class HealthAssistantRequest(BaseModel):
    pet_type: Optional[str] = Field(default="pet", max_length=40)
    symptoms: str = Field(min_length=2, max_length=3000)
    pet_age: Optional[int] = Field(default=None, ge=0, le=40)
    breed: Optional[str] = Field(default=None, max_length=120)
    symptom_duration_hours: Optional[int] = Field(default=None, ge=0, le=1000, validation_alias=AliasChoices("symptom_duration_hours", "duration_hours"))
    severity_level: Optional[str] = Field(default=None, max_length=20, validation_alias=AliasChoices("severity_level", "urgency"))
    appetite_change: Optional[str] = Field(default=None, max_length=80)
    activity_change: Optional[str] = Field(default=None, max_length=80, validation_alias=AliasChoices("activity_change", "energy_level"))
    additional_notes: Optional[str] = Field(default=None, max_length=1000)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)

    @field_validator("pet_type", "breed", "symptoms", "severity_level", "appetite_change", "activity_change", "additional_notes")
    @classmethod
    def trim_text(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if isinstance(value, str) else value


class AIHistoryQuery(BaseModel):
    route: Optional[str] = Field(default=None, max_length=80)
    limit: int = Field(default=25, ge=1, le=100)
