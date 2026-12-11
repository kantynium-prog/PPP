"""Початкова схема: users і tasks."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.UniqueConstraint("name", name="uq_user_name"),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_user_name"),
    )
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("priority", sa.String(10), nullable=False),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.CheckConstraint("length(trim(title)) > 0", name="ck_task_title"),
        sa.CheckConstraint(
            "priority IN ('low', 'medium', 'high')", name="ck_task_priority"
        ),
        sa.CheckConstraint(
            "status IN ('todo', 'in_progress', 'done')", name="ck_task_status"
        ),
    )


def downgrade() -> None:
    op.drop_table("tasks")
    op.drop_table("users")
