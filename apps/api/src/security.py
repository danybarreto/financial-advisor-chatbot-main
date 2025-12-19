# apps/api/src/security.py
import os
import time
import jwt
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from src.db import get_db
from src.models import User

# =====================================================
# CARGAR VARIABLES DEL ENTORNO (.env)
# =====================================================
load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret")
ALG = os.getenv("JWT_ALG", "HS256")
ACCESS_TTL = int(os.getenv("JWT_ACCESS_TTL_MIN", "30")) * 60
REFRESH_TTL = int(os.getenv("JWT_REFRESH_TTL_DAYS", "7")) * 24 * 3600

# =====================================================
# AUTENTICACIÓN POR TOKEN (NO OAuth2)
# =====================================================
auth_scheme = HTTPBearer()


# =====================================================
# PASSWORD HASHING (bcrypt)
# =====================================================

def hash_password(password: str) -> str:
    p_bytes = password.encode("utf-8")
    if len(p_bytes) > 72:
        p_bytes = p_bytes[:72]
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(p_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    p_bytes = password.encode("utf-8")
    if len(p_bytes) > 72:
        p_bytes = p_bytes[:72]
    h_bytes = hashed.encode("utf-8")
    return bcrypt.checkpw(p_bytes, h_bytes)


# =====================================================
# JWT
# =====================================================

def make_token(sub: str, kind="access") -> str:
    now = int(time.time())
    exp = now + (ACCESS_TTL if kind == "access" else REFRESH_TTL)
    payload = {"sub": sub, "kind": kind, "iat": now, "exp": exp}
    token = jwt.encode(payload, JWT_SECRET, algorithm=ALG)
    return token


def verify_token(tok: str, kind="access") -> str:
    try:
        data = jwt.decode(tok, JWT_SECRET, algorithms=[ALG])
        if data.get("kind") != kind:
            raise ValueError("Invalid token kind")
        return data["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token inválido: {str(e)}")


# =====================================================
# CURRENT USER
# =====================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme),
    db: Session = Depends(get_db)
):
    tok = credentials.credentials  # Bearer <token>
    user_id = verify_token(tok, kind="access")
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(401, "Usuario no encontrado o eliminado")

    return user


def current_user_id(user=Depends(get_current_user)):
    return user.id
