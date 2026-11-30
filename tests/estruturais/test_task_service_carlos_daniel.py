"""Testes estruturais do TaskService com Repository simulado."""

from unittest.mock import Mock

import pytest

from app.exceptions import TaskAlreadyCompletedError, TaskNotFoundError
from app.schemas.task_schema import TaskCreate, TaskUpdate


@pytest.fixture
def test_settings(monkeypatch):
    """Configura o ambiente necessário sem criar diretório ou banco temporário."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///task_service_structural_tests.db")
    monkeypatch.setenv("JWT_SECRET_KEY", "chave-de-teste-estrutural-com-mais-de-32-bytes")


@pytest.fixture
def modulo_task_service(test_settings):
    from app.services import task_service

    return task_service


def test_create_task_encaminha_dados_ao_repository(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    repository.create.return_value = task
    service = modulo_task_service.TaskService(repository)
    data = TaskCreate(title="Estudar testes", description="Revisar services")

    result = service.create_task(7, data)

    assert result is task
    repository.create.assert_called_once_with(7, data.title, data.description)


@pytest.mark.parametrize(
    ("completed", "search", "expected_search"),
    [(True, "  urgente  ", "urgente"), (False, "   ", None), (None, None, None)],
)
def test_list_tasks_normaliza_busca_e_encaminha_filtros(
    modulo_task_service, completed, search, expected_search
):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    tasks = [Mock(spec=modulo_task_service.Task)]
    repository.list_by_user.return_value = tasks
    service = modulo_task_service.TaskService(repository)

    result = service.list_tasks(7, completed, search)

    assert result is tasks
    repository.list_by_user.assert_called_once_with(7, completed, expected_search)


def test_get_stats_calcula_percentual_com_tarefas(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.count_by_user.return_value = (4, 3, 1)
    service = modulo_task_service.TaskService(repository)

    result = service.get_stats(7)

    assert result.total == 4
    assert result.pending == 3
    assert result.completed == 1
    assert result.completion_percentage == 25.0
    repository.count_by_user.assert_called_once_with(7)


def test_get_stats_sem_tarefas_retorna_zero(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.count_by_user.return_value = (0, 0, 0)
    service = modulo_task_service.TaskService(repository)

    result = service.get_stats(7)

    assert result.completion_percentage == 0.0


def test_get_task_retorna_tarefa_encontrada(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    repository.get_by_id_and_user.return_value = task
    service = modulo_task_service.TaskService(repository)

    result = service.get_task(7, 12)

    assert result is task
    repository.get_by_id_and_user.assert_called_once_with(12, 7)


def test_get_task_ausente_levanta_erro(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.get_by_id_and_user.return_value = None
    service = modulo_task_service.TaskService(repository)

    with pytest.raises(TaskNotFoundError):
        service.get_task(7, 12)


def test_update_task_altera_e_salva_tarefa(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    repository.get_by_id_and_user.return_value = task
    repository.save.return_value = task
    service = modulo_task_service.TaskService(repository)
    data = TaskUpdate(title="Novo título", description="Nova descrição")

    result = service.update_task(7, 12, data)

    assert result is task
    assert task.title == data.title
    assert task.description == data.description
    repository.save.assert_called_once_with(task)


def test_update_task_inexistente_levanta_erro_sem_salvar(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.get_by_id_and_user.return_value = None
    service = modulo_task_service.TaskService(repository)
    data = TaskUpdate(title="Novo título", description=None)

    with pytest.raises(TaskNotFoundError):
        service.update_task(7, 12, data)

    repository.save.assert_not_called()


def test_complete_task_marca_e_salva_tarefa(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    task.completed = False
    repository.get_by_id_and_user.return_value = task
    repository.save.return_value = task
    service = modulo_task_service.TaskService(repository)

    result = service.complete_task(7, 12)

    assert result is task
    assert task.completed is True
    repository.save.assert_called_once_with(task)


def test_complete_task_ja_concluida_levanta_erro(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    task.completed = True
    repository.get_by_id_and_user.return_value = task
    service = modulo_task_service.TaskService(repository)

    with pytest.raises(TaskAlreadyCompletedError):
        service.complete_task(7, 12)

    repository.save.assert_not_called()


def test_complete_task_inexistente_levanta_erro(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.get_by_id_and_user.return_value = None
    service = modulo_task_service.TaskService(repository)

    with pytest.raises(TaskNotFoundError):
        service.complete_task(7, 12)

    repository.save.assert_not_called()


def test_delete_task_exclui_tarefa_encontrada(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    task = Mock(spec=modulo_task_service.Task)
    repository.get_by_id_and_user.return_value = task
    service = modulo_task_service.TaskService(repository)

    result = service.delete_task(7, 12)

    assert result is None
    repository.delete.assert_called_once_with(task)


def test_delete_task_inexistente_levanta_erro_sem_excluir(modulo_task_service):
    repository = Mock(spec=modulo_task_service.TaskRepository)
    repository.get_by_id_and_user.return_value = None
    service = modulo_task_service.TaskService(repository)

    with pytest.raises(TaskNotFoundError):
        service.delete_task(7, 12)

    repository.delete.assert_not_called()
