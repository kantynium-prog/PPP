from task_manager.board import classify_progress


def test_two_states() -> None:
    assert classify_progress(100) == "завершено"
    assert classify_progress(60) == "більшість готова"
