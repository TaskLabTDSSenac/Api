from unittest.mock import Mock

import pytest

from app.exceptions import EmailAlreadyExistsError
from app.schemas.user_schema import UserCreate


@pytest.fixture
def modulo_auth_service(test_settings):
    # Configure o ambiente antes de importar o serviço.
    from app.services import auth_service
    return auth_service


def test_criar_usuario(modulo_auth_service):
    repository = Mock(spec=modulo_auth_service.UserRepository)
    usuario = modulo_auth_service.User(id=1, name="Zeca", email="zeca@gmail.com", password_hash="hash")
    repository.get_by_email.return_value = None
    repository.create.return_value = usuario

    service = modulo_auth_service.AuthService(repository=repository)
    resultado = service.register(UserCreate(name="Zeca", email="zeca@gmail.com", password="senha-forte"))

    assert resultado.email == "zeca@gmail.com"
    repository.get_by_email.assert_called_once_with("zeca@gmail.com")
    repository.create.assert_called_once()


def test_criar_usuario_email_duplicado(modulo_auth_service):
    repository = Mock(spec=modulo_auth_service.UserRepository)
    repository.get_by_email.return_value = object()

    service = modulo_auth_service.AuthService(repository=repository)

    with pytest.raises(EmailAlreadyExistsError):
        service.register(UserCreate(name="Zeca", email="duplicado@gmail.com", password="senha-forte"))

    repository.create.assert_not_called()
