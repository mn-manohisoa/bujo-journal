"""Tests de ``bujo.display`` : rendu texte avec les symboles du rapid log."""

from __future__ import annotations

from datetime import date, time

import pytest

from bujo.display import (
    format_collection,
    format_daily_log,
    format_entry,
    format_legend,
    format_monthly_log,
)
from bujo.journal import Collection, DailyLog, Journal, MonthlyLog
from bujo.models import Entry, Event, Note, Signifier, Task, TaskStatus

TODAY = date(2026, 1, 15)  # un jeudi
OTHER_DAY = date(2026, 1, 20)  # un mardi


@pytest.fixture
def journal() -> Journal:
    """Fournit un journal dont « aujourd'hui » est figé au 15 janvier 2026.

    Returns:
        Un ``Journal`` vide à l'horloge fixe.
    """
    return Journal(clock=lambda: TODAY)


# ---------------------------------------------------------------------------
# format_entry
# ---------------------------------------------------------------------------


class TestFormatEntry:
    """Tests de ``format_entry``."""

    @pytest.mark.parametrize(
        ("status", "expected"),
        [
            (TaskStatus.TODO, "• Lire"),
            (TaskStatus.DONE, "× Lire"),
            (TaskStatus.MIGRATED, "> Lire"),
            (TaskStatus.SCHEDULED, "< Lire"),
            (TaskStatus.ABANDONED, "• ~~Lire~~"),
        ],
    )
    def test_task_by_status(self, status: TaskStatus, expected: str) -> None:
        """Vérifie le symbole d'une tâche selon son statut.

        Args:
            status: Statut de la tâche affichée.
            expected: Ligne attendue.
        """
        task = Task("Lire", log_date=TODAY, status=status)
        assert format_entry(task) == expected

    def test_event_without_time(self) -> None:
        """Vérifie l'affichage d'un événement sans heure."""
        assert format_entry(Event("Soutenance", TODAY)) == "○ Soutenance"

    def test_event_with_time(self) -> None:
        """Vérifie que l'heure d'un événement s'affiche en ``HH:MM``."""
        event = Event("Soutenance", TODAY, event_time=time(9, 30, 45))
        assert format_entry(event) == "○ 09:30 Soutenance"

    def test_note(self) -> None:
        """Vérifie l'affichage d'une note."""
        assert format_entry(Note("Idée de cadeau")) == "– Idée de cadeau"

    @pytest.mark.parametrize(
        ("entry", "expected"),
        [
            (Task("Payer", signifier=Signifier.PRIORITY), "* • Payer"),
            (Note("Appli", signifier=Signifier.IDEA), "! – Appli"),
            (
                Event(
                    "Oral",
                    TODAY,
                    event_time=time(14, 0),
                    signifier=Signifier.PRIORITY,
                ),
                "* ○ 14:00 Oral",
            ),
            (
                Task(
                    "Vieux",
                    status=TaskStatus.ABANDONED,
                    signifier=Signifier.IDEA,
                ),
                "! • ~~Vieux~~",
            ),
        ],
    )
    def test_signifier_prefix(self, entry: Entry, expected: str) -> None:
        """Vérifie que le signifiant précède le symbole.

        Args:
            entry: Entrée portant un signifiant.
            expected: Ligne attendue.
        """
        assert format_entry(entry) == expected

    def test_does_not_modify_entry(self) -> None:
        """Vérifie que l'affichage ne modifie pas l'entrée."""
        task = Task("Lire", status=TaskStatus.ABANDONED)
        before = task.to_dict()
        format_entry(task)
        assert task.to_dict() == before


# ---------------------------------------------------------------------------
# format_daily_log
# ---------------------------------------------------------------------------


class TestFormatDailyLog:
    """Tests de ``format_daily_log``."""

    def test_full_day(self, journal: Journal) -> None:
        """Vérifie le titre, les entrées et le compteur de tâches.

        Args:
            journal: Journal à l'horloge fixe.
        """
        done = journal.add_task("Rendre le projet")
        journal.add_task("Réviser", signifier=Signifier.PRIORITY)
        journal.add_event("Soutenance", TODAY, event_time=time(9, 30))
        journal.add_note("Penser au contrat")
        journal.complete_task(done.entry_id)

        text = format_daily_log(journal.get_daily_log(TODAY))
        lines = text.splitlines()

        assert lines[0] == "Jeudi 15 janvier 2026"
        assert set(lines[1:-1]) == {
            "  × Rendre le projet",
            "  * • Réviser",
            "  ○ 09:30 Soutenance",
            "  – Penser au contrat",
        }
        assert lines[-1] == "Tâches en attente : 1"

    def test_empty_day(self) -> None:
        """Vérifie l'affichage d'un jour sans entrée."""
        text = format_daily_log(DailyLog(TODAY, []))
        assert text == (
            "Jeudi 15 janvier 2026\n"
            "  (aucune entrée)\n"
            "Tâches en attente : 0"
        )

    def test_keeps_entries_order(self) -> None:
        """Vérifie que les entrées gardent l'ordre de la vue."""
        entries: list[Entry] = [
            Note("B", log_date=TODAY),
            Task("A", log_date=TODAY),
        ]
        lines = format_daily_log(DailyLog(TODAY, entries)).splitlines()
        assert lines[1:3] == ["  – B", "  • A"]

    def test_abandoned_task_is_struck(self, journal: Journal) -> None:
        """Vérifie qu'une tâche abandonnée est barrée dans le log du jour.

        Args:
            journal: Journal à l'horloge fixe.
        """
        task = journal.add_task("Inutile")
        journal.abandon_task(task.entry_id)
        text = format_daily_log(journal.get_daily_log(TODAY))
        assert "  • ~~Inutile~~" in text.splitlines()
        assert text.endswith("Tâches en attente : 0")


