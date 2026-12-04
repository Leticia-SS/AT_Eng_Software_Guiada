import jwt
from datetime import datetime, timedelta, timezone

JWT_SECRET = "troque-este-segredo"  # o mesmo do main.py
JWT_ALGORITHM = "HS256"

payload = {
    "sub": "comerciante-1",  # o comerciante_id
    "exp": datetime.now(timezone.utc) + timedelta(hours=24),
}

token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
print(token)
