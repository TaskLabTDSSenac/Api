"""Testes estruturais do UserService com Repository e segurança simulados."""

from unittest.mock import Mock, patch

import pytest

from app.exceptions import IncorrectCurrentPasswordError, SamePasswordError
from app.schemas.user_schema import PasswordChangeRequest


@pytest.fixture
def test_settings(monkeypatch):
    """Configura o ambiente necessário sem criar diretório ou banco temporário."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///user_service_structural_tests.db")
    monkeypatch.setenv("JWT_SECRET_KEY", "chave-de-teste-estrutural-com-mais-de-32-bytes")


@pytest.fixture
def modulo_user_service(test_settings):
    from app.services import user_service

    return user_service


def test_change_password_com_senha_atual_valida(modulo_user_service):
    repository = Mock(spec=modulo_user_service.UserRepository)
    user = Mock(spec=modulo_user_service.User)
    user.password_hash = "hash-atual"
    service = modulo_user_service.UserService(repository)
    data = PasswordChangeRequest(
        current_password="SenhaAtual123", new_password="SenhaNova456"
    )

    with patch.object(modulo_user_service, "verify_password", return_value=True) as verify:
        with patch.object(modulo_user_service, "hash_password", return_value="hash-novo") as hash_pw:
            result = service.change_password(user, data)

    assert result is None
    verify.assert_called_once_with(data.current_password, "hash-atual")
    hash_pw.assert_called_once_with(data.new_password)
    repository.update_password.assert_called_once_with(user, "hash-novo")


def test_change_password_com_senha_atual_incorreta(modulo_user_service):
    # Cria um Repository falso, limitado aos métodos existentes no UserRepository.
    repository = Mock(spec=modulo_user_service.UserRepository)
    # Cria um usuário falso, sem consultar ou alterar o banco de dados.
    user = Mock(spec=modulo_user_service.User)
    # Define o hash que o Service usará para validar a senha atual.
    user.password_hash = "hash-atual"
    # Injeta o Repository falso no UserService que será testado.
    service = modulo_user_service.UserService(repository)
    # Cria uma senha atual e uma nova senha válidas para o schema de entrada.
    data = PasswordChangeRequest(
        current_password="SenhaErrada123", new_password="SenhaNova456"
    )

    # Simula uma senha incorreta sem executar a verificação real de hash.
    with patch.object(modulo_user_service, "verify_password", return_value=False) as verify:
        # Observa hash_password para garantir que ela não seja chamada neste erro.
        with patch.object(modulo_user_service, "hash_password") as hash_pw:
            # Exige que o Service informe que a senha atual está incorreta.
            with pytest.raises(IncorrectCurrentPasswordError):
                # Executa o método real do Service com as dependências de segurança simuladas.
                service.change_password(user, data)

    # Confere que a senha informada foi validada contra o hash armazenado no usuário.
    verify.assert_called_once_with(data.current_password, "hash-atual")
    # Confirma que nenhuma senha nova foi calculada após a validação falhar.
    hash_pw.assert_not_called()
    # Confirma que o Repository não foi solicitado a atualizar a senha.
    repository.update_password.assert_not_called()


def test_change_password_rejeita_senha_nova_igual_a_atual(modulo_user_service):
    repository = Mock(spec=modulo_user_service.UserRepository)
    user = Mock(spec=modulo_user_service.User)
    user.password_hash = "hash-atual"
    service = modulo_user_service.UserService(repository)
    data = PasswordChangeRequest(
        current_password="MesmaSenha123", new_password="MesmaSenha123"
    )

    with patch.object(modulo_user_service, "verify_password", return_value=True) as verify:
        with patch.object(modulo_user_service, "hash_password") as hash_pw:
            with pytest.raises(SamePasswordError):
                service.change_password(user, data)

    verify.assert_called_once_with(data.current_password, "hash-atual")
    hash_pw.assert_not_called()
    repository.update_password.assert_not_called()
