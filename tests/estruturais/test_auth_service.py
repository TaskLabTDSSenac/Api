import os
import secrets
from unittest.mock import MagicMock, patch

import pytest

import sqlite3

from sqlalchemy.exc import IntegrityError

os.environ["JWT_SECRET_KEY"] = secrets.token_hex(32)
os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"

from app.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from app.schemas.auth_schema import LoginRequest
from app.schemas.user_schema import UserCreate
from app.services.auth_service import AuthService


def test_cadastro_com_email_disponivel():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch(
        "app.services.auth_service.hash_password",
        return_value="hash-de-teste",
    ) as gerar_hash:
        AuthService(repositorio).register(dados)

    gerar_hash.assert_called_once_with("SenhaSegura123")
    repositorio.create.assert_called_once_with(
        "Ana Teste",
        "ana@example.com",
        "hash-de-teste",
    )


def test_cadastro_com_email_ja_existente():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = object()

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch("app.services.auth_service.hash_password") as gerar_hash:
        with pytest.raises(EmailAlreadyExistsError):
            AuthService(repositorio).register(dados)

    repositorio.get_by_email.assert_called_once_with("ana@example.com")
    gerar_hash.assert_not_called()
    repositorio.create.assert_not_called()


def test_login_com_usuario_inexistente():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    dados = LoginRequest(
        email="desconhecido@example.com",
        password="SenhaErrada123",
    )

    with patch(
        "app.services.auth_service.verify_password",
        return_value=False,
    ) as verificar_senha:
        with pytest.raises(InvalidCredentialsError):
            AuthService(repositorio).login(dados)

    repositorio.get_by_email.assert_called_once_with(
        "desconhecido@example.com"
    )
    verificar_senha.assert_called_once()
    assert verificar_senha.call_args.args[0] == "SenhaErrada123"


def test_login_com_senha_incorreta():
    repositorio = MagicMock()
    usuario = MagicMock()
    usuario.password_hash = "hash-cadastrado"
    repositorio.get_by_email.return_value = usuario

    dados = LoginRequest(
        email="ana@example.com",
        password="SenhaErrada123",
    )

    with patch(
        "app.services.auth_service.verify_password",
        return_value=False,
    ) as verificar_senha:
        with pytest.raises(InvalidCredentialsError):
            AuthService(repositorio).login(dados)

    verificar_senha.assert_called_once_with(
        "SenhaErrada123",
        "hash-cadastrado",
    )


def test_login_com_credenciais_validas():
    repositorio = MagicMock()
    usuario = MagicMock()
    usuario.id = 42
    usuario.password_hash = "hash-cadastrado"
    repositorio.get_by_email.return_value = usuario

    dados = LoginRequest(
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with (
        patch(
            "app.services.auth_service.verify_password",
            return_value=True,
        ),
        patch(
            "app.services.auth_service.create_access_token",
            return_value="token-de-teste",
        ) as criar_token,
    ):
        resposta = AuthService(repositorio).login(dados)

    assert resposta.access_token == "token-de-teste"
    assert resposta.token_type == "bearer"
    criar_token.assert_called_once_with(42)


def test_cadastro_trata_duplicidade_detectada_pelo_banco():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    erro_sqlite = sqlite3.IntegrityError(
        "UNIQUE constraint failed: users.email"
    )
    erro_sqlite.sqlite_errorcode = sqlite3.SQLITE_CONSTRAINT_UNIQUE

    erro_banco = IntegrityError(
        "INSERT INTO users (email) VALUES (?)",
        ("ana@example.com",),
        erro_sqlite,
    )
    repositorio.create.side_effect = erro_banco

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch(
        "app.services.auth_service.hash_password",
        return_value="hash-de-teste",
    ):
        with pytest.raises(EmailAlreadyExistsError) as erro:
            AuthService(repositorio).register(dados)

    assert erro.value.__cause__ is erro_banco
    repositorio.create.assert_called_once_with(
        "Ana Teste",
        "ana@example.com",
        "hash-de-teste",
    )


def test_cadastro_propaga_integridade_de_outra_origem():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    erro_banco = IntegrityError(
        "INSERT INTO users (email) VALUES (?)",
        ("ana@example.com",),
        Exception("erro externo ao banco"),
    )
    repositorio.create.side_effect = erro_banco

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch(
        "app.services.auth_service.hash_password",
        return_value="hash-de-teste",
    ):
        with pytest.raises(IntegrityError) as erro:
            AuthService(repositorio).register(dados)

    assert erro.value is erro_banco


def test_cadastro_propaga_integridade_sqlite_com_outro_codigo():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    erro_sqlite = sqlite3.IntegrityError("NOT NULL constraint failed: users.name")
    erro_sqlite.sqlite_errorcode = sqlite3.SQLITE_CONSTRAINT_NOTNULL

    erro_banco = IntegrityError(
        "INSERT INTO users (name) VALUES (?)",
        (None,),
        erro_sqlite,
    )
    repositorio.create.side_effect = erro_banco

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch(
        "app.services.auth_service.hash_password",
        return_value="hash-de-teste",
    ):
        with pytest.raises(IntegrityError) as erro:
            AuthService(repositorio).register(dados)

    assert erro.value is erro_banco


def test_cadastro_propaga_restricao_unica_de_outra_coluna():
    repositorio = MagicMock()
    repositorio.get_by_email.return_value = None

    erro_sqlite = sqlite3.IntegrityError(
        "UNIQUE constraint failed: users.name"
    )
    erro_sqlite.sqlite_errorcode = sqlite3.SQLITE_CONSTRAINT_UNIQUE

    erro_banco = IntegrityError(
        "INSERT INTO users (name) VALUES (?)",
        ("Ana Teste",),
        erro_sqlite,
    )
    repositorio.create.side_effect = erro_banco

    dados = UserCreate(
        name="Ana Teste",
        email="ana@example.com",
        password="SenhaSegura123",
    )

    with patch(
        "app.services.auth_service.hash_password",
        return_value="hash-de-teste",
    ):
        with pytest.raises(IntegrityError) as erro:
            AuthService(repositorio).register(dados)

    assert erro.value is erro_banco