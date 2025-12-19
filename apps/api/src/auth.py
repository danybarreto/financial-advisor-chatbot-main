# apps/api/src/auth.py
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from src.db import get_db
from src.models import User
from src.security import verify_password, hash_password, make_token

router = APIRouter(tags=["Auth"])


# =====================================================
# SCHEMAS
# =====================================================

class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# =====================================================
# LOGIN
# =====================================================

@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Authenticates a user and returns JWT tokens."""
    
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect password")

    access_token = make_token(str(user.id), kind="access")
    refresh_token = make_token(str(user.id), kind="refresh")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


# =====================================================
# REGISTER
# =====================================================

@router.post("/register", response_model=TokenResponse)
def register(data: LoginRequest, db: Session = Depends(get_db)):
    """It allows you to register a new user and return their JWT tokens."""
    
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="The user already exists")

    new_user = User(
        email=data.email,
        password_hash=hash_password(data.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = make_token(str(new_user.id), kind="access")
    refresh_token = make_token(str(new_user.id), kind="refresh")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
