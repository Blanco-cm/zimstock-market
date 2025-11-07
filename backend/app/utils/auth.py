import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
import json
import base64

logger = logging.getLogger(__name__)

class SimpleJWT:
    """Simple JWT implementation without external dependencies"""
    
    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm

    def encode(self, payload: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Encode JWT token"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=15)
        
        payload = payload.copy()
        payload.update({
            "exp": expire.timestamp(),
            "iat": datetime.utcnow().timestamp()
        })
        
        # Create header
        header = {
            "alg": self.algorithm,
            "typ": "JWT"
        }
        
        # Encode header and payload
        header_encoded = base64.urlsafe_b64encode(
            json.dumps(header).encode()
        ).decode().rstrip('=')
        
        payload_encoded = base64.urlsafe_b64encode(
            json.dumps(payload).encode()
        ).decode().rstrip('=')
        
        # Create signature
        message = f"{header_encoded}.{payload_encoded}"
        signature = hmac.new(
            self.secret_key.encode(),
            message.encode(),
            hashlib.sha256
        ).digest()
        
        signature_encoded = base64.urlsafe_b64encode(signature).decode().rstrip('=')
        
        return f"{header_encoded}.{payload_encoded}.{signature_encoded}"

    def decode(self, token: str) -> Optional[Dict[str, Any]]:
        """Decode and verify JWT token"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None
            
            header_encoded, payload_encoded, signature_encoded = parts
            
            # Verify signature
            message = f"{header_encoded}.{payload_encoded}"
            expected_signature = hmac.new(
                self.secret_key.encode(),
                message.encode(),
                hashlib.sha256
            ).digest()
            
            signature = base64.urlsafe_b64decode(signature_encoded + '==')
            if not hmac.compare_digest(signature, expected_signature):
                return None
            
            # Decode payload
            payload_json = base64.urlsafe_b64decode(payload_encoded + '==')
            payload = json.loads(payload_json)
            
            # Check expiration
            if payload.get('exp', 0) < datetime.utcnow().timestamp():
                return None
                
            return payload
            
        except Exception as e:
            logger.error(f"Error decoding token: {e}")
            return None

# Password hashing context
class PasswordHasher:
    """Simple password hashing using SHA-256 with salt"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password with salt"""
        salt = secrets.token_hex(16)
        return f"{salt}${hashlib.sha256((salt + password).encode()).hexdigest()}"

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        try:
            salt, stored_hash = hashed_password.split('$')
            computed_hash = hashlib.sha256((salt + password).encode()).hexdigest()
            return hmac.compare_digest(computed_hash, stored_hash)
        except Exception:
            return False

# Global instances
jwt_manager = None
password_hasher = PasswordHasher()

def init_auth(secret_key: str):
    """Initialize authentication system"""
    global jwt_manager
    jwt_manager = SimpleJWT(secret_key)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create access token"""
    if jwt_manager is None:
        raise RuntimeError("Auth system not initialized")
    return jwt_manager.encode(data, expires_delta)

def create_refresh_token(data: dict) -> str:
    """Create refresh token"""
    if jwt_manager is None:
        raise RuntimeError("Auth system not initialized")
    return jwt_manager.encode(data, timedelta(days=30))

def verify_token(token: str) -> Optional[dict]:
    """Verify token"""
    if jwt_manager is None:
        return None
    return jwt_manager.decode(token)

def get_password_hash(password: str) -> str:
    """Get password hash"""
    return password_hasher.hash_password(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password"""
    return password_hasher.verify_password(plain_password, hashed_password)

def get_current_user(token: str):
    """Get current user from token (simplified version)"""
    from fastapi import HTTPException, status
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception
        
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
        
    return username