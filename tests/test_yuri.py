from contextlib import asynccontextmanager
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        with TestingSession() as session:
            yield session

    previous_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def isolated_lifespan(application):
        yield

    app.router.lifespan_context = isolated_lifespan
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.router.lifespan_context = previous_lifespan
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def register(client):
    return client.post(
        "/auth/register",
        json={"name": "Personagem UC12", "email": "qa.uc12@example.com", "password": "Teste@2026!"},
    )


def login(client, password="Teste@2026!"):
    return client.post(
        "/auth/login", json={"email": "qa.uc12@example.com", "password": password}
    )


def auth_headers(client):
    assert register(client).status_code == 201
    response = login(client)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_task(client, headers):
    response = client.post(
        "/tasks",
        headers=headers,
        json={"title": "Missão UC12 - tarefa original", "description": "Validar criação da tarefa"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_ct01_cadastro_valido_cria_conta(client):
    response = register(client)
    assert response.status_code == 201
    assert response.json()["email"] == "qa.uc12@example.com"
    assert "password" not in response.json()


def test_ct02_email_invalido_e_rejeitado(client):
    response = client.post(
        "/auth/register",
        json={"name": "Personagem UC12", "email": "email-invalido", "password": "Teste@2026!"},
    )
    assert response.status_code == 422


def test_ct03_login_com_conta_criada_emite_token(client):
    assert register(client).status_code == 201
    response = login(client)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_ct04_senha_incorreta_e_recusada(client):
    assert register(client).status_code == 201
    response = login(client, "incorreta")
    assert response.status_code == 401
    assert response.json()["detail"] == "E-mail ou senha inválidos."
    assert response.headers["www-authenticate"] == "Bearer"


def test_ct06_tarefa_sem_titulo_e_rejeitada(client):
    headers = auth_headers(client)
    response = client.post(
        "/tasks", headers=headers,
        json={"title": "", "description": "Descrição sem título"},
    )
    assert response.status_code == 422


def test_ct07_edicao_atualiza_titulo_e_descricao(client):
    headers = auth_headers(client)
    task_id = create_task(client, headers)
    response = client.put(
        f"/tasks/{task_id}", headers=headers,
        json={"title": "Missão UC12 - tarefa editada", "description": "Descrição atualizada"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Missão UC12 - tarefa editada"
    assert response.json()["description"] == "Descrição atualizada"


def test_ct08_tarefa_editada_passa_a_concluida(client):
    headers = auth_headers(client)
    task_id = create_task(client, headers)
    edited = client.put(
        f"/tasks/{task_id}", headers=headers,
        json={"title": "Missão UC12 - tarefa editada", "description": "Descrição atualizada"},
    )
    assert edited.status_code == 200
    response = client.patch(f"/tasks/{task_id}/complete", headers=headers)
    assert response.status_code == 200
    assert response.json()["completed"] is True


def test_ct09_excluir_tarefa_concluida_remove_da_lista(client):
    headers = auth_headers(client)
    task_id = create_task(client, headers)
    completed = client.patch(f"/tasks/{task_id}/complete", headers=headers)
    assert completed.status_code == 200
    response = client.delete(f"/tasks/{task_id}", headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/tasks", headers=headers).json() == []
    assert client.get(f"/tasks/{task_id}", headers=headers).status_code == 404
