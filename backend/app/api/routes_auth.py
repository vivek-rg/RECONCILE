"""Authentication and Multi-Tenant Access Routes for RECONCILE Enterprise."""

from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.models.enterprise import Organization, EnterpriseUser
from app.auth.security import verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication & Multi-Tenancy"])


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    department: str
    organization_id: str
    organization_name: str
    organization_type: str  # 'buyer' | 'seller'
    organization_slug: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_sync_db),
) -> EnterpriseUser:
    """Dependency extracting and verifying the authenticated user from JWT header."""
    if not authorization or not authorization.startswith("Bearer "):
        # In demo development mode, fallback to default buyer if no token is passed
        default_buyer = db.query(EnterpriseUser).filter(EnterpriseUser.email == "buyer@gmail.com").first()
        if default_buyer:
            return default_buyer
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer authentication token",
        )

    token = authorization.split(" ")[1]
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or expired",
        )

    user = db.query(EnterpriseUser).filter(EnterpriseUser.id == payload["sub"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found")

    return user


def get_current_user_context(
    user: EnterpriseUser = Depends(get_current_user),
) -> Dict[str, Any]:
    """Provides validated user context dictionary including organization_id and role."""
    return {
        "user_id": user.id,
        "email": user.email,
        "organization_id": user.organization_id,
        "role": user.role,
        "department": user.department,
    }



@router.post("/login", response_model=LoginResponse)
def login(creds: LoginRequest, db: Session = Depends(get_sync_db)):
    """Authenticate user with email and password and return scoped JWT token."""
    user = db.query(EnterpriseUser).filter(EnterpriseUser.email == creds.email.lower().strip()).first()
    if not user or not verify_password(creds.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. For demo, use password '123'.",
        )

    org = db.query(Organization).filter(Organization.id == user.organization_id).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Organization record missing")

    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "org_id": str(org.id),
        "org_type": org.type,
        "role": user.role,
    }
    token = create_access_token(token_data)

    user_resp = UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        department=user.department,
        organization_id=str(org.id),
        organization_name=org.name,
        organization_type=org.type,
        organization_slug=org.slug,
    )

    return LoginResponse(access_token=token, user=user_resp)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: EnterpriseUser = Depends(get_current_user), db: Session = Depends(get_sync_db)):
    """Return currently authenticated profile and organization context."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        department=current_user.department,
        organization_id=str(org.id) if org else "",
        organization_name=org.name if org else "Apex Mobile Technologies Inc.",
        organization_type=org.type if org else "buyer",
        organization_slug=org.slug if org else "apex-mobile",
    )


@router.get("/demo-accounts")
def list_demo_accounts(db: Session = Depends(get_sync_db)):
    """List available seeded demo accounts for 1-click UI role switching."""
    users = db.query(EnterpriseUser).all()
    accounts = []
    for u in users:
        org = db.query(Organization).filter(Organization.id == u.organization_id).first()
        accounts.append({
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "organization_id": str(u.organization_id),
            "organization_name": org.name if org else "Unknown",
            "organization_type": org.type if org else "buyer",
            "organization_slug": org.slug if org else "",
            "badge": "BUYER" if (org and org.type == "buyer") else "SELLER",
        })
    return {"accounts": accounts}
