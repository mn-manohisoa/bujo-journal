"""Modèle objet du Bullet Journal : entrées, tâches, événements et notes.

Le module contient :

* les énumérations :class:`EntryType`, :class:`TaskStatus` et :class:`Signifier` ;
* la classe abstraite :class:`Entry`, base commune des trois types d'entrées ;
* les classes dérivées :class:`Task`, :class:`Event` et :class:`Note`.

Toute la validation (nom vide, date invalide, transition d'état interdite)
est faite ici, pour qu'aucune entrée invalide ne puisse exister.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime, time
from enum import Enum
import logging
from typing import Any
import uuid

from bujo.exceptions import (
    EmptyNameError,
    InvalidDateError,
    InvalidStateTransitionError,
    PersistenceError,
)

logger = logging.getLogger(__name__)


class EntryType(Enum):
    """Types d'entrées supportés dans le Bullet Journal.

    Attributes:
        TASK: Tâche actionnable.
        EVENT: Événement daté.
        NOTE: Note factuelle ou observation.
    """

    TASK = "task"
    EVENT = "event"
    NOTE = "note"


class TaskStatus(Enum):
    """États possibles du cycle de vie d'une tâche.

    Seul `TODO` peut évoluer ; les autres états sont terminaux (voir
    `ALLOWED_TRANSITIONS`).

    Attributes:
        TODO: Tâche à faire (état initial).
        DONE: Tâche terminée.
        MIGRATED: Tâche reportée vers un autre log.
        SCHEDULED: Tâche planifiée dans le Future Log.
        ABANDONED: Tâche abandonnée, devenue inutile.
    """

    TODO = "todo"
    DONE = "done"
    MIGRATED = "migrated"
    SCHEDULED = "scheduled"
    ABANDONED = "abandoned"


class Signifier(Enum):
    """Signifiants du rapid logging.

    Attributes:
        NONE: Aucun signifiant.
        PRIORITY: Entrée prioritaire (`*`).
        IDEA: Idée ou inspiration (`!`).
    """

    NONE = ""
    PRIORITY = "*"
    IDEA = "!"


ALLOWED_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.TODO: frozenset({
        TaskStatus.DONE,
        TaskStatus.ABANDONED,
        TaskStatus.MIGRATED,
        TaskStatus.SCHEDULED,
    }),
    TaskStatus.DONE: frozenset(),
    TaskStatus.ABANDONED: frozenset(),
    TaskStatus.MIGRATED: frozenset(),
    TaskStatus.SCHEDULED: frozenset(),
}

TASK_SYMBOLS: dict[TaskStatus, str] = {
    TaskStatus.TODO: "•",
    TaskStatus.DONE: "×",
    TaskStatus.MIGRATED: ">",
    TaskStatus.SCHEDULED: "<",
    TaskStatus.ABANDONED: "•",
}

EVENT_SYMBOL: str = "○"
NOTE_SYMBOL: str = "–"

WEEKDAYS: tuple[str, ...] = (
    "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
)

MONTHS: tuple[str, ...] = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)


def validate_name(name: str) -> str:
    """Nettoie et contrôle qu'un libellé n'est pas vide.

    Args:
        name: Chaîne brute à vérifier.

    Returns:
        La chaîne nettoyée des espaces en début et fin.

    Raises:
        EmptyNameError: Si le paramètre n'est pas une chaîne ou est vide.
    """
    if not isinstance(name, str):
        raise EmptyNameError("Le nom attendu doit être du texte.")
    cleaned = name.strip()
    if not cleaned:
        raise EmptyNameError("Le nom ne peut pas être vide.")
    return cleaned


def validate_date(value: Any) -> date:
    """Contrôle qu'une valeur est bien un objet `date` strict.

    Args:
        value: Donnée à vérifier.

    Returns:
        L'objet `datetime.date` validé.

    Raises:
        InvalidDateError: Si la valeur est un `datetime` ou d'un autre type.
    """
    if not isinstance(value, date) or isinstance(value, datetime):
        raise InvalidDateError(f"Date invalide : {value!r}.")
    return value


def validate_time(value: Any) -> time:
    """Contrôle qu'une valeur est bien un objet `time`.

    Args:
        value: Donnée à vérifier.

    Returns:
        L'objet `datetime.time` validé.

    Raises:
        InvalidDateError: Si la valeur n'est pas un objet `datetime.time`.
    """
    if not isinstance(value, time):
        raise InvalidDateError(f"Heure invalide : {value!r}.")
    return value


class Entry(ABC):
    """Classe abstraite représentant une entrée générique du Bullet Journal.

    Les sous-classes doivent définir `entry_type` et `symbol`. Deux
    entrées sont égales si et seulement si elles ont le même `entry_id`.

    Attributes:
        name: Titre court de l'entrée, validé non vide.
        description: Détails complémentaires.
        log_date: Date du log auquel l'entrée appartient.
        created_at: Horodatage de création.
        signifier: Signifiant rapid logging.
        collection: Nom de la collection associée, ou `None`.
        entry_id: Identifiant unique (UUID v4 par défaut).
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        log_date: date | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
        entry_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        """Initialise une entrée du Bullet Journal.

        Args:
            name: Titre court de l'entrée.
            description: Détails complémentaires.
            log_date: Date du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom de la collection associée.
            entry_id: Identifiant unique (généré si absent).
            created_at: Horodatage de création.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si `log_date` ou `created_at` est invalide.
            PersistenceError: Si `entry_id` fourni est invalide.
        """
        self._name: str = validate_name(name)
        self.description: str = description
        self.log_date: date = (
            date.today() if log_date is None else validate_date(log_date)
        )
        if created_at is not None and not isinstance(created_at, datetime):
            raise InvalidDateError("created_at doit être un objet datetime.")
        self.created_at: datetime = (
            created_at if created_at is not None else datetime.now()
        )
        if not isinstance(signifier, Signifier):
            raise ValueError(f"Signifiant invalide : {signifier!r}.")
        self.signifier: Signifier = signifier
        self.collection: str | None = collection
        if entry_id is not None:
            if not isinstance(entry_id, str) or not entry_id.strip():
                raise PersistenceError("L'identifiant entry_id est invalide.")
            self.entry_id: str = entry_id
        else:
            self.entry_id = str(uuid.uuid4())

    @property
    def name(self) -> str:
        """Retourne le nom de l'entrée.

        Returns:
            Le nom validé, sans espaces en début ni en fin.
        """
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        """Change le nom de l'entrée après validation.

        Args:
            value: Nouveau nom de l'entrée.

        Raises:
            EmptyNameError: Si le nouveau nom est vide ou non textuel.
        """
        self._name = validate_name(value)

    @property
    @abstractmethod
    def entry_type(self) -> EntryType:
        """Retourne le type de l'entrée.

        Returns:
            Le membre d'`EntryType` correspondant à la sous-classe.
        """

    @property
    @abstractmethod
    def symbol(self) -> str:
        """Retourne le symbole associé à l'entrée.

        Returns:
            Le symbole rapid logging de l'entrée.
        """

    def __eq__(self, other: object) -> bool:
        """Compare deux entrées selon leur identifiant unique.

        Args:
            other: Objet à comparer avec l'entrée courante.

        Returns:
            `True` si les deux entrées partagent le même `entry_id`,
            `NotImplemented` si `other` n'est pas une `Entry`.
        """
        if not isinstance(other, Entry):
            return NotImplemented
        return self.entry_id == other.entry_id

    def __hash__(self) -> int:
        """Retourne le hash basé sur l'identifiant unique.

        Returns:
            Le hash de `entry_id`.
        """
        return hash(self.entry_id)

    def to_dict(self) -> dict[str, Any]:
        """Sérialise les attributs communs de l'entrée en dictionnaire.

        Returns:
            Un dictionnaire JSON-compatible (dates au format ISO 8601).
        """
        return {
            "entry_id": self.entry_id,
            "entry_type": self.entry_type.value,
            "name": self.name,
            "description": self.description,
            "log_date": self.log_date.isoformat(),
            "created_at": self.created_at.isoformat(),
            "signifier": self.signifier.value,
            "collection": self.collection,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Entry:
        """Reconstruit une sous-classe d'entrée depuis un dictionnaire.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            Une instance de `Task`, `Event` ou `Note`.

        Raises:
            PersistenceError: Si le dictionnaire ou le type est invalide.
        """
        if not isinstance(data, dict):
            raise PersistenceError("Les données doivent être un dictionnaire.")
        raw_type = data.get("entry_type")
        builders: dict[str, type[Entry]] = {
            EntryType.TASK.value: Task,
            EntryType.EVENT.value: Event,
            EntryType.NOTE.value: Note,
        }
        target_cls = builders.get(str(raw_type))
        if target_cls is None:
            raise PersistenceError(f"Type d'entrée inconnu : {raw_type!r}.")
        return target_cls.from_dict(data)


def _parse_common_fields(data: dict[str, Any]) -> dict[str, Any]:
    """Extrait et valide les champs communs depuis un dictionnaire.

    Args:
        data: Dictionnaire issu de la désérialisation JSON.

    Returns:
        Les arguments nommés communs à passer au constructeur d'`Entry`.

    Raises:
        PersistenceError: Si un champ obligatoire manque ou est corrompu.
    """
    try:
        name = data["name"]
        log_date = date.fromisoformat(data["log_date"])
        created_at = datetime.fromisoformat(data["created_at"])
        signifier = Signifier(data.get("signifier", ""))
    except (KeyError, TypeError, ValueError) as exc:
        raise PersistenceError(f"Données corrompues : {exc}") from exc

    return {
        "name": name,
        "description": data.get("description", ""),
        "log_date": log_date,
        "created_at": created_at,
        "signifier": signifier,
        "collection": data.get("collection"),
        "entry_id": data.get("entry_id"),
    }


class Note(Entry):
    """Représente une note factuelle ou une observation dans le journal.

    Une note n'ajoute aucun attribut à ceux hérités d'`Entry` ; elle se
    distingue par son type `EntryType.NOTE` et son symbole `–`.
    """

    @property
    def entry_type(self) -> EntryType:
        """Retourne le type `EntryType.NOTE`.

        Returns:
            `EntryType.NOTE`.
        """
        return EntryType.NOTE

    @property
    def symbol(self) -> str:
        """Retourne le symbole rapid logging d'une note.

        Returns:
            Le tiret `NOTE_SYMBOL`.
        """
        return NOTE_SYMBOL

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Note:
        """Reconstruit une instance `Note` depuis un dictionnaire.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            La note reconstruite.

        Raises:
            PersistenceError: Si les données sont corrompues.
            EmptyNameError: Si le nom stocké est vide.
        """
        return cls(**_parse_common_fields(data))


class Event(Entry):
    """Représente un événement daté dans le Bullet Journal.

    En plus des attributs hérités d'`Entry` :

    Attributes:
        event_date: Date de l'événement (`log_date` par défaut).
        start_time: Heure de début, ou `None`.
        end_time: Heure de fin, ou `None` ; jamais avant `start_time`.
        location: Lieu de l'événement.
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        log_date: date | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
        entry_id: str | None = None,
        created_at: datetime | None = None,
        event_date: date | None = None,
        start_time: time | None = None,
        end_time: time | None = None,
        location: str = "",
    ) -> None:
        """Initialise un événement avec sa date, ses horaires et son lieu.

        Args:
            name: Titre court de l'événement.
            description: Détails complémentaires.
            log_date: Date du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom de la collection associée.
            entry_id: Identifiant unique (généré si absent).
            created_at: Horodatage de création.
            event_date: Date de l'événement (`log_date` par défaut).
            start_time: Heure de début éventuelle.
            end_time: Heure de fin éventuelle.
            location: Lieu de l'événement.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si une date ou une heure est invalide, ou si
                `end_time` précède `start_time`.
            PersistenceError: Si `entry_id` fourni est invalide.
        """
        super().__init__(
            name=name,
            description=description,
            log_date=log_date,
            signifier=signifier,
            collection=collection,
            entry_id=entry_id,
            created_at=created_at,
        )
        self.event_date: date = (
            self.log_date if event_date is None else validate_date(event_date)
        )
        self.start_time: time | None = (
            None if start_time is None else validate_time(start_time)
        )
        self.end_time: time | None = (
            None if end_time is None else validate_time(end_time)
        )
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time < self.start_time
        ):
            raise InvalidDateError("L'heure de fin précède l'heure de début.")
        self.location: str = location

    @property
    def entry_type(self) -> EntryType:
        """Retourne le type `EntryType.EVENT`.

        Returns:
            `EntryType.EVENT`.
        """
        return EntryType.EVENT

    @property
    def symbol(self) -> str:
        """Retourne le symbole rapid logging d'un événement.

        Returns:
            Le cercle `EVENT_SYMBOL`.
        """
        return EVENT_SYMBOL

    def to_dict(self) -> dict[str, Any]:
        """Sérialise l'événement en dictionnaire.

        Returns:
            Les champs communs complétés de la date, des horaires et du
            lieu (heures au format ISO 8601 ou `None`).
        """
        data = super().to_dict()
        data.update(
            {
                "event_date": self.event_date.isoformat(),
                "start_time": (
                    self.start_time.isoformat()
                    if self.start_time is not None
                    else None
                ),
                "end_time": (
                    self.end_time.isoformat()
                    if self.end_time is not None
                    else None
                ),
                "location": self.location,
            }
        )
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Event:
        """Reconstruit une instance `Event` depuis un dictionnaire.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            L'événement reconstruit.

        Raises:
            PersistenceError: Si les données sont corrompues.
            EmptyNameError: Si le nom stocké est vide.
            InvalidDateError: Si l'heure de fin précède l'heure de début.
        """
        common = _parse_common_fields(data)
        try:
            raw_event_date = data.get("event_date")
            event_date = (
                date.fromisoformat(raw_event_date)
                if raw_event_date is not None
                else None
            )
            raw_start = data.get("start_time")
            start_time = (
                time.fromisoformat(raw_start)
                if raw_start is not None
                else None
            )
            raw_end = data.get("end_time")
            end_time = (
                time.fromisoformat(raw_end) if raw_end is not None else None
            )
        except (TypeError, ValueError) as exc:
            raise PersistenceError(
                f"Données d'événement invalides : {exc}"
            ) from exc

        return cls(
            **common,
            event_date=event_date,
            start_time=start_time,
            end_time=end_time,
            location=data.get("location", ""),
        )


class Task(Entry):
    """Représente une tâche actionnable dans le Bullet Journal.

    Le statut évolue via `complete`, `abandon`, `migrate` et `schedule`
    selon `ALLOWED_TRANSITIONS`. En plus des attributs hérités
    d'`Entry` :

    Attributes:
        status: État courant de la tâche.
        due_date: Échéance éventuelle, ou `None`.
        migrated_to: Date vers laquelle la tâche a été migrée ou
            planifiée, ou `None`.
        completed_at: Horodatage de fin si la tâche est terminée,
            sinon `None`.
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        log_date: date | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
        entry_id: str | None = None,
        created_at: datetime | None = None,
        status: TaskStatus = TaskStatus.TODO,
        due_date: date | None = None,
        migrated_to: date | None = None,
        completed_at: datetime | None = None,
    ) -> None:
        """Initialise une tâche avec son état et ses échéances éventuelles.

        Args:
            name: Titre court de la tâche.
            description: Détails complémentaires.
            log_date: Date du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom de la collection associée.
            entry_id: Identifiant unique (généré si absent).
            created_at: Horodatage de création.
            status: État initial de la tâche (`TODO` par défaut).
            due_date: Échéance éventuelle.
            migrated_to: Date vers laquelle la tâche a été déplacée.
            completed_at: Horodatage de fin si la tâche est terminée.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si une date ou un horodatage est invalide.
            PersistenceError: Si `entry_id` fourni est invalide.
            ValueError: Si `status` n'est pas un `TaskStatus`.
        """
        super().__init__(
            name=name,
            description=description,
            log_date=log_date,
            signifier=signifier,
            collection=collection,
            entry_id=entry_id,
            created_at=created_at,
        )
        if not isinstance(status, TaskStatus):
            raise ValueError(f"Statut de tâche invalide : {status!r}.")
        self.status: TaskStatus = status
        self.due_date: date | None = (
            None if due_date is None else validate_date(due_date)
        )
        self.migrated_to: date | None = (
            None if migrated_to is None else validate_date(migrated_to)
        )
        if completed_at is not None and not isinstance(completed_at, datetime):
            raise InvalidDateError("completed_at doit être un objet datetime.")
        self.completed_at: datetime | None = completed_at

    @property
    def entry_type(self) -> EntryType:
        """Retourne le type `EntryType.TASK`.

        Returns:
            `EntryType.TASK`.
        """
        return EntryType.TASK

    @property
    def symbol(self) -> str:
        """Retourne le symbole associé à l'état courant de la tâche.

        Returns:
            Le symbole de `TASK_SYMBOLS` correspondant au statut.
        """
        return TASK_SYMBOLS[self.status]

    @property
    def is_overdue(self) -> bool:
        """Indique si la tâche est à faire avec une échéance dépassée.

        Returns:
            `True` si la tâche est `TODO` et que `due_date` est antérieure
            à aujourd'hui, `False` sinon.
        """
        return (
            self.due_date is not None
            and self.status == TaskStatus.TODO
            and self.due_date < date.today()
        )

    def _transition_to(self, target_status: TaskStatus) -> None:
        """Applique une transition d'état si elle est autorisée.

        Args:
            target_status: État vers lequel faire évoluer la tâche.

        Raises:
            InvalidStateTransitionError: Si la transition est interdite.
        """
        if target_status not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidStateTransitionError(
                f"Transition interdite : "
                f"{self.status.value} -> {target_status.value}."
            )
        self.status = target_status

    def complete(self) -> None:
        """Marque la tâche comme terminée.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.DONE)
        self.completed_at = datetime.now()

    def abandon(self) -> None:
        """Marque la tâche comme abandonnée.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.ABANDONED)

    def _clone_to_date(
        self, target_date: date, transition: TaskStatus
    ) -> Task:
        """Transitionne la tâche et crée sa copie sur la date cible.

        Args:
            target_date: Date du log où placer la copie.
            transition: État final de la tâche source (`MIGRATED` ou
                `SCHEDULED`).

        Returns:
            Une nouvelle tâche `TODO` datée de `target_date`.

        Raises:
            InvalidDateError: Si `target_date` n'est pas une `date`.
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        valid_target = validate_date(target_date)
        self._transition_to(transition)
        self.migrated_to = valid_target
        logger.debug("Tâche %s déplacée vers %s.", self.entry_id, valid_target)
        return Task(
            name=self.name,
            description=self.description,
            log_date=valid_target,
            signifier=self.signifier,
            collection=self.collection,
            due_date=self.due_date,
        )

    def migrate(self, target_date: date) -> Task:
        """Migre la tâche vers une nouvelle date et retourne la copie.

        Args:
            target_date: Date du log où migrer la tâche.

        Returns:
            La copie `TODO` de la tâche, datée de `target_date`.

        Raises:
            InvalidDateError: Si `target_date` n'est pas une `date`.
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        return self._clone_to_date(target_date, TaskStatus.MIGRATED)

    def schedule(self, target_date: date) -> Task:
        """Planifie la tâche dans le Future Log et retourne la copie.

        Args:
            target_date: Date future à laquelle planifier la tâche.

        Returns:
            La copie `TODO` de la tâche, datée de `target_date`.

        Raises:
            InvalidDateError: Si `target_date` n'est pas une `date`.
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        return self._clone_to_date(target_date, TaskStatus.SCHEDULED)

    def to_dict(self) -> dict[str, Any]:
        """Sérialise la tâche en dictionnaire.

        Returns:
            Les champs communs complétés du statut, de l'échéance, de la
            date de migration et de l'horodatage de fin.
        """
        data = super().to_dict()
        data.update(
            {
                "status": self.status.value,
                "due_date": (
                    self.due_date.isoformat()
                    if self.due_date is not None
                    else None
                ),
                "migrated_to": (
                    self.migrated_to.isoformat()
                    if self.migrated_to is not None
                    else None
                ),
                "completed_at": (
                    self.completed_at.isoformat()
                    if self.completed_at is not None
                    else None
                ),
            }
        )
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Reconstruit une instance `Task` depuis un dictionnaire.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            La tâche reconstruite.

        Raises:
            PersistenceError: Si les données sont corrompues.
            EmptyNameError: Si le nom stocké est vide.
        """
        common = _parse_common_fields(data)
        try:
            status = TaskStatus(data.get("status", TaskStatus.TODO.value))
            raw_due = data.get("due_date")
            due_date = (
                date.fromisoformat(raw_due) if raw_due is not None else None
            )
            raw_migrated = data.get("migrated_to")
            migrated_to = (
                date.fromisoformat(raw_migrated)
                if raw_migrated is not None
                else None
            )
            raw_completed = data.get("completed_at")
            completed_at = (
                datetime.fromisoformat(raw_completed)
                if raw_completed is not None
                else None
            )
        except (TypeError, ValueError) as exc:
            raise PersistenceError(
                f"Données de tâche invalides : {exc}"
            ) from exc

        return cls(
            **common,
            status=status,
            due_date=due_date,
            migrated_to=migrated_to,
            completed_at=completed_at,
        )
