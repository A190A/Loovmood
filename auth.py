from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import get_db, User
import os

SECRET_KEY = os.urandom(32).hex()
ALGORITHM = "HS256"
EXPIRE_DAYS = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

def hash_pwd(pwd: str) -> str:
    return pwd_context.hash(pwd)

def check_pwd(pwd: str, hashed: str) -> bool:
    return pwd_context.verify(pwd, hashed)

def create_token(data: dict) -> str:
    data["sub"] = str(data["sub"])
    exp = datetime.utcnow() + timedelta(days=EXPIRE_DAYS)
    return jwt.encode({**data, "exp": exp}, SECRET_KEY, algorithm=ALGORITHM)

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        uid = int(payload.get("sub"))
        if not uid: raise HTTPException(401, "Token invalide")
    except JWTError: raise HTTPException(401, "Token invalide")
    user = db.query(User).filter(User.id == uid).first()
    if not user: raise HTTPException(401, "Utilisateur introuvable")
    return user
