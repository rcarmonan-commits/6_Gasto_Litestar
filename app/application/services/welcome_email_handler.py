"""Manda el correo de bienvenida cuando se crea una cuenta.

Escucha el evento UserCreated. Ni el registro ni el alta por administrador saben que
este correo existe (principio abierto/cerrado): para agregar otra reacción a una cuenta
nueva se suscribe otro manejador, sin tocar esos servicios.
"""

import logging

from app.domain.events.domain_events import UserCreated
from app.domain.ports.output.infrastructure_ports import EmailMessage, EmailSenderPort

log = logging.getLogger(__name__)


class WelcomeEmailHandler:
    def __init__(self, sender: EmailSenderPort, app_name: str) -> None:
        self._sender = sender
        self._app_name = app_name

    def __call__(self, event: UserCreated) -> None:
        mensaje = EmailMessage(
            to=event.email,
            subject=f"Bienvenida a {self._app_name}",
            body=(
                f"Hola, {event.name}.\n\n"
                f"Tu cuenta '{event.username}' quedó creada con el rol {event.role}.\n"
                "Ya puedes iniciar sesión y registrar tus gastos.\n"
            ),
        )
        try:
            self._sender.send(mensaje)
        except Exception:  # un correo que falla nunca deshace el registro
            log.exception("No se pudo enviar el correo de bienvenida a %s", event.username)
