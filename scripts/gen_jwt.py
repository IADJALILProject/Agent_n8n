import os, time
from jose import jwt
secret = os.getenv("JWT_SECRET", "change-me")
print(jwt.encode({"sub":"demo","exp":int(time.time())+24*3600}, secret, algorithm="HS256"))
