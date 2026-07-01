"""
User model and schemas for authentication
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


# ---------- Request Schemas ----------

class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    age: Optional[int] = None
    gender: Optional[str] = None  # "male" or "female"
    phone: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ForgotPassword(BaseModel):
    email: EmailStr
    new_password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    blood_type: Optional[str] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    smoking_status: Optional[str] = None


# ---------- Response Schemas ----------

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    blood_type: Optional[str] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    smoking_status: Optional[str] = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ---------- Database Document Schema ----------

def create_user_document(name: str, email: str, hashed_password: str,
                         age: int = None, gender: str = None,
                         phone: str = None) -> dict:
    return {
        "name": name,
        "email": email,
        "password": hashed_password,
        "age": age,
        "gender": gender,
        "phone": phone,
        "blood_type": None,
        "height": None,
        "weight": None,
        "smoking_status": None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
