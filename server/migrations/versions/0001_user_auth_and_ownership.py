"""Add user accounts, refresh sessions, and document ownership."""

from alembic import op
import sqlalchemy as sa


revision = "0001_user_auth"
down_revision = None
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _has_index(table_name: str, index_name: str) -> bool:
    return any(
        index["name"] == index_name
        for index in _inspector().get_indexes(table_name)
    )


def _has_foreign_key(
    table_name: str,
    constrained_columns: list[str],
) -> bool:
    return any(
        foreign_key["constrained_columns"] == constrained_columns
        for foreign_key in _inspector().get_foreign_keys(table_name)
    )


def upgrade() -> None:
    inspector = _inspector()
    existing_tables = set(inspector.get_table_names())

    if "users" not in existing_tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("email", sa.String(length=320), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )

    if "documents" not in existing_tables:
        op.create_table(
            "documents",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("document_id", sa.String(length=36), nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("file_path", sa.String(length=500), nullable=False),
            sa.Column("uploaded_at", sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_documents_id", "documents", ["id"])

    if not _has_index("documents", "ix_documents_document_id"):
        op.create_index(
            "ix_documents_document_id",
            "documents",
            ["document_id"],
            unique=True,
        )

    if "chat_history" not in existing_tables:
        op.create_table(
            "chat_history",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("document_id", sa.String(length=36), nullable=False),
            sa.Column("question", sa.Text(), nullable=False),
            sa.Column("answer", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(
                ["document_id"],
                ["documents.document_id"],
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_chat_history_id", "chat_history", ["id"])
        op.create_index(
            "ix_chat_history_document_id",
            "chat_history",
            ["document_id"],
        )

    if "refresh_sessions" not in existing_tables:
        op.create_table(
            "refresh_sessions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("family_id", sa.String(length=36), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("replaced_by_token_hash", sa.String(length=64)),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(
                ["user_id"],
                ["users.id"],
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_refresh_sessions_id", "refresh_sessions", ["id"])

    if not _has_index("users", "ix_users_id"):
        op.create_index("ix_users_id", "users", ["id"])
    if not _has_index("users", "ix_users_email"):
        op.create_index("ix_users_email", "users", ["email"], unique=True)

    if not _has_index("refresh_sessions", "ix_refresh_sessions_user_id"):
        op.create_index(
            "ix_refresh_sessions_user_id",
            "refresh_sessions",
            ["user_id"],
        )
    if not _has_index("refresh_sessions", "ix_refresh_sessions_family_id"):
        op.create_index(
            "ix_refresh_sessions_family_id",
            "refresh_sessions",
            ["family_id"],
        )
    if not _has_index("refresh_sessions", "ix_refresh_sessions_token_hash"):
        op.create_index(
            "ix_refresh_sessions_token_hash",
            "refresh_sessions",
            ["token_hash"],
            unique=True,
        )

    document_columns = {
        column["name"]
        for column in _inspector().get_columns("documents")
    }
    document_foreign_key_exists = _has_foreign_key(
        "documents",
        ["user_id"],
    )
    document_index_exists = _has_index("documents", "ix_documents_user_id")
    if (
        "user_id" not in document_columns
        or not document_foreign_key_exists
        or not document_index_exists
    ):
        with op.batch_alter_table(
            "documents",
            recreate="always"
            if op.get_bind().dialect.name == "sqlite"
            else "auto",
        ) as batch_op:
            if "user_id" not in document_columns:
                batch_op.add_column(
                    sa.Column("user_id", sa.Integer(), nullable=True)
                )
            if not document_foreign_key_exists:
                batch_op.create_foreign_key(
                    "fk_documents_user_id_users",
                    "users",
                    ["user_id"],
                    ["id"],
                )
            if not document_index_exists:
                batch_op.create_index("ix_documents_user_id", ["user_id"])

    if not _has_index("chat_history", "ix_chat_history_id"):
        op.create_index("ix_chat_history_id", "chat_history", ["id"])
    if not _has_index("chat_history", "ix_chat_history_document_id"):
        op.create_index(
            "ix_chat_history_document_id",
            "chat_history",
            ["document_id"],
        )


def downgrade() -> None:
    document_columns = {
        column["name"]
        for column in _inspector().get_columns("documents")
    }
    if "user_id" in document_columns:
        for foreign_key in _inspector().get_foreign_keys("documents"):
            if foreign_key["constrained_columns"] == ["user_id"]:
                if foreign_key["name"]:
                    op.drop_constraint(
                        foreign_key["name"],
                        "documents",
                        type_="foreignkey",
                    )
                break
        if _has_index("documents", "ix_documents_user_id"):
            op.drop_index(
                "ix_documents_user_id",
                table_name="documents",
            )
        op.drop_column("documents", "user_id")

    op.drop_index("ix_refresh_sessions_token_hash", table_name="refresh_sessions")
    op.drop_index("ix_refresh_sessions_family_id", table_name="refresh_sessions")
    op.drop_index("ix_refresh_sessions_user_id", table_name="refresh_sessions")
    op.drop_table("refresh_sessions")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
