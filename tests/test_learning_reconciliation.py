import pytest

from backend.memory.learning_service import reconcile_learning


def test_reconciliation_rejects_unknown_external_status():
    with pytest.raises(ValueError):
        reconcile_learning("not-a-real-id", "unknown")
