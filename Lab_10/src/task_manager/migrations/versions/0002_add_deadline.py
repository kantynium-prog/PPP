"""Додає deadline до таблиці tasks."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # nullable: завдання, створені до міграції, терміну не мають
    op.add_column("tasks", sa.Column("deadline", sa.Date(), nullable=True))
    op.create_index("ix_tasks_deadline", "tasks", ["deadline"])


def downgrade() -> None:
    op.drop_index("ix_tasks_deadline", table_name="tasks")
    op.drop_column("tasks", "deadline")
