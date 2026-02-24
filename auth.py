from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from database import SessionLocal, UserTable
from typing import Optional
import bcrypt
from datetime import datetime, timedelta

# Simple in-memory session storage (replace with Redis in production)
active_sessions = {}  # {session_token: {"user_id": int, "expires": datetime}}


def get_db():
    """Database dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def create_session(user_id: int) -> str:
    """Create a new session for a user"""
    import secrets
    session_token = secrets.token_urlsafe(32)
    active_sessions[session_token] = {
        "user_id": user_id,
        "expires": datetime.now() + timedelta(hours=24)
    }
    return session_token


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> UserTable:
    """Dependency to get the current authenticated user"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    session_token = authorization.replace("Bearer ", "")
    
    session = active_sessions.get(session_token)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    
    if session["expires"] < datetime.now():
        del active_sessions[session_token]
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired"
        )
    
    user = db.query(UserTable).filter(UserTable.id == session["user_id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


def require_role(*allowed_roles: str):
    """Decorator to require specific roles for an endpoint"""
    def role_checker(current_user: UserTable = Depends(get_current_user)) -> UserTable:
        if current_user.role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker


# Convenience dependencies for common role combinations
def require_admin(current_user: UserTable = Depends(get_current_user)) -> UserTable:
    """Require Админ role"""
    if current_user.role_name != "Админ":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required (Админ)"
        )
    return current_user


def require_admin_or_planner(current_user: UserTable = Depends(get_current_user)) -> UserTable:
    """Require Админ or Планировщик role"""
    allowed_roles = ["Админ", "Планировщик"]
    if current_user.role_name not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
        )
    return current_user


def require_planner_or_above(current_user: UserTable = Depends(get_current_user)) -> UserTable:
    """Require Планировщик, Главный исполнитель, или Админ role"""
    allowed_roles = ["Планировщик", "Главный исполнитель", "Админ"]
    if current_user.role_name not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Planner, Main Performer, or Admin access required"
        )
    return current_user


def require_main_performer_or_admin(current_user: UserTable = Depends(get_current_user)) -> UserTable:
    """Require Главный исполнитель или Админ role"""
    allowed_roles = ["Главный исполнитель", "Админ"]
    if current_user.role_name not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Main Performer or Admin access required"
        )
    return current_user


def destroy_session(session_token: str) -> bool:
    """Destroy a session (logout)"""
    if session_token in active_sessions:
        del active_sessions[session_token]
        return True
    return False
