"""ORM-моделі: один користувач виконує багато завдань."""

from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from task_manager.database import Base

TRANSITIONS = {
    "todo": {"in_progress"},
    "in_progress": {"todo", "done"},
    "done": {"in_progress"},
}


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("name", name="uq_user_name"),
        CheckConstraint("length(trim(name)) > 0", name="ck_user_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="user", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"User(id={self.id}, name={self.name!r})"


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="ck_task_title"),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')", name="ck_task_priority"
        ),
        CheckConstraint(
            "status IN ('todo', 'in_progress', 'done')", name="ck_task_status"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(500), default="")
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    status: Mapped[str] = mapped_column(String(15), default="todo", index=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    deadline: Mapped[date | None] = mapped_column(index=True)
    user: Mapped[User | None] = relationship(back_populates="tasks", lazy="joined")

    def __repr__(self) -> str:
        return f"Task(id={self.id}, title={self.title!r}, status={self.status!r})"
