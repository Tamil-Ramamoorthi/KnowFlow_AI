import asyncio
from datetime import datetime, timedelta, timezone
import json

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth.jwt import SupabaseJWTVerifier, TokenValidationError
from app.config.settings import Settings


@pytest.fixture
def signing_material():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    return private_key, public_jwk


def test_supabase_jwt_verifier_validates_issuer_audience_and_subject(signing_material):
    private_key, public_jwk = signing_material
    settings = Settings(
        _env_file=None,
        SUPABASE_URL="https://project.example",
        SUPABASE_JWT_ISSUER="https://project.example/auth/v1",
        SUPABASE_JWKS_URL="https://project.example/auth/v1/.well-known/jwks.json",
        SUPABASE_JWT_AUDIENCE="authenticated",
    )
    token = jwt.encode(
        {"sub": "user-1", "email": "student@example.com", "aud": "authenticated", "iss": "https://project.example/auth/v1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [{"kid": "test-key", "kty": "RSA", **public_jwk}]}))
    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            verifier = SupabaseJWTVerifier(settings, client)
            return await verifier.verify(token)
    user = asyncio.run(run())
    assert user.id == "user-1"
    assert user.email == "student@example.com"


def test_supabase_jwt_verifier_rejects_expired_tokens(signing_material):
    private_key, public_jwk = signing_material
    settings = Settings(
        _env_file=None,
        SUPABASE_URL="https://project.example",
        SUPABASE_JWT_ISSUER="https://project.example/auth/v1",
        SUPABASE_JWKS_URL="https://project.example/auth/v1/.well-known/jwks.json",
    )
    token = jwt.encode(
        {"sub": "user-1", "aud": "authenticated", "iss": "https://project.example/auth/v1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [{"kid": "test-key", "kty": "RSA", **public_jwk}]}))
    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            verifier = SupabaseJWTVerifier(settings, client)
            with pytest.raises(TokenValidationError):
                await verifier.verify(token)
    asyncio.run(run())
