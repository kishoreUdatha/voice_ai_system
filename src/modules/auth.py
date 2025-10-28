"""
Authentication and Authorization Module
Handles JWT tokens, login, logout, and session management
"""

import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from typing import Optional, Dict, Any, Callable

# Secret key for JWT (should be in environment variable in production)
SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-this-in-production')
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours


def create_access_token(user_id: int, username: str, role: str = 'user') -> str:
    """
    Create JWT access token

    Args:
        user_id: User ID
        username: Username
        role: User role

    Returns:
        JWT token string
    """
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': expire,
        'iat': datetime.utcnow()
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode and verify JWT token

    Args:
        token: JWT token string

    Returns:
        Decoded payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        print("[ERROR] Token has expired")
        return None
    except jwt.InvalidTokenError as e:
        print(f"[ERROR] Invalid token: {e}")
        return None


def get_token_from_request() -> Optional[str]:
    """
    Extract token from request headers

    Returns:
        Token string if found, None otherwise
    """
    auth_header = request.headers.get('Authorization')

    if not auth_header:
        return None

    # Expected format: "Bearer <token>"
    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != 'bearer':
        return None

    return parts[1]


def get_current_user() -> Optional[Dict[str, Any]]:
    """
    Get current authenticated user from request

    Returns:
        User info dict if authenticated, None otherwise
    """
    token = get_token_from_request()

    if not token:
        return None

    payload = decode_token(token)
    return payload


def login_required(f: Callable) -> Callable:
    """
    Decorator to require authentication for endpoints

    Usage:
        @app.route('/api/protected')
        @login_required
        def protected_route():
            user = get_current_user()
            return jsonify({'message': f'Hello {user["username"]}'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()

        if not user:
            return jsonify({
                'success': False,
                'error': 'Authentication required',
                'code': 'UNAUTHORIZED'
            }), 401

        return f(*args, **kwargs)

    return decorated_function


def admin_required(f: Callable) -> Callable:
    """
    Decorator to require admin role for endpoints

    Usage:
        @app.route('/api/admin')
        @admin_required
        def admin_route():
            return jsonify({'message': 'Admin access granted'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()

        if not user:
            return jsonify({
                'success': False,
                'error': 'Authentication required',
                'code': 'UNAUTHORIZED'
            }), 401

        if user.get('role') != 'admin':
            return jsonify({
                'success': False,
                'error': 'Admin access required',
                'code': 'FORBIDDEN'
            }), 403

        return f(*args, **kwargs)

    return decorated_function


def optional_auth(f: Callable) -> Callable:
    """
    Decorator for optional authentication
    Endpoint works both with and without authentication

    Usage:
        @app.route('/api/public')
        @optional_auth
        def public_route():
            user = get_current_user()
            if user:
                return jsonify({'message': f'Hello {user["username"]}'})
            return jsonify({'message': 'Hello guest'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Just continue - authentication is optional
        return f(*args, **kwargs)

    return decorated_function


# Session management
class SessionManager:
    """Manage user sessions"""

    def __init__(self):
        """Initialize session manager"""
        self.sessions = {}  # In production, use Redis or database

    def create_session(self, user_id: int, token: str) -> str:
        """Create a new session"""
        session_id = f"session_{user_id}_{datetime.utcnow().timestamp()}"
        self.sessions[session_id] = {
            'user_id': user_id,
            'token': token,
            'created_at': datetime.utcnow(),
            'last_activity': datetime.utcnow()
        }
        return session_id

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID"""
        return self.sessions.get(session_id)

    def update_activity(self, session_id: str):
        """Update last activity timestamp"""
        if session_id in self.sessions:
            self.sessions[session_id]['last_activity'] = datetime.utcnow()

    def delete_session(self, session_id: str):
        """Delete session (logout)"""
        if session_id in self.sessions:
            del self.sessions[session_id]

    def cleanup_expired_sessions(self, max_age_hours: int = 24):
        """Clean up sessions older than max_age_hours"""
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        expired = [
            sid for sid, session in self.sessions.items()
            if session['last_activity'] < cutoff
        ]
        for sid in expired:
            del self.sessions[sid]
        return len(expired)


# Global session manager instance
session_manager = SessionManager()


if __name__ == "__main__":
    # Test authentication functions
    print("\n=== Testing Authentication Module ===\n")

    # Test token creation
    token = create_access_token(user_id=1, username="testuser", role="admin")
    print(f"✓ Token created: {token[:50]}...")

    # Test token decoding
    payload = decode_token(token)
    if payload:
        print(f"✓ Token decoded: user_id={payload['user_id']}, username={payload['username']}")

    # Test session management
    session_id = session_manager.create_session(1, token)
    print(f"✓ Session created: {session_id}")

    session = session_manager.get_session(session_id)
    if session:
        print(f"✓ Session retrieved: user_id={session['user_id']}")

    print("\n=== Authentication Module Test Complete ===\n")
