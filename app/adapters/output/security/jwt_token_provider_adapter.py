"""Emisión y validación de JWT firmados con HS256.

El token lleva quién es (sub, username) y qué rol tenía al entrar. Se firma con una
clave secreta de al menos 32 bytes que vive en una variable de entorno, nunca en el
código. Si alguien altera un solo carácter del token, la firma deja de coincidir.
"""

import uuid
from datetime import timedelta

import jwt

from app.common.helpers.clock import now_utc
from app.domain.constants.user_role import UserRole
from app.domain.exceptions.user_exceptions import InvalidTokenException
from app.domain.ports.output.token_provider_port import IssuedToken
from app.domain.value_objects.actor import Actor

ALGORITHM = "HS256"


class JwtTokenProviderAdapter:
    def __init__(self, secret: str, issuer: str, expires_minutes: int) -> None:
        if len(secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET debe tener al menos 32 bytes para firmar con HS256")
        self._secret = secret
        self._issuer = issuer
        self._ttl = timedelta(minutes=expires_minutes)

    def issue(self, actor: Actor) -> IssuedToken:
        ahora = now_utc()
        claims = {
            "sub": str(actor.user_id),
            "username": actor.username,
            "role": actor.role.value,
            "iss": self._issuer,
            "iat": ahora,
            "exp": ahora + self._ttl,
            "jti": uuid.uuid4().hex,
        }
        token = jwt.encode(claims, self._secret, algorithm=ALGORITHM)
        return IssuedToken(token=token, expires_in=int(self._ttl.total_seconds()))

    def verify(self, token: str) -> Actor:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                # Se fija el algoritmo: así nadie puede mandar un token con "alg": "none".
                algorithms=[ALGORITHM],
                issuer=self._issuer,
                options={"require": ["sub", "exp", "iat", "iss"]},
            )
            return Actor(
                user_id=int(claims["sub"]),
                username=str(claims["username"]),
                role=UserRole(claims["role"]),
            )
        except jwt.ExpiredSignatureError as exc:
            raise InvalidTokenException("El token expiró: inicia sesión de nuevo") from exc
        except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
            raise InvalidTokenException("El token no es válido") from exc
