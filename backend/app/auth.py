"""Login check for my API.
The website sends my Supabase access token in the header "Authorization: Bearer <token>".
get_current_user checks the token's signature with Supabase's public key, then returns my user id.
Any endpoint that depends on it answers 401 to requests without a valid token,
and 503 when it can't check logins right now (Supabase's keys couldn't be downloaded)."""
import os

import jwt
from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
ISSUER = f"{SUPABASE_URL}/auth/v1"  # the "iss" claim in every token my project issues

CLOCK_LEEWAY = 30  # seconds: a token made a moment ago can look "from the future" if my clock is a bit behind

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
            leeway=CLOCK_LEEWAY,            # allow a small clock difference between my server and Supabase
        )
    except jwt.PyJWKClientConnectionError:
        # the keys couldn't be downloaded: a problem on my side, not a bad login, so I don't answer 401
        # (401 makes the website sign the user out)
        raise HTTPException(status_code=503, detail="Can't check logins right now. Try again in a moment")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired login")

    # 3. "sub" is the user's id (a UUID)
    return claims["sub"]