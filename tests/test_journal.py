"""Tests de `bujo.journal`.

Aucun test n'utilise la vraie date du jour : chaque journal reçoit une
horloge qui retourne toujours `TODAY`. Les tests donnent donc le même
résultat quel que soit le jour où on les lance.

Organisation : un bloc par sujet (ajout, lecture, migration, etc.).
Chaque test vérifie une seule idée, et son nom la décrit.
"""

from datetime import date

import pytest

from bujo.exceptions import (
    EmptyNameError,
)
from bujo.journal import (
    Collection,
    DailyLog,
    FutureLog,
    Index,
    MonthlyLog,
)
from bujo.models import (
    EntryType,
    Note,
    Task,
)


TODAY = date(2026, 12, 1)


# ======================================================================
# Collection et Index
# ======================================================================


def test_collection_name_is_stripped():
    """Les espaces autour du nom sont retirés."""
    assert Collection("  Lectures ").name == "Lectures"


def test_collection_empty_name():
    """Un nom vide ou fait d'espaces est refusé."""
    with pytest.raises(EmptyNameError):
        Collection("")
    with pytest.raises(EmptyNameError):
        Collection("   ")


def test_index_register_and_list_all_sorted():
    """list_all retourne les références triées par libellé."""
    index = Index()
    index.register("Voyages", "collection")
    index.register("Courses", "collection")
    assert index.list_all() == [("Courses", "collection"), ("Voyages", "collection")]


def test_index_unregister():
    """Retirer une référence marche, et ne plante pas si elle est absente."""
    index = Index()
    index.register("Courses", "collection")
    index.unregister("Courses")
    index.unregister("Courses")
    assert index.list_all() == []


def test_index_empty_label():
    """Un libellé vide est refusé."""
    with pytest.raises(EmptyNameError):
        Index().register(" ", "collection")


# ======================================================================
# Vues construites à la main
# ======================================================================


def test_daily_log_pending_tasks_and_types():
    """Le log d'un jour sait filtrer les tâches à faire et les types."""
    todo = Task("a", log_date=TODAY)
    done = Task("b", log_date=TODAY)
    done.complete()
    note = Note("n", log_date=TODAY)
    log = DailyLog(TODAY, [todo, done, note])
    assert log.get_pending_tasks() == [todo]
    assert log.get_entries_by_type(EntryType.NOTE) == [note]


def test_monthly_log_groups_entries_by_day():
    """Le log d'un mois regroupe les entrées jour par jour, dans l'ordre."""
    late = Note("tard", log_date=date(2026, 12, 20))
    early_task = Task("tôt", log_date=date(2026, 12, 2))
    early_note = Note("tôt bis", log_date=date(2026, 12, 2))
    log = MonthlyLog(2026, 12, [late, early_task, early_note])

    days = log.get_daily_logs()
    assert list(days) == [date(2026, 12, 2), date(2026, 12, 20)]
    assert days[date(2026, 12, 2)].entries == [early_task, early_note]
    assert log.get_all_entries() == [late, early_task, early_note]
    assert log.get_pending_tasks() == [early_task]


def test_future_log_months_are_sorted():
    """Le Future Log expose ses mois du plus proche au plus lointain."""
    jan = Note("jan", log_date=date(2027, 1, 5))
    feb = Note("fév", log_date=date(2027, 2, 5))
    log = FutureLog({(2027, 2): [feb], (2027, 1): [jan]})
    assert log.get_months() == [(2027, 1), (2027, 2)]
    assert log.get_entries_for_month(2027, 1) == [jan]
    assert log.get_entries_for_month(2030, 1) == []