# ---------------------------------------------------------------------------
# format_monthly_log
# ---------------------------------------------------------------------------


class TestFormatMonthlyLog:
    """Tests de ``format_monthly_log``."""

    def test_days_with_entries(self, journal: Journal) -> None:
        """Vérifie le titre du mois et un bloc par jour avec entrées.

        Args:
            journal: Journal à l'horloge fixe.
        """
        journal.add_task("Lire", log_date=OTHER_DAY)
        journal.add_event("Soutenance", TODAY, event_time=time(9, 30))
        journal.add_task("Autre mois", log_date=date(2026, 2, 1))

        text = format_monthly_log(journal.get_monthly_log(2026, 1))

        assert text == (
            "Janvier 2026\n"
            "\n"
            "Jeudi 15\n"
            "  ○ 09:30 Soutenance\n"
            "\n"
            "Mardi 20\n"
            "  • Lire\n"
            "\n"
            "Tâches en attente : 1"
        )

    def test_empty_month(self) -> None:
        """Vérifie l'affichage d'un mois sans entrée."""
        text = format_monthly_log(MonthlyLog(2026, 12, []))
        assert text == (
            "Décembre 2026\n"
            "  (aucune entrée)\n"
            "\n"
            "Tâches en attente : 0"
        )

    def test_migration_shows_both_tasks(self, journal: Journal) -> None:
        """Vérifie l'affichage d'une tâche migrée et de sa copie.

        Args:
            journal: Journal à l'horloge fixe.
        """
        task = journal.add_task("Lire")
        journal.migrate_task_to_day(task.entry_id, OTHER_DAY)
        lines = format_monthly_log(
            journal.get_monthly_log(2026, 1)
        ).splitlines()
        assert lines[lines.index("Jeudi 15") + 1] == "  > Lire"
        assert lines[lines.index("Mardi 20") + 1] == "  • Lire"
        assert lines[-1] == "Tâches en attente : 1"


# ---------------------------------------------------------------------------
# format_collection
# ---------------------------------------------------------------------------


class TestFormatCollection:
    """Tests de ``format_collection``."""

    def test_with_description(self, journal: Journal) -> None:
        """Vérifie le nom, la description et les entrées.

        Args:
            journal: Journal à l'horloge fixe.
        """
        collection = journal.create_collection("Lectures", "Livres de 2026")
        journal.add_task("Dune", collection="Lectures")
        journal.add_note("Prêté par Manu", collection="Lectures")

        text = format_collection(
            collection, journal.get_collection_entries("Lectures")
        )
        lines = text.splitlines()

        assert lines[:2] == ["Lectures", "Livres de 2026"]
        assert set(lines[2:]) == {"  • Dune", "  – Prêté par Manu"}

    def test_without_description(self) -> None:
        """Vérifie qu'une description vide n'ajoute pas de ligne."""
        text = format_collection(
            Collection("Films"), [Task("Voir Dune", log_date=TODAY)]
        )
        assert text == "Films\n  • Voir Dune"

    def test_empty_collection(self) -> None:
        """Vérifie l'affichage d'une collection sans entrée."""
        text = format_collection(Collection("Vide", "Rien"), [])
        assert text == "Vide\nRien\n  (aucune entrée)"


# ---------------------------------------------------------------------------
# format_legend
# ---------------------------------------------------------------------------


class TestFormatLegend:
    """Tests de ``format_legend``."""

    def test_lists_every_symbol(self) -> None:
        """Vérifie que la légende rappelle tous les symboles du contrat."""
        assert format_legend().splitlines() == [
            "Légende",
            "  •  tâche à faire",
            "  ×  tâche terminée",
            "  >  tâche migrée",
            "  <  tâche planifiée",
            "  •  ~~tâche abandonnée~~",
            "  ○  événement",
            "  –  note",
            "  *  priorité",
            "  !  idée",
        ]
