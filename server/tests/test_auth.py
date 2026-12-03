import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes import auth, chat, documents
from app.core.database import Base, get_db
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.services.auth_service import hash_refresh_token


class AuthenticationApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        def override_get_db():
            db = self.session_factory()
            try:
                yield db
            finally:
                db.close()

        self.app = FastAPI()
        self.app.include_router(auth.router, prefix="/api/v1")
        self.app.include_router(documents.router, prefix="/api/v1")
        self.app.include_router(chat.router, prefix="/api/v1")
        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)

        self.upload_dir = tempfile.TemporaryDirectory()
        self.original_upload_dir = documents.UPLOAD_DIR
        documents.UPLOAD_DIR = Path(self.upload_dir.name)

    def tearDown(self):
        documents.UPLOAD_DIR = self.original_upload_dir
        self.upload_dir.cleanup()
        self.app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def signup(self, email: str) -> dict:
        response = self.client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": "correct horse battery"},
        )
        self.last_auth_response = response
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_refresh_rotation_and_logout(self):
        signup = self.signup("person@example.com")
        self.assertEqual(signup["user"]["email"], "person@example.com")
        self.assertNotIn("refresh_token", signup)
        self.assertIn(
            "HttpOnly",
            self.last_auth_response.headers.get("set-cookie", ""),
        )

        old_refresh_token = self.client.cookies.get("refresh_token")
        old_access_token = signup["access_token"]
        refresh_response = self.client.post("/api/v1/auth/refresh")

        self.assertEqual(refresh_response.status_code, 200, refresh_response.text)
        self.assertNotEqual(refresh_response.json()["access_token"], old_access_token)
        new_refresh_token = self.client.cookies.get("refresh_token")
        self.assertNotEqual(new_refresh_token, old_refresh_token)

        with self.session_factory() as db:
            sessions = db.query(RefreshSession).all()
            self.assertEqual(len(sessions), 2)
            self.assertEqual(len({session.family_id for session in sessions}), 1)
            self.assertTrue(
                any(
                    session.token_hash == hash_refresh_token(old_refresh_token)
                    and session.revoked_at is not None
                    for session in sessions
                )
            )
            self.assertTrue(
                any(
                    session.token_hash == hash_refresh_token(new_refresh_token)
                    and session.revoked_at is None
                    for session in sessions
                )
            )

        replay_client = TestClient(self.app)
        replay_response = replay_client.post(
            "/api/v1/auth/refresh",
            headers={"Cookie": f"refresh_token={old_refresh_token}"},
        )
        self.assertEqual(replay_response.status_code, 401)

        revoked_family_response = self.client.post("/api/v1/auth/refresh")
        self.assertEqual(revoked_family_response.status_code, 401)

        logout_response = self.client.post("/api/v1/auth/logout")
        self.assertEqual(logout_response.status_code, 204)
        self.assertIsNone(self.client.cookies.get("refresh_token"))

        next_refresh = self.client.post("/api/v1/auth/refresh")
        self.assertEqual(next_refresh.status_code, 401)

    def test_login_verifies_password_and_hides_account_lookup(self):
        self.signup("person@example.com")

        valid_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "PERSON@example.com",
                "password": "correct horse battery",
            },
        )
        self.assertEqual(valid_login.status_code, 200, valid_login.text)
        self.assertEqual(valid_login.json()["user"]["email"], "person@example.com")

        invalid_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "person@example.com",
                "password": "incorrect password",
            },
        )
        unknown_login = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": "unknown@example.com",
                "password": "incorrect password",
            },
        )
        self.assertEqual(invalid_login.status_code, 401)
        self.assertEqual(unknown_login.status_code, 401)
        self.assertEqual(invalid_login.json(), unknown_login.json())

    def test_documents_and_chat_history_are_isolated_by_user(self):
        first_user = self.signup("first@example.com")
        first_headers = {
            "Authorization": f"Bearer {first_user['access_token']}"
        }

        async def fake_process_pdf(file_path: str) -> dict:
            self.assertTrue(Path(file_path).exists())
            return {
                "document_id": "doc-owned-by-first-user",
                "total_chunks": 1,
                "message": "PDF processed successfully.",
            }

        with patch.object(
            documents.document_service,
            "process_pdf",
            new=fake_process_pdf,
        ):
            upload_response = self.client.post(
                "/api/v1/documents/upload",
                headers=first_headers,
                files={"file": ("notes.pdf", b"pdf content", "application/pdf")},
            )
        self.assertEqual(upload_response.status_code, 200, upload_response.text)

        async def fake_chat(question: str, document_id: str) -> str:
            return "A saved answer."

        with patch.object(chat.chat_service, "chat", new=fake_chat):
            chat_response = self.client.post(
                "/api/v1/chat/",
                headers=first_headers,
                json={
                    "question": "What does this say?",
                    "document_id": "doc-owned-by-first-user",
                },
            )
        self.assertEqual(chat_response.status_code, 200, chat_response.text)

        saved_documents = self.client.get(
            "/api/v1/documents/",
            headers=first_headers,
        )
        saved_history = self.client.get(
            "/api/v1/chat/doc-owned-by-first-user",
            headers=first_headers,
        )
        self.assertEqual(len(saved_documents.json()), 1)
        self.assertEqual(len(saved_history.json()), 1)

        second_user = self.signup("second@example.com")
        second_headers = {
            "Authorization": f"Bearer {second_user['access_token']}"
        }
        other_documents = self.client.get(
            "/api/v1/documents/",
            headers=second_headers,
        )
        other_history = self.client.get(
            "/api/v1/chat/doc-owned-by-first-user",
            headers=second_headers,
        )
        self.assertEqual(other_documents.status_code, 200)
        self.assertEqual(other_documents.json(), [])
        self.assertEqual(other_history.status_code, 404)


if __name__ == "__main__":
    unittest.main()
