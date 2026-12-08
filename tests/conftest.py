"""Fixtures partagées par tous les tests.

Les tests utilisent une date « du jour » fixe injectée dans le journal :
ils donnent le même résultat quel que soit le jour où ils sont lancés.
"""

from datetime import date

import pytest

from bujo import Journal

#: Date « aujourd'hui » utilisée par tous les tests (un mardi).
TODAY = date(2026, 12, 1)


@pytest.fixture
def today() -> date:
    """Date du jour fixe."""
    return TODAY


@pytest.fixture
def journal() -> Journal:
    """Journal vide dont l'horloge renvoie toujours TODAY."""
    return Journal(clock=lambda: TODAY)
