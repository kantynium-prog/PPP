from task_manager.board import classify_progress


def test_three_states() -> None:
    assert classify_progress(100) == "завершено"
    assert classify_progress(60) == "більшість готова"
    assert classify_progress(10) == "початок роботи"
