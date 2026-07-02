from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt_handler import create_access_token
from app.auth.password import hash_password, verify_password
from app.database import get_db
from app.repositories.user_repository import UserRepository
from app.schemas.auth import Token, UserCreate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Convenience endpoint for creating a staff user so you have something
    to log in with. In a real deployment this would be locked down or
    replaced with an admin-only invite flow.
    """
    repo = UserRepository(db)
    existing = await repo.get_by_username(data.username)
    if existing:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Username already taken")
    user = await repo.create(data, hash_password(data.password))
    token = create_access_token(subject=user.username, role=user.role)
    return Token(access_token=token)


@router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    user = await repo.get_by_username(form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(subject=user.username, role=user.role)
    return Token(access_token=token)
