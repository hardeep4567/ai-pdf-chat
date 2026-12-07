import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user
from app.api.routes import chat, documents
from app.core.database import Base, get_db
from app.models.chat import Chat
from app.models.document import Document
from app.models.user import User


class PersistenceApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session_factory = sessionmaker(bind=self.engine)

        self.user = User(
            email="test@example.com",
            password_hash="not-used-in-this-test",
        )
        with self.session_factory() as db:
            db.add(self.user)
            db.commit()
            db.refresh(self.user)

        def override_get_db():
            db = self.session_factory()
            try:
                yield db
            finally:
                db.close()

        self.app = FastAPI()
        self.app.include_router(documents.router, prefix="/api/v1")
        self.app.include_router(chat.router, prefix="/api/v1")
        self.app.dependency_overrides[get_db] = override_get_db
        self.app.dependency_overrides[get_current_user] = lambda: self.user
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

    def test_upload_and_chat_are_persisted_and_returnable(self):
        async def fake_process_pdf(file_path: str) -> dict:
            self.assertTrue(Path(file_path).exists())
            return {
                "document_id": "doc-123",
                "total_chunks": 2,
                "message": "PDF processed successfully.",
            }

        with patch.object(
            documents.document_service,
            "process_pdf",
            new=fake_process_pdf,
        ):
            upload_response = self.client.post(
                "/api/v1/documents/upload",
                files={"file": ("notes.pdf", b"pdf content", "application/pdf")},
            )

        self.assertEqual(upload_response.status_code, 200)
        self.assertEqual(upload_response.json()["document_id"], "doc-123")

        documents_response = self.client.get("/api/v1/documents/")
        self.assertEqual(documents_response.status_code, 200)
        self.assertEqual(
            documents_response.json()[0]["filename"],
            "notes.pdf",
        )

        async def fake_chat(question: str, document_id: str) -> str:
            self.assertEqual(question, "Summarize this PDF")
            self.assertEqual(document_id, "doc-123")
            return "Here is the summary."

        with patch.object(chat.chat_service, "chat", new=fake_chat):
            chat_response = self.client.post(
                "/api/v1/chat/",
                json={
                    "question": "Summarize this PDF",
                    "document_id": "doc-123",
                },
            )

        self.assertEqual(chat_response.status_code, 200)
        self.assertEqual(chat_response.json()["answer"], "Here is the summary.")

        history_response = self.client.get("/api/v1/chat/doc-123")
        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(len(history_response.json()), 1)
        self.assertEqual(
            history_response.json()[0]["question"],
            "Summarize this PDF",
        )

        with self.session_factory() as db:
            other_user = User(
                email="other@example.com",
                password_hash="not-used-in-this-test",
            )
            db.add(other_user)
            db.flush()
            other_document = Document(
                document_id="other-doc",
                user_id=other_user.id,
                filename="private.pdf",
                file_path="private.pdf",
            )
            db.add(other_document)
            db.add(
                Chat(
                    document_id=other_document.document_id,
                    question="Private question",
                    answer="Private answer",
                )
            )
            db.flush()
            other_chat_id = (
                db.query(Chat.id)
                .filter(Chat.document_id == other_document.document_id)
                .scalar()
            )
            db.commit()

        user_history = self.client.get("/api/v1/chat/history")
        self.assertEqual(user_history.status_code, 200)
        self.assertEqual(len(user_history.json()), 1)
        self.assertEqual(
            user_history.json()[0]["document_id"],
            "doc-123",
        )
        self.assertEqual(
            user_history.json()[0]["document_name"],
            "notes.pdf",
        )
        self.assertEqual(
            user_history.json()[0]["question"],
            "Summarize this PDF",
        )

        chat_id = user_history.json()[0]["id"]
        delete_response = self.client.delete(
            f"/api/v1/chat/history/{chat_id}"
        )
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(
            self.client.get("/api/v1/chat/doc-123").json(),
            [],
        )

        foreign_delete_response = self.client.delete(
            f"/api/v1/chat/history/{other_chat_id}"
        )
        self.assertEqual(foreign_delete_response.status_code, 404)
        self.assertEqual(
            self.client.get("/api/v1/chat/history").status_code,
            200,
        )

    def test_delete_document_removes_file_vectors_and_all_chat_history(self):
        async def fake_process_pdf(file_path: str) -> dict:
            return {
                "document_id": "doc-to-delete",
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
                files={"file": ("delete-me.pdf", b"pdf content", "application/pdf")},
            )

        self.assertEqual(upload_response.status_code, 200)
        with self.session_factory() as db:
            document = (
                db.query(Document)
                .filter(Document.document_id == "doc-to-delete")
                .one()
            )
            file_path = Path(document.file_path)
            db.add(
                Chat(
                    document_id=document.document_id,
                    question="Question to delete",
                    answer="Answer to delete",
                )
            )
            other_user = User(
                email="another-user@example.com",
                password_hash="not-used-in-this-test",
            )
            db.add(other_user)
            db.flush()
            db.add(
                Document(
                    document_id="private-doc",
                    user_id=other_user.id,
                    filename="private.pdf",
                    file_path="private.pdf",
                )
            )
            db.commit()

        foreign_delete = self.client.delete(
            "/api/v1/documents/private-doc"
        )
        self.assertEqual(foreign_delete.status_code, 404)

        with patch.object(documents.vector_store, "delete_document") as delete_vectors:
            response = self.client.delete("/api/v1/documents/doc-to-delete")

        self.assertEqual(response.status_code, 204)
        delete_vectors.assert_called_once_with("doc-to-delete")
        self.assertFalse(file_path.exists())
        self.assertEqual(self.client.get("/api/v1/documents/").json(), [])
        self.assertEqual(self.client.get("/api/v1/chat/history").json(), [])
        self.assertEqual(
            self.client.get("/api/v1/chat/doc-to-delete").status_code,
            404,
        )

        missing_response = self.client.delete(
            "/api/v1/documents/doc-to-delete"
        )
        self.assertEqual(missing_response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
