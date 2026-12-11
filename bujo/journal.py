"""Logs, collections, index et classe `Journal` du Bullet Journal.

Idée principale : le `Journal` est le seul à posséder les entrées
(dictionnaire `entries`). Les classes `DailyLog`, `MonthlyLog` et
`FutureLog` sont de simples « vues » : le `Journal` les construit à la
demande, et on ne les modifie jamais directement.

Ce module ne configure pas le logging, il écrit seulement dans
`logging.getLogger(__name__)`. La configuration est dans `bujo.logger`.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from datetime import date, time, timedelta
from typing import Any

from bujo.exceptions import (
    BujoError,
    CollectionError,
    EmptyNameError,
    EntryNotFoundError,
    InvalidDateError,
    InvalidStateTransitionError,
    PersistenceError,
)
from bujo.models import (
    Entry,
    EntryType,
    Event,
    Note,
    Signifier,
    Task,
    TaskStatus,
    validate_date,
    validate_name,
    validate_time,
)

logger = logging.getLogger(__name__)

# Version du format JSON. Si le format change un jour, on augmente ce nombre.
SCHEMA_VERSION = 1

# Texte enregistré dans l'index pour chaque collection.
COLLECTION_LOCATION = "collection"


# ----------------------------------------------------------------------
# Fonctions utilitaires
# ----------------------------------------------------------------------


def _log_errors(function: Callable[..., Any]) -> Callable[..., Any]:
    """Décorateur : écrit l'erreur dans le log (ERROR) puis la relance.

    On l'applique aux méthodes du `Journal` pour que chaque échec soit
    tracé, sans répéter un `try/except` dans chaque méthode.

    Args:
        function: Méthode à surveiller.

    Returns:
        La méthode, qui se comporte comme avant mais trace ses erreurs.
    """

    @functools.wraps(function)  # garde le nom et la docstring d'origine
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return function(*args, **kwargs)
        except BujoError as error:
            logger.error("Échec de %s : %s", function.__name__, error)
            raise

    return wrapper


def _sort_key(entry: Entry) -> tuple:
    """Clé de tri : d'abord la date du log, puis la date de création."""
    return (entry.log_date, entry.created_at)


def _is_pending(entry: Entry) -> bool:
    """Indique si l'entrée est une tâche encore à faire (`TODO`)."""
    return isinstance(entry, Task) and entry.status == TaskStatus.TODO


def _year_month(day: date) -> tuple[int, int]:
    """Retourne `(année, mois)` d'une date, pratique pour comparer."""
    return (day.year, day.month)


def _first_of_month(year: int, month: int) -> date:
    """Retourne le 1er jour d'un mois.

    Args:
        year: Année.
        month: Mois, de 1 à 12.

    Returns:
        La date du 1er du mois.

    Raises:
        InvalidDateError: Si l'année ou le mois est invalide.
    """
    try:
        return date(year, month, 1)
    except (TypeError, ValueError, OverflowError) as error:
        raise InvalidDateError(f"Mois invalide : {year!r}-{month!r}.") from error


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


# ----------------------------------------------------------------------
# Le Journal
# ----------------------------------------------------------------------


class Journal:
    """Bullet Journal : possède les entrées et les collections."""

    def __init__(
        self,
        title: str = "Mon Bullet Journal",
        clock: Callable[[], date] = date.today,
    ) -> None:
        """Crée un journal vide.

        Args:
            title: Titre du journal.
            clock: Fonction qui donne la date du jour. Dans les tests, on
                lui passe une fonction qui retourne toujours la même date.
        """
        self.title: str = title
        self._clock: Callable[[], date] = clock
        self.entries: dict[str, Entry] = {}  # entry_id -> entrée
        self.collections: dict[str, Collection] = {}  # nom -> collection
        self.index: Index = Index()

    @property
    def today(self) -> date:
        """Date du jour selon l'horloge du journal."""
        return self._clock()

    # --- Méthodes internes (préfixe « _ » : réservées à la classe) -----

    def _lookup(self, entry_id: str) -> Entry:
        """Retourne l'entrée, ou lève `EntryNotFoundError`."""
        if entry_id not in self.entries:
            raise EntryNotFoundError(f"Aucune entrée d'identifiant {entry_id!r}.")
        return self.entries[entry_id]

    def _lookup_task(self, entry_id: str) -> Task:
        """Retourne la tâche, ou lève une erreur si ce n'est pas une tâche."""
        entry = self._lookup(entry_id)
        if not isinstance(entry, Task):
            raise InvalidStateTransitionError(
                f"« {entry.name} » est de type {entry.entry_type.value} : "
                "seule une tâche peut changer d'état."
            )
        return entry

    def _check_collection(self, collection: str | None) -> None:
        """Vérifie qu'une collection existe (`None` est toujours accepté)."""
        if collection is not None and collection not in self.collections:
            raise CollectionError(f"Collection inconnue : {collection!r}.")

    def _register(self, entry: Entry) -> None:
        """Range une nouvelle entrée dans le journal et la trace en INFO."""
        self.entries[entry.entry_id] = entry
        logger.info(
            "Ajout %s « %s » (%s) le %s.",
            entry.entry_type.value, entry.name, entry.entry_id, entry.log_date,
        )

    def _migrate(self, task: Task, target: date, scheduled: bool) -> Task:
        """Migre (ou planifie) une tâche vers une date cible.

        L'ancienne tâche change d'état et une nouvelle tâche `TODO` est
        créée à la date cible. Les deux tâches sont liées.

        Les dates sont vérifiées avant d'appeler cette méthode : ainsi,
        en cas d'erreur de date, la tâche d'origine n'a pas été modifiée.

        Args:
            task: Tâche à migrer.
            target: Date de la nouvelle tâche.
            scheduled: `True` pour planifier (Future Log), `False` pour
                migrer.

        Returns:
            La nouvelle tâche.
        """
        if scheduled:
            task.mark_scheduled()
        else:
            task.mark_migrated()

        new_task = Task(
            name=task.name,
            description=task.description,
            log_date=target,
            signifier=task.signifier,
            collection=task.collection,
        )
        task.migrated_to = new_task.entry_id
        new_task.migrated_from = task.entry_id
        self.entries[new_task.entry_id] = new_task

        logger.info(
            "Tâche %s %s : copie %s créée le %s.",
            task.entry_id,
            "planifiée" if scheduled else "migrée",
            new_task.entry_id,
            target,
        )
        return new_task

    # --- Ajout ---------------------------------------------------------

    @_log_errors
    def add_task(
        self,
        name: str,
        description: str = "",
        log_date: date | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
    ) -> Task:
        """Ajoute une tâche.

        Args:
            name: Nom de la tâche.
            description: Détails facultatifs.
            log_date: Jour du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom d'une collection qui existe déjà.

        Returns:
            La tâche créée, à l'état `TODO`.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si la date est invalide.
            CollectionError: Si la collection n'existe pas.
        """
        self._check_collection(collection)
        if log_date is None:
            log_date = self.today
        task = Task(
            name=name,
            description=description,
            log_date=log_date,
            signifier=signifier,
            collection=collection,
        )
        self._register(task)
        return task

    @_log_errors
    def add_event(
        self,
        name: str,
        event_date: date,
        description: str = "",
        event_time: time | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
    ) -> Event:
        """Ajoute un événement, rangé dans le log de sa date.

        Args:
            name: Nom de l'événement.
            event_date: Date de l'événement.
            description: Détails facultatifs.
            event_time: Heure facultative.
            signifier: Signifiant éventuel.
            collection: Nom d'une collection qui existe déjà.

        Returns:
            L'événement créé.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si la date ou l'heure est invalide.
            CollectionError: Si la collection n'existe pas.
        """
        self._check_collection(collection)
        event = Event(
            name=name,
            event_date=event_date,
            description=description,
            event_time=event_time,
            signifier=signifier,
            collection=collection,
        )
        self._register(event)
        return event

    @_log_errors
    def add_note(
        self,
        name: str,
        description: str = "",
        log_date: date | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
    ) -> Note:
        """Ajoute une note.

        Args:
            name: Nom de la note.
            description: Détails facultatifs.
            log_date: Jour du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom d'une collection qui existe déjà.

        Returns:
            La note créée.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si la date est invalide.
            CollectionError: Si la collection n'existe pas.
        """
        self._check_collection(collection)
        if log_date is None:
            log_date = self.today
        note = Note(
            name=name,
            description=description,
            log_date=log_date,
            signifier=signifier,
            collection=collection,
        )
        self._register(note)
        return note

    # --- Lecture -------------------------------------------------------

    @_log_errors
    def get_entry(self, entry_id: str) -> Entry:
        """Retourne une entrée à partir de son identifiant.

        Args:
            entry_id: Identifiant unique de l'entrée.

        Returns:
            L'entrée correspondante.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
        """
        return self._lookup(entry_id)

    @_log_errors
    def get_pending_tasks(self, log_date: date | None = None) -> list[Task]:
        """Retourne les tâches encore à faire.

        Args:
            log_date: Si elle est donnée, ne garde que les tâches de ce jour.

        Returns:
            Les tâches `TODO`, triées par date puis par création.

        Raises:
            InvalidDateError: Si `log_date` n'est pas une date.
        """
        if log_date is not None:
            log_date = validate_date(log_date)

        tasks: list[Task] = []
        for entry in self.entries.values():
            if not isinstance(entry, Task) or entry.status != TaskStatus.TODO:
                continue
            if log_date is not None and entry.log_date != log_date:
                continue
            tasks.append(entry)
        return sorted(tasks, key=_sort_key)

    def find_by_name(self, name: str) -> list[Entry]:
        """Retourne les entrées portant ce nom (majuscules ignorées).

        C'est seulement une facilité : la référence reste l'identifiant.

        Args:
            name: Nom recherché.

        Returns:
            Les entrées qui portent exactement ce nom.
        """
        wanted = name.strip().casefold()  # casefold = minuscules « renforcées »
        found = [e for e in self.entries.values() if e.name.casefold() == wanted]
        return sorted(found, key=_sort_key)

    # --- Cycle de vie et suppression -----------------------------------

    @_log_errors
    def complete_task(self, entry_id: str) -> Task:
        """Termine une tâche.

        Args:
            entry_id: Identifiant de la tâche.

        Returns:
            La tâche terminée.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            InvalidStateTransitionError: Si l'entrée n'est pas une tâche
                à faire.
        """
        task = self._lookup_task(entry_id)
        task.complete()
        logger.info("Tâche %s terminée.", entry_id)
        return task

    @_log_errors
    def abandon_task(self, entry_id: str) -> Task:
        """Abandonne une tâche.

        Args:
            entry_id: Identifiant de la tâche.

        Returns:
            La tâche abandonnée.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            InvalidStateTransitionError: Si l'entrée n'est pas une tâche
                à faire.
        """
        task = self._lookup_task(entry_id)
        task.abandon()
        logger.info("Tâche %s abandonnée.", entry_id)
        return task

    @_log_errors
    def delete_entry(self, entry_id: str) -> None:
        """Supprime une entrée.

        Si l'entrée était liée à une autre tâche par une migration, le
        lien de cette autre tâche est remis à `None`, pour qu'il ne
        pointe pas vers un identifiant qui n'existe plus.

        Args:
            entry_id: Identifiant de l'entrée.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
        """
        entry = self._lookup(entry_id)
        for other in self.entries.values():
            if isinstance(other, Task):
                if other.migrated_to == entry_id:
                    other.migrated_to = None
                if other.migrated_from == entry_id:
                    other.migrated_from = None
        del self.entries[entry_id]
        logger.info("Suppression de « %s » (%s).", entry.name, entry_id)

    @_log_errors
    def update_entry(
        self,
        entry_id: str,
        name: str,
        description: str = "",
        signifier: Signifier = Signifier.NONE,
        event_time: time | None = None,
    ) -> Entry:
        """Modifie le nom, la description et le signifiant d'une entrée.

        Les paramètres décrivent le **nouvel état complet** de ces champs.
        L'identifiant, la date du log, la collection et l'état d'une
        tâche ne changent pas (pour changer de jour, on migre la tâche).

        Tout est vérifié avant la première modification : en cas d'erreur,
        l'entrée reste exactement comme avant.

        Args:
            entry_id: Identifiant de l'entrée.
            name: Nouveau nom (les espaces autour sont retirés).
            description: Nouvelle description (vide pour l'effacer).
            signifier: Nouveau signifiant.
            event_time: Nouvelle heure, pour un événement seulement
                (`None` retire l'heure).

        Returns:
            L'entrée modifiée.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            EmptyNameError: Si le nouveau nom est vide.
            InvalidDateError: Si l'heure est invalide, ou si une heure est
                donnée pour une entrée qui n'est pas un événement.
            ValueError: Si `signifier` n'est pas un `Signifier`.
        """
        entry = self._lookup(entry_id)

        # Étape 1 : tout vérifier, sans rien modifier.
        new_name = validate_name(name)
        if not isinstance(signifier, Signifier):
            raise ValueError(f"Signifiant invalide : {signifier!r}.")
        new_time = None
        if isinstance(entry, Event):
            if event_time is not None:
                new_time = validate_time(event_time)
        elif event_time is not None:
            raise InvalidDateError("Seul un événement peut avoir une heure.")

        # Étape 2 : appliquer les changements.
        entry.name = new_name
        entry.description = description
        entry.signifier = signifier
        if isinstance(entry, Event):
            entry.event_time = new_time
        logger.info("Entrée %s modifiée : « %s ».", entry_id, new_name)
        return entry

    # --- Migration -----------------------------------------------------

    @_log_errors
    def migrate_task_to_day(self, entry_id: str, target_date: date) -> Task:
        """Migre une tâche vers un jour postérieur.

        Args:
            entry_id: Identifiant de la tâche.
            target_date: Jour cible, strictement après le jour de la tâche.

        Returns:
            La nouvelle tâche `TODO`, créée à la date cible.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            InvalidDateError: Si la date cible n'est pas postérieure.
            InvalidStateTransitionError: Si l'entrée n'est pas une tâche
                à faire.
        """
        task = self._lookup_task(entry_id)
        target = validate_date(target_date)
        if target <= task.log_date:
            raise InvalidDateError(
                f"La date cible {target} doit être après le {task.log_date}."
            )
        return self._migrate(task, target, scheduled=False)

    @_log_errors
    def migrate_task_to_month(
        self, entry_id: str, target_year: int, target_month: int
    ) -> Task:
        """Migre une tâche vers un mois postérieur.

        Args:
            entry_id: Identifiant de la tâche.
            target_year: Année cible.
            target_month: Mois cible, de 1 à 12.

        Returns:
            La nouvelle tâche `TODO`, datée du 1er du mois cible.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            InvalidDateError: Si le mois est invalide ou n'est pas
                postérieur au mois de la tâche.
            InvalidStateTransitionError: Si l'entrée n'est pas une tâche
                à faire.
        """
        task = self._lookup_task(entry_id)
        target = _first_of_month(target_year, target_month)
        if _year_month(target) <= _year_month(task.log_date):
            raise InvalidDateError(
                f"Le mois cible {target_year}-{target_month:02d} doit être "
                "après le mois de la tâche."
            )
        return self._migrate(task, target, scheduled=False)

    @_log_errors
    def schedule_task_to_future(
        self, entry_id: str, target_year: int, target_month: int
    ) -> Task:
        """Planifie une tâche dans le Future Log.

        Args:
            entry_id: Identifiant de la tâche.
            target_year: Année cible.
            target_month: Mois cible, de 1 à 12.

        Returns:
            La nouvelle tâche `TODO`, datée du 1er du mois cible.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            InvalidDateError: Si le mois est invalide ou n'est pas
                postérieur au mois courant.
            InvalidStateTransitionError: Si l'entrée n'est pas une tâche
                à faire.
        """
        task = self._lookup_task(entry_id)
        target = _first_of_month(target_year, target_month)
        if _year_month(target) <= _year_month(self.today):
            raise InvalidDateError(
                f"Le mois cible {target_year}-{target_month:02d} doit être "
                "après le mois courant."
            )
        return self._migrate(task, target, scheduled=True)

    @_log_errors
    def migrate_day(self, source: date, target: date | None = None) -> list[Task]:
        """Migre toutes les tâches `TODO` d'un jour.

        Args:
            source: Jour à vider.
            target: Jour cible (le lendemain par défaut).

        Returns:
            Les nouvelles tâches créées (liste vide s'il n'y en a pas).

        Raises:
            InvalidDateError: Si une date est invalide ou si la cible
                n'est pas postérieure à la source.
        """
        source_day = validate_date(source)
        if target is None:
            target_day = source_day + timedelta(days=1)
        else:
            target_day = validate_date(target)
        if target_day <= source_day:
            raise InvalidDateError(
                f"La date cible {target_day} doit être après le {source_day}."
            )

        new_tasks = []
        for task in self.get_pending_tasks(source_day):
            new_tasks.append(self._migrate(task, target_day, scheduled=False))
        return new_tasks

    @_log_errors
    def migrate_month(self, year: int, month: int) -> list[Task]:
        """Migre toutes les tâches `TODO` d'un mois vers le mois suivant.

        Args:
            year: Année du mois à vider.
            month: Mois à vider, de 1 à 12.

        Returns:
            Les nouvelles tâches, datées du 1er du mois suivant.

        Raises:
            InvalidDateError: Si l'année ou le mois est invalide.
        """
        _first_of_month(year, month)  # sert seulement à vérifier les valeurs
        if month == 12:
            target = date(year + 1, 1, 1)
        else:
            target = date(year, month + 1, 1)

        new_tasks = []
        for task in self.get_pending_tasks():
            if _year_month(task.log_date) == (year, month):
                new_tasks.append(self._migrate(task, target, scheduled=False))
        return new_tasks

    # --- Vues ----------------------------------------------------------

    @_log_errors
    def get_daily_log(self, log_date: date) -> DailyLog:
        """Construit le log d'un jour.

        Args:
            log_date: Jour demandé.

        Returns:
            La vue du jour (elle peut être vide).

        Raises:
            InvalidDateError: Si `log_date` n'est pas une date.
        """
        day = validate_date(log_date)
        entries = [e for e in self.entries.values() if e.log_date == day]
        return DailyLog(day, sorted(entries, key=_sort_key))

    @_log_errors
    def get_monthly_log(self, year: int, month: int) -> MonthlyLog:
        """Construit le log d'un mois.

        Args:
            year: Année.
            month: Mois, de 1 à 12.

        Returns:
            La vue du mois (elle peut être vide).

        Raises:
            InvalidDateError: Si l'année ou le mois est invalide.
        """
        _first_of_month(year, month)  # sert seulement à vérifier les valeurs
        entries = [
            e for e in self.entries.values()
            if _year_month(e.log_date) == (year, month)
        ]
        return MonthlyLog(year, month, sorted(entries, key=_sort_key))

    def get_future_log(self) -> FutureLog:
        """Construit le Future Log.

        Returns:
            Les entrées des mois situés après le mois courant, regroupées
            par mois.
        """
        current_month = _year_month(self.today)
        months: dict[tuple[int, int], list[Entry]] = {}
        for entry in sorted(self.entries.values(), key=_sort_key):
            month = _year_month(entry.log_date)
            if month > current_month:
                if month not in months:
                    months[month] = []
                months[month].append(entry)
        return FutureLog(months)

    # --- Collections ---------------------------------------------------

    @_log_errors
    def create_collection(self, name: str, description: str = "") -> Collection:
        """Crée une collection et l'inscrit dans l'index.

        Args:
            name: Nom de la collection.
            description: Description facultative.

        Returns:
            La collection créée.

        Raises:
            EmptyNameError: Si le nom est vide.
            CollectionError: Si le nom est déjà pris.
        """
        collection = Collection(name, description)
        if collection.name in self.collections:
            raise CollectionError(f"La collection {collection.name!r} existe déjà.")
        self.collections[collection.name] = collection
        self.index.register(collection.name, COLLECTION_LOCATION)
        logger.info("Collection « %s » créée.", collection.name)
        return collection

    @_log_errors
    def add_to_collection(self, entry_id: str, name: str) -> None:
        """Range une entrée dans une collection.

        Une entrée appartient à une seule collection au maximum : si elle
        en avait déjà une, elle est déplacée.

        Args:
            entry_id: Identifiant de l'entrée.
            name: Nom de la collection.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
            CollectionError: Si la collection n'existe pas.
        """
        entry = self._lookup(entry_id)
        self._check_collection(name)
        entry.collection = name
        logger.info("Entrée %s ajoutée à « %s ».", entry_id, name)

    @_log_errors
    def remove_from_collection(self, entry_id: str) -> None:
        """Sort une entrée de sa collection (rien ne se passe si elle n'en a pas).

        Args:
            entry_id: Identifiant de l'entrée.

        Raises:
            EntryNotFoundError: Si l'identifiant est inconnu.
        """
        entry = self._lookup(entry_id)
        entry.collection = None
        logger.info("Entrée %s retirée de sa collection.", entry_id)

    @_log_errors
    def get_collection_entries(self, name: str) -> list[Entry]:
        """Retourne les entrées d'une collection.

        Args:
            name: Nom de la collection.

        Returns:
            Les entrées, triées par date puis par création.

        Raises:
            CollectionError: Si la collection n'existe pas.
        """
        self._check_collection(name)
        entries = [e for e in self.entries.values() if e.collection == name]
        return sorted(entries, key=_sort_key)

    @_log_errors
    def delete_collection(self, name: str) -> None:
        """Supprime une collection. Ses entrées sont conservées.

        Args:
            name: Nom de la collection.

        Raises:
            CollectionError: Si la collection n'existe pas.
        """
        self._check_collection(name)
        for entry in self.entries.values():
            if entry.collection == name:
                entry.collection = None
        del self.collections[name]
        self.index.unregister(name)
        logger.info("Collection « %s » supprimée.", name)

    # --- Recherche -----------------------------------------------------

    @_log_errors
    def search(
        self,
        query: str | None = None,
        entry_type: EntryType | None = None,
        status: TaskStatus | None = None,
        signifier: Signifier | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[Entry]:
        """Recherche des entrées. Les filtres se combinent (ET logique).

        Args:
            query: Texte cherché dans le nom et la description, sans tenir
                compte de la casse.
            entry_type: Type d'entrée voulu.
            status: État de tâche voulu. Ce filtre ne concerne que les
                tâches : quand il est donné, les événements et les notes
                n'apparaissent pas dans les résultats.
            signifier: Signifiant voulu.
            start_date: Premier jour inclus.
            end_date: Dernier jour inclus.

        Returns:
            Les entrées trouvées, triées par `log_date` puis `created_at`.

        Raises:
            InvalidDateError: Si une date est invalide ou si `start_date`
                est après `end_date`.
        """
        if start_date is not None:
            start_date = validate_date(start_date)
        if end_date is not None:
            end_date = validate_date(end_date)
        if start_date is not None and end_date is not None:
            if start_date > end_date:
                raise InvalidDateError(
                    f"Le début {start_date} est après la fin {end_date}."
                )

        results = []
        for entry in self.entries.values():
            # Pour chaque filtre donné, on écarte l'entrée qui ne convient pas.
            if query is not None and query.strip():
                text = f"{entry.name} {entry.description}".casefold()
                if query.strip().casefold() not in text:
                    continue
            if entry_type is not None and entry.entry_type != entry_type:
                continue
            if status is not None:
                if not isinstance(entry, Task) or entry.status != status:
                    continue
            if signifier is not None and entry.signifier != signifier:
                continue
            if start_date is not None and entry.log_date < start_date:
                continue
            if end_date is not None and entry.log_date > end_date:
                continue
            results.append(entry)
        return sorted(results, key=_sort_key)

    # --- Sérialisation -------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Transforme le journal en dictionnaire compatible JSON.

        Returns:
            Un dictionnaire au format décrit dans `CONTRAT.md`.
        """
        entries = sorted(self.entries.values(), key=_sort_key)
        collections = []
        for collection in self.collections.values():
            collections.append(
                {"name": collection.name, "description": collection.description}
            )
        return {
            "version": SCHEMA_VERSION,
            "title": self.title,
            "entries": [entry.to_dict() for entry in entries],
            "collections": collections,
            "index": dict(self.index.references),
        }

    @classmethod
    def from_dict(
        cls, data: dict[str, Any], clock: Callable[[], date] = date.today
    ) -> Journal:
        """Reconstruit un journal à partir d'un dictionnaire.

        Args:
            data: Dictionnaire produit par `to_dict` (ou lu dans un JSON).
            clock: Horloge du nouveau journal.

        Returns:
            Le journal reconstruit.

        Raises:
            PersistenceError: Si les données sont invalides : mauvais
                type, clé manquante, version inconnue, entrée corrompue,
                identifiant en double ou collection inconnue.
        """
        try:
            return cls._load(data, clock)
        except (EmptyNameError, InvalidDateError) as error:
            # Un nom vide ou une date fausse dans le fichier = fichier invalide.
            logger.error("Journal illisible : %s", error)
            raise PersistenceError(f"Données invalides : {error}") from error
        except PersistenceError as error:
            logger.error("Journal illisible : %s", error)
            raise

    @classmethod
    def _load(cls, data: Any, clock: Callable[[], date]) -> Journal:
        """Vérifie les données puis construit le journal."""
        if not isinstance(data, dict):
            raise PersistenceError("Les données du journal doivent être un objet.")
        for key in ("version", "title", "entries", "collections", "index"):
            if key not in data:
                raise PersistenceError(f"Clé manquante : {key!r}.")
        if data["version"] != SCHEMA_VERSION:
            raise PersistenceError(f"Version inconnue : {data['version']!r}.")
        if not isinstance(data["title"], str):
            raise PersistenceError("Le titre doit être une chaîne de caractères.")
        if not isinstance(data["entries"], list):
            raise PersistenceError("« entries » doit être une liste.")
        if not isinstance(data["collections"], list):
            raise PersistenceError("« collections » doit être une liste.")
        if not isinstance(data["index"], dict):
            raise PersistenceError("« index » doit être un objet.")

        journal = cls(title=data["title"], clock=clock)

        # On charge les collections avant les entrées, pour pouvoir vérifier
        # que chaque entrée référence une collection qui existe.
        for raw in data["collections"]:
            if not isinstance(raw, dict) or "name" not in raw:
                raise PersistenceError("Collection invalide.")
            collection = Collection(raw["name"], raw.get("description", ""))
            if collection.name in journal.collections:
                raise PersistenceError(f"Collection en double : {collection.name!r}.")
            journal.collections[collection.name] = collection

        for raw in data["entries"]:
            entry = Entry.from_dict(raw)
            if entry.entry_id in journal.entries:
                raise PersistenceError(f"Identifiant en double : {entry.entry_id!r}.")
            if entry.collection is not None and entry.collection not in journal.collections:
                raise PersistenceError(
                    f"L'entrée {entry.entry_id!r} référence une collection "
                    f"inconnue : {entry.collection!r}."
                )
            journal.entries[entry.entry_id] = entry

        for label, location in data["index"].items():
            if not isinstance(label, str) or not isinstance(location, str):
                raise PersistenceError("Référence d'index invalide.")
            journal.index.register(label, location)

        return journal
