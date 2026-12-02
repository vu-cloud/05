import json
import hashlib
import os
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import redis.asyncio as redis
from typing import List, Dict, Any

security = HTTPBearer()


REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD") or None

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True,
)

# Khóa công khai RS256 do bên phát JWT cung cấp.
PUBLIC_KEY = os.getenv("JWT_PUBLIC_KEY", "").replace("\\n", "\n")

def verify_token_and_role(allowed_roles: List[str]):
    """
    Middleware kiểm tra JWT token và Role của user.
    Có tích hợp Redis cache để giảm tải giải mã RS256.
    """
    async def role_checker(credentials: HTTPAuthorizationCredentials = Security(security)) -> Dict[str, Any]:
        token = credentials.credentials
        
        # Hash token để làm key lưu cache, bảo mật hơn việc lưu trực tiếp chuỗi token
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        cache_key = f"auth_cache:{token_hash}"

        # 1. Kiểm tra Cache (Redis)
        try:
            cached_payload = await redis_client.get(cache_key)
            if cached_payload:
                payload = json.loads(cached_payload)
            else:
                # 2. Nếu Cache miss, tiến hành giải mã JWT bằng Public Key (RS256)
                payload = jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"])
                # Lưu vào Cache 5 phút (300 giây)
                await redis_client.setex(cache_key, 300, json.dumps(payload))
                
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail={"error_code": "TOKEN_EXPIRED", "message": "Token đã hết hạn."})
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail={"error_code": "TOKEN_INVALID", "message": "Token không hợp lệ hoặc bị giả mạo."})
        except redis.RedisError as re:
            # Fallback nếu Redis bị sập: Vẫn cho phép giải mã thẳng JWT để không làm chết hệ thống
            try:
                payload = jwt.decode(token, PUBLIC_KEY, algorithms=["RS256"])
            except Exception:
                raise HTTPException(status_code=401, detail={"error_code": "TOKEN_ERROR", "message": "Lỗi xác thực token."})
        except Exception as e:
            raise HTTPException(status_code=500, detail={"error_code": "INTERNAL_ERROR", "message": "Lỗi hệ thống xác thực."})

        # 3. Xác thực Role (Phân quyền)
        user_role = payload.get("role")
        if not user_role or user_role not in allowed_roles:
            raise HTTPException(
                status_code=403, 
                detail={
                    "error_code": "FORBIDDEN_ROLE", 
                    "message": f"Yêu cầu quyền {allowed_roles}, nhưng bạn đang có quyền '{user_role}'."
                }
            )
            
        return payload
        
    return role_checker
