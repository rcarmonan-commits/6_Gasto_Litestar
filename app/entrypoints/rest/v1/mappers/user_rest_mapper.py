"""Traduce entre los DTO HTTP de cuentas y los de la capa de aplicación."""

from app.application.dto.command.user_commands import (
    CreateUserCommand,
    RegisterUserCommand,
    UpdateProfileCommand,
    UpdateUserCommand,
)
from app.application.dto.response.page_response import PageResponse
from app.application.dto.response.user_response import EventResponse, TokenResponse, UserResponse
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.request.auth_request_dto import RegisterRequestDto
from app.entrypoints.rest.v1.dto.request.user_request_dto import (
    CreateUserRequestDto,
    UpdateProfileRequestDto,
    UpdateUserRequestDto,
)
from app.entrypoints.rest.v1.dto.response.response_dto import (
    EventResponseDto,
    TokenResponseDto,
    UserPageDto,
    UserResponseDto,
)


class UserRestMapper:
    @staticmethod
    def to_register_command(dto: RegisterRequestDto) -> RegisterUserCommand:
        return RegisterUserCommand(
            username=dto.username, name=dto.nombre, email=dto.email, password=dto.password
        )

    @staticmethod
    def to_create_command(actor: Actor, dto: CreateUserRequestDto) -> CreateUserCommand:
        return CreateUserCommand(
            actor=actor,
            username=dto.username,
            name=dto.nombre,
            email=dto.email,
            password=dto.password,
            role=dto.rol,
            status=dto.estado,
        )

    @staticmethod
    def to_update_command(actor: Actor, user_id: int, dto: UpdateUserRequestDto) -> UpdateUserCommand:
        return UpdateUserCommand(
            actor=actor,
            user_id=user_id,
            name=dto.nombre,
            email=dto.email,
            password=dto.password,
            role=dto.rol,
            status=dto.estado,
        )

    @staticmethod
    def to_profile_command(actor: Actor, dto: UpdateProfileRequestDto) -> UpdateProfileCommand:
        return UpdateProfileCommand(
            actor=actor,
            name=dto.nombre,
            email=dto.email,
            current_password=dto.passwordActual,
            new_password=dto.passwordNueva,
        )

    @staticmethod
    def to_dto(user: UserResponse) -> UserResponseDto:
        return UserResponseDto(
            id=user.id,
            username=user.username,
            nombre=user.name,
            email=user.email,
            rol=user.role,
            estado=user.status,
            creadoEn=user.created_at,
            actualizadoEn=user.updated_at,
        )

    @classmethod
    def to_page_dto(cls, page: PageResponse[UserResponse]) -> UserPageDto:
        return UserPageDto(
            items=[cls.to_dto(u) for u in page.items],
            total=page.total,
            page=page.page,
            size=page.size,
            pages=page.pages,
        )

    @classmethod
    def to_token_dto(cls, token: TokenResponse) -> TokenResponseDto:
        return TokenResponseDto(
            accessToken=token.access_token,
            tokenType=token.token_type,
            expiresIn=token.expires_in,
            usuario=cls.to_dto(token.user),
        )

    @staticmethod
    def to_event_dto(event: EventResponse) -> EventResponseDto:
        return EventResponseDto(
            evento=event.name,
            ocurrioEn=event.occurred_at,
            realizadoPor=event.performed_by,
            datos=event.payload,
        )
