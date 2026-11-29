"""presence + version history: documents.updated_by_id, document_presence, document_versions

Revision ID: 0002_presence_versions
Revises: 0001_initial
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_presence_versions"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

presence_state = sa.Enum("viewing", "editing", name="presence_state")


def upgrade() -> None:
    op.add_column("documents", sa.Column("updated_by_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_documents_updated_by_id_users", "documents", "users", ["updated_by_id"], ["id"], ondelete="SET NULL"
    )

    op.create_table(
        "document_presence",
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("state", presence_state, nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "document_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content_html", sa.Text(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_document_versions_document_created", "document_versions", ["document_id", sa.text("created_at DESC")]
    )

    # Give existing documents a baseline snapshot so they can be restored to.
    op.execute(
        "INSERT INTO document_versions (document_id, version, title, content_html, created_by_id, created_at) "
        "SELECT id, version, title, content_html, owner_id, updated_at FROM documents"
    )


def downgrade() -> None:
    op.drop_index("ix_document_versions_document_created", table_name="document_versions")
    op.drop_table("document_versions")
    op.drop_table("document_presence")
    presence_state.drop(op.get_bind(), checkfirst=True)
    op.drop_constraint("fk_documents_updated_by_id_users", "documents", type_="foreignkey")
    op.drop_column("documents", "updated_by_id")
