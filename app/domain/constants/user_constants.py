"""Límites del negocio para una cuenta de usuario."""

import re

# El nombre de usuario es el identificador de la cuenta y lo que guarda cada gasto en
# nombreUsuario. Por eso es corto, en minúsculas y no cambia nunca.
USERNAME_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9._-]{1,38}[a-z0-9])?$")
USERNAME_MIN = 3
USERNAME_MAX = 40

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EMAIL_MAX = 160

NAME_MIN = 3
NAME_MAX = 100

PASSWORD_MIN = 8
PASSWORD_MAX = 72  # bcrypt solo mira los primeros 72 bytes
