"""Login check for my API.
The website sends my Supabase access token in the header "Authorization: Bearer <token>".
get_current_user checks the token's signature with Supabase's public key, then returns my user id.
Any endpoint that depends on it answers 401 to requests without a valid token."""
import os

import jwt
from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
ISSUER = f"{SUPABASE_URL}/auth/v1"  # the "iss" claim in every token my project issues

# Downloads Supabase's public keys the first time they're needed, then keeps them for 10 minutes
jwks_client = jwt.PyJWKClient(f"{ISSUER}/.well-known/jwks.json", cache_keys=True, lifespan=600)


def get_current_user(authorization: str | None = Header(default=None)) -> str:
    # the header must exist and start with "Bearer "
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not signed in")
    token = authorization.removeprefix("Bearer ")

    # signature, expiry, audience and issuer must all be right
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],  # public-key algorithms only
            audience="authenticated",       # tokens of signed-in users
            issuer=ISSUER,                  # issued by my project, not another one
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired login")

    # 3. "sub" is the user's id (a UUID)
    return claims["sub"]