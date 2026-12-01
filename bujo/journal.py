"""Logs, collections, index et classe `Journal` du Bullet Journal.

Idée principale : le `Journal` est le seul à posséder les entrées
(dictionnaire `entries`). Les classes `DailyLog`, `MonthlyLog` et
`FutureLog` sont de simples « vues » : le `Journal` les construit à la
demande, et on ne les modifie jamais directement.

Ce module ne configure pas le logging, il écrit seulement dans
`logging.getLogger(__name__)`. La configuration est dans `bujo.logger`.
"""

from __future__ import annotations

from datetime import date

from bujo.models import (
    Entry,
    EntryType,
    Task,
    TaskStatus,
    validate_name,
)

# ----------------------------------------------------------------------
# Fonctions utilitaires
# ----------------------------------------------------------------------


def _is_pending(entry: Entry) -> bool:
    """Indique si l'entrée est une tâche encore à faire (`TODO`)."""
    return isinstance(entry, Task) and entry.status == TaskStatus.TODO


# ----------------------------------------------------------------------
# Les vues (lecture seule)
# ----------------------------------------------------------------------


class DailyLog:
    """Vue des entrées d'un jour."""

    def __init__(self, log_date: date, entries: list[Entry]) -> None:
        """Construit la vue d'un jour.

        Args:
            log_date: Jour concerné.
            entries: Entrées de ce jour.
        """
        self.log_date: date = log_date
        self.entries: list[Entry] = list(entries)  # copie de la liste

    def get_pending_tasks(self) -> list[Task]:
        """Retourne les tâches encore à faire ce jour-là."""
        return [e for e in self.entries if isinstance(e, Task) and _is_pending(e)]

    def get_entries_by_type(self, entry_type: EntryType) -> list[Entry]:
        """Retourne les entrées d'un type donné.

        Args:
            entry_type: Type recherché (tâche, événement ou note).

        Returns:
            Les entrées de ce type.
        """
        return [e for e in self.entries if e.entry_type == entry_type]


class MonthlyLog:
    """Vue des entrées d'un mois."""

    def __init__(self, year: int, month: int, entries: list[Entry]) -> None:
        """Construit la vue d'un mois.

        Args:
            year: Année.
            month: Mois, de 1 à 12.
            entries: Entrées de ce mois.
        """
        self.year: int = year
        self.month: int = month
        self.entries: list[Entry] = list(entries)

    def get_all_entries(self) -> list[Entry]:
        """Retourne toutes les entrées du mois."""
        return list(self.entries)

    def get_pending_tasks(self) -> list[Task]:
        """Retourne les tâches encore à faire dans le mois."""
        return [e for e in self.entries if isinstance(e, Task) and _is_pending(e)]

    def get_daily_logs(self) -> dict[date, DailyLog]:
        """Regroupe les entrées du mois jour par jour.

        Returns:
            Un dictionnaire `date -> DailyLog`, trié par date. Seuls les
            jours qui ont des entrées apparaissent.
        """
        entries_by_day: dict[date, list[Entry]] = {}
        for entry in self.entries:
            if entry.log_date not in entries_by_day:
                entries_by_day[entry.log_date] = []
            entries_by_day[entry.log_date].append(entry)

        daily_logs: dict[date, DailyLog] = {}
        for day in sorted(entries_by_day):
            daily_logs[day] = DailyLog(day, entries_by_day[day])
        return daily_logs


class FutureLog:
    """Vue des entrées des mois à venir."""

    def __init__(self, months: dict[tuple[int, int], list[Entry]]) -> None:
        """Construit le Future Log.

        Args:
            months: Dictionnaire `(année, mois) -> liste d'entrées`.
        """
        self.months: dict[tuple[int, int], list[Entry]] = {}
        for key, entries in months.items():
            self.months[key] = list(entries)

    def get_entries_for_month(self, year: int, month: int) -> list[Entry]:
        """Retourne les entrées d'un mois (liste vide s'il n'y en a pas)."""
        return list(self.months.get((year, month), []))

    def get_months(self) -> list[tuple[int, int]]:
        """Retourne les mois présents, du plus proche au plus lointain."""
        return sorted(self.months)


# ----------------------------------------------------------------------
# Collection et Index
# ----------------------------------------------------------------------


class Collection:
    """Page thématique libre (courses, lectures, etc.)."""

    def __init__(self, name: str, description: str = "") -> None:
        """Crée une collection.

        Args:
            name: Nom de la collection (les espaces autour sont retirés).
            description: Description facultative.

        Raises:
            EmptyNameError: Si le nom est vide.
        """
        self.name: str = validate_name(name)
        self.description: str = description


class Index:
    """Table des matières du journal."""

    def __init__(self) -> None:
        """Crée un index vide."""
        self.references: dict[str, str] = {}

    def register(self, label: str, location: str) -> None:
        """Ajoute (ou remplace) une référence.

        Args:
            label: Libellé affiché dans l'index.
            location: Ce que désigne le libellé.

        Raises:
            EmptyNameError: Si le libellé ou l'emplacement est vide.
        """
        self.references[validate_name(label)] = validate_name(location)

    def unregister(self, label: str) -> None:
        """Retire une référence. Ne fait rien si elle n'existe pas."""
        self.references.pop(label, None)

    def list_all(self) -> list[tuple[str, str]]:
        """Retourne les références `(libellé, emplacement)`, triées."""
        return sorted(self.references.items())
