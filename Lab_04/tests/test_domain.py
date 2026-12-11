from dataclasses import FrozenInstanceError

import pytest

from task_manager.adapters import JsonExporter, MemoryNotifier, TextExporter
from task_manager.container import Application, build_application
from task_manager.criteria import ByPriority, ByStatus, ByText
from task_manager.design import ComposedProcessor, CsvProcessor, InjectedService
from task_manager.dto import task_from_payload, task_to_payload
from task_manager.exceptions import (
    DuplicateItemError,
    InvalidValueError,
    ItemNotFoundError,
    PolicyViolationError,
)
from task_manager.main import PAYLOADS
from task_manager.models import (
    Assignee,
    BugTask,
    FeatureTask,
    Task,
    TaskBoard,
    WorkItem,
)
from task_manager.policies import WorkflowPolicy
from task_manager.protocols import Exporter, Notifier
from task_manager.repositories import InMemoryRepository
from task_manager.value_objects import Estimate, Priority, Status

PERSON = Assignee(1, "Олена Коваль")


@pytest.fixture
def notifier() -> MemoryNotifier:
    return MemoryNotifier()


@pytest.fixture
def app(notifier: MemoryNotifier) -> Application:
    application = build_application(notifier=notifier)
    for board, payload in PAYLOADS:
        application.service.create(task_from_payload(payload), board)
    return application


def test_estimate_behaves_as_value() -> None:
    assert Estimate(3) + Estimate(2) == Estimate(5)
    assert Estimate(1) < Estimate(2) >= Estimate(2)
    with pytest.raises(FrozenInstanceError):
        Estimate(1).hours = 2  # type: ignore[misc]
    with pytest.raises(InvalidValueError):
        Estimate(-1)


def test_abstract_item_cannot_be_created() -> None:
    with pytest.raises(TypeError):
        WorkItem(1, "Назва")  # type: ignore[abstract]


def test_subclasses_require_their_details() -> None:
    with pytest.raises(InvalidValueError, match="кроки"):
        BugTask(1, "Збій", PERSON, Priority.HIGH, Estimate(1), " ")
    with pytest.raises(InvalidValueError, match="критерій"):
        FeatureTask(1, "Пошук", PERSON, Priority.HIGH, Estimate(1), "")
    with pytest.raises(InvalidValueError, match="виконавця"):
        Assignee(1, " ")


def test_title_property_protects_state(app: Application) -> None:
    task = app.tasks.get(1)
    with pytest.raises(InvalidValueError):
        task.title = "  "
    assert task.title == "Оновити залежності"


def test_board_is_container(app: Application) -> None:
    board = app.project.board("Розробка")
    assert len(board) == 3
    assert app.tasks.get(1) in board and app.tasks.get(4) not in board
    assert board[1].title == "Не працює пошук"
    assert board.total_estimate == Estimate(13)
    assert len(TaskBoard("Порожня")) == 0


def test_status_changes_by_workflow(app: Application, notifier: MemoryNotifier) -> None:
    app.service.change_status(1, Status.IN_PROGRESS)
    assert app.service.change_status(1, Status.DONE).is_done
    assert notifier.messages[-1] == "«Оновити залежності»: in_progress → done"


def test_forbidden_transition_keeps_status(app: Application) -> None:
    with pytest.raises(PolicyViolationError, match="todo → done"):
        app.service.change_status(1, Status.DONE)
    assert app.tasks.get(1).status is Status.TODO


def test_work_limit_is_counted_per_assignee(app: Application) -> None:
    for task_id in (1, 2, 3):  # № 3 належить іншому виконавцю
        app.service.change_status(task_id, Status.IN_PROGRESS)
    with pytest.raises(PolicyViolationError, match="ліміт 2"):
        app.service.change_status(4, Status.IN_PROGRESS)


def test_policy_can_be_replaced(notifier: MemoryNotifier) -> None:
    app = build_application(notifier=notifier, policy=WorkflowPolicy())
    for board, payload in PAYLOADS:
        app.service.create(task_from_payload(payload), board)
    for task_id in (1, 2, 4):
        app.service.change_status(task_id, Status.IN_PROGRESS)
    assert len(app.reporting.search(ByStatus(Status.IN_PROGRESS))) == 3


def test_search_strategies(app: Application) -> None:
    assert len(app.reporting.search(ByPriority(Priority.MEDIUM))) == 3
    assert [t.id for t in app.reporting.search(ByText("ЗАПИТ"))] == [2, 4]
    both = ByPriority(Priority.HIGH) & ByStatus(Status.TODO)
    assert [task.id for task in app.reporting.search(both)] == [2]


def test_count_completed(app: Application) -> None:
    assert app.reporting.count_completed() == (0, 4)
    app.service.change_status(2, Status.IN_PROGRESS)
    app.service.change_status(2, Status.DONE)
    assert app.reporting.count_completed() == (1, 3)
    assert build_application().reporting.count_completed() == (0, 0)


def test_duplicate_is_rejected_without_notification(
    app: Application, notifier: MemoryNotifier
) -> None:
    assert len(notifier.messages) == 4
    with pytest.raises(DuplicateItemError):
        app.service.create(app.tasks.get(1), "Розробка")
    assert len(notifier.messages) == 4


def test_generic_repository_with_another_type() -> None:
    people = InMemoryRepository[Assignee]()
    people.add(PERSON)
    assert people.remove(1).name == "Олена Коваль"
    with pytest.raises(ItemNotFoundError) as info:
        people.get(1)
    assert isinstance(info.value.__cause__, KeyError)


def test_payload_round_trip_and_factory() -> None:
    created = [task_from_payload(payload) for _, payload in PAYLOADS]
    assert [type(task) for task in created] == [Task, BugTask, FeatureTask, Task]
    assert [task_to_payload(task) for task in created] == [p for _, p in PAYLOADS]
    with pytest.raises(InvalidValueError):
        task_from_payload({**PAYLOADS[0][1], "priority": "urgent"})


def test_structural_typing(notifier: MemoryNotifier) -> None:
    assert isinstance(JsonExporter(), Exporter)
    assert isinstance(TextExporter(), Exporter)
    assert isinstance(notifier, Notifier)
    assert not isinstance(notifier, Exporter)


def test_design_variants(notifier: MemoryNotifier) -> None:
    InjectedService(notifier).add("звіт")
    assert notifier.messages == ["Додано звіт"]
    composed = ComposedProcessor(lambda line: line.split(";"), "/".join)
    assert CsvProcessor().process("а,б") == "а | б"
    assert composed.process("а;б") == "а/б"
