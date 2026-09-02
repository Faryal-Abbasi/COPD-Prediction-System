"""
Authentication routes - Register, Login, Profile
"""
from fastapi import APIRouter, HTTPException, status, Depends
from app.database import get_database
from app.models.user import (
    UserRegister,
    UserLogin,
    UserUpdate,
    UserResponse,
    TokenResponse,
    ForgotPassword,
    create_user_document,
)
from app.middleware.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)
from datetime import datetime

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister):
    """Register a new user."""
    print(f"DEBUG: Received register data: {user_data.model_dump()}")
    db = get_database()

    # Check if email already exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create user document
    hashed_pw = hash_password(user_data.password)
    user_doc = create_user_document(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hashed_pw,
        age=user_data.age,
        gender=user_data.gender,
        phone=user_data.phone,
    )

    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)

    # Generate token
    token = create_access_token(data={"sub": user_id})

    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user_id,
            name=user_data.name,
            email=user_data.email,
            age=user_data.age,
            gender=user_data.gender,
            phone=user_data.phone,
            blood_type=None,
            height=None,
            weight=None,
            smoking_status=None,
            created_at=user_doc["created_at"],
        ),
    )


@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Login and get access token."""
    db = get_database()

    user = await db.users.find_one({"email": credentials.email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(credentials.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user_id = str(user["_id"])
    token = create_access_token(data={"sub": user_id})

    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user_id,
            name=user["name"],
            email=user["email"],
            age=user.get("age"),
            gender=user.get("gender"),
            phone=user.get("phone"),
            blood_type=user.get("blood_type"),
            height=user.get("height"),
            weight=user.get("weight"),
            smoking_status=user.get("smoking_status"),
            created_at=user["created_at"],
        ),
    )


@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get current user profile."""
    return UserResponse(
        id=current_user["id"],
        name=current_user["name"],
        email=current_user["email"],
        age=current_user.get("age"),
        gender=current_user.get("gender"),
        phone=current_user.get("phone"),
        blood_type=current_user.get("blood_type"),
        height=current_user.get("height"),
        weight=current_user.get("weight"),
        smoking_status=current_user.get("smoking_status"),
        created_at=current_user["created_at"],
    )


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
):
    """Update user profile."""
    db = get_database()
    from bson import ObjectId

    update_fields = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_fields["updated_at"] = datetime.utcnow()

    await db.users.update_one(
        {"_id": ObjectId(current_user["id"])},
        {"$set": update_fields},
    )

    updated_user = await db.users.find_one({"_id": ObjectId(current_user["id"])})

    return UserResponse(
        id=str(updated_user["_id"]),
        name=updated_user["name"],
        email=updated_user["email"],
        age=updated_user.get("age"),
        gender=updated_user.get("gender"),
        phone=updated_user.get("phone"),
        blood_type=updated_user.get("blood_type"),
        height=updated_user.get("height"),
        weight=updated_user.get("weight"),
        smoking_status=updated_user.get("smoking_status"),
        created_at=updated_user["created_at"],
    )


@router.post("/forgot-password")
async def forgot_password(data: ForgotPassword):
    """Reset password by email verification."""
    db = get_database()

    user = await db.users.find_one({"email": data.email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with this email",
        )

    hashed_pw = hash_password(data.new_password)
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"password": hashed_pw, "updated_at": datetime.utcnow()}},
    )

    return {"message": "Password reset successfully"}
