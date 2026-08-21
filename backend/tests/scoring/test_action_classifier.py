import pytest

from app.services.scoring.action_classifier import (
    ActionClassifier,
)


@pytest.mark.parametrize(
    ("score", "expected_action"),
    [
        (100, "buy"),
        (70, "buy"),
        (69, "hold"),
        (50, "hold"),
        (40, "hold"),
        (39, "sell"),
        (0, "sell"),
    ],
)
def test_action_classifier(
    score: int,
    expected_action: str,
):
    assert ActionClassifier.classify(score) == expected_action