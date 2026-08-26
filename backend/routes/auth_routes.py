from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from backend.database import get_db
from backend.models import User, AuditEvent
from backend.schemas import UserSignup, UserLogin, UserResponse, TokenResponse
from backend.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: UserSignup, db: AsyncSession = Depends(get_db)):
    """
    Public signup endpoint.
    MANDATORY SECURITY RULE: All public signups are strictly granted role 'hse_officer'.
    Admin accounts cannot be created publicly and require manual database/CLI provisioning.
    """
    # Check if user email already exists
    existing = await db.execute(select(User).where(User.email == payload.email.lower().strip()))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    # Hash password with bcrypt
    hashed = hash_password(payload.password)

    new_user = User(
        email=payload.email.lower().strip(),
        hashed_password=hashed,
        role="hse_officer",  # Strictly enforced
        full_name=payload.full_name.strip()
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # Record audit event
    audit = AuditEvent(
        user_id=new_user.id,
        action="user_signup",
        resource_type="user",
        resource_id=new_user.id,
        details_json='{"role": "hse_officer"}'
    )
    db.add(audit)
    await db.commit()

    token = create_access_token(user_id=new_user.id, role=new_user.role, email=new_user.email)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(new_user)
    )

@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    """
    User login endpoint.
    Provides generic authentication error message to prevent account enumeration.
    """
    result = await db.execute(select(User).where(User.email == payload.email.lower().strip()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password credentials."
        )

    # Generate JWT
    token = create_access_token(user_id=user.id, role=user.role, email=user.email)

    # Audit log login
    audit = AuditEvent(
        user_id=user.id,
        action="user_login",
        resource_type="session",
        resource_id=user.id,
        details_json='{"status": "success"}'
    )
    db.add(audit)
    await db.commit()

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Returns the authenticated user profile."""
    return UserResponse.model_validate(current_user)
