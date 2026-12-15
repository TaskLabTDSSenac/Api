import os
from locust import HttpUser, between, task, tag


class UsuarioTaskLab(HttpUser):
    wait_time = between(1, 2)

    def on_start(self):
        self.client.headers.update({
            "Authorization": f"Bearer {os.environ['TASKLAB_TOKEN']}"
        })

    @tag("perfil")
    @task
    def consultar_perfil(self):
        self.client.get("/users/me", name="GET /users/me")

    @tag("tarefas")
    @task
    def listar_tarefas(self):
        self.client.get("/tasks", name="GET /tasks")

    @tag("estatisticas")
    @task
    def consultar_estatisticas(self):
        self.client.get("/tasks/stats", name="GET /tasks/stats")
