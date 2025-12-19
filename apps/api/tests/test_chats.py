import os
import uuid

import sqlalchemy as sa
from fastapi.testclient import TestClient

# Configure dedicated Postgres database for tests before importing the app
TEST_DB_NAME = os.getenv("TEST_DB_NAME", "chatbot_test")
DB_USER = os.getenv("POSTGRES_USER", "app")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "app")
DB_HOST = os.getenv("POSTGRES_HOST", "db")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")

ADMIN_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/postgres"
TEST_DB_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{TEST_DB_NAME}"

admin_engine = sa.create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
with admin_engine.connect() as conn:
    conn.execute(sa.text(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}"))
    conn.execute(sa.text(f"CREATE DATABASE {TEST_DB_NAME}"))

os.environ["DATABASE_URL"] = TEST_DB_URL

from src.db import Base, engine  # noqa: E402
from src.main import app  # noqa: E402

# Ensure fresh schema for each test run
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)


client = TestClient(app)


def _auth_headers() -> dict[str, str]:
    email = f"user-{uuid.uuid4()}@example.com"
    password = "secret123"
    resp = client.post("/auth/register", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_update_and_delete_conversation_flow():
    headers = _auth_headers()

    # Create conversation
    create_resp = client.post("/chats/", json={"title": "Conversación inicial"}, headers=headers)
    assert create_resp.status_code == 200, create_resp.text
    conv_id = create_resp.json()["id"]

    # Update title
    update_resp = client.put(f"/chats/{conv_id}", json={"title": "Título actualizado"}, headers=headers)
    assert update_resp.status_code == 200, update_resp.text
    updated = update_resp.json()
    assert updated["title"] == "Título actualizado"
    assert updated["id"] == conv_id
    assert "updated_at" in updated

    # Delete conversation
    delete_resp = client.delete(f"/chats/{conv_id}", headers=headers)
    assert delete_resp.status_code == 200, delete_resp.text
    assert delete_resp.json() == {"id": conv_id, "deleted": True}

    # Confirm it no longer appears in the list
    list_resp = client.get("/chats/", headers=headers)
    assert list_resp.status_code == 200, list_resp.text
    assert all(conv["id"] != conv_id for conv in list_resp.json())
