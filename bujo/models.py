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
from typing import Any, TypeVar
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


def _validate_optional_id(value: Any, field: str) -> str | None:
    """Contrôle un identifiant facultatif (`None` ou texte non vide).

    Args:
        value: Identifiant à vérifier.
        field: Nom du champ, utilisé dans le message d'erreur.

    Returns:
        L'identifiant inchangé, ou `None`.

    Raises:
        PersistenceError: Si l'identifiant n'est ni `None` ni un texte
            non vide.
    """
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise PersistenceError(f"L'identifiant {field} est invalide.")
    return value


class Entry(ABC):
    """Classe abstraite représentant une entrée générique du Bullet Journal.

    Les sous-classes doivent définir `entry_type` et `symbol`. Deux
    entrées sont égales si et seulement si elles ont le même `entry_id`.
    Les actions de tâche (`complete`, `abandon`, `mark_migrated`,
    `mark_scheduled`) sont refusées par défaut et seule `Task` les
    autorise.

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
            ValueError: Si `signifier` n'est pas un `Signifier`.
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

    def _reject_task_action(self, action: str) -> None:
        """Refuse une action réservée aux tâches.

        Args:
            action: Nom de l'action tentée.

        Raises:
            InvalidStateTransitionError: Toujours, car l'entrée n'est pas
                une tâche.
        """
        raise InvalidStateTransitionError(
            f"Action « {action} » impossible sur une entrée de type "
            f"{self.entry_type.value}."
        )

    def complete(self) -> None:
        """Refuse de terminer une entrée qui n'est pas une tâche.

        Raises:
            InvalidStateTransitionError: Toujours, hors `Task`.
        """
        self._reject_task_action("complete")

    def abandon(self) -> None:
        """Refuse d'abandonner une entrée qui n'est pas une tâche.

        Raises:
            InvalidStateTransitionError: Toujours, hors `Task`.
        """
        self._reject_task_action("abandon")

    def mark_migrated(self) -> None:
        """Refuse de migrer une entrée qui n'est pas une tâche.

        Raises:
            InvalidStateTransitionError: Toujours, hors `Task`.
        """
        self._reject_task_action("mark_migrated")

    def mark_scheduled(self) -> None:
        """Refuse de planifier une entrée qui n'est pas une tâche.

        Raises:
            InvalidStateTransitionError: Toujours, hors `Task`.
        """
        self._reject_task_action("mark_scheduled")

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
            Un dictionnaire JSON-compatible (dates au format ISO 8601),
            dont la clé `"type"` indique le type d'entrée.
        """
        return {
            "type": self.entry_type.value,
            "entry_id": self.entry_id,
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

        Aiguille sur la clé `"type"` vers `Task`, `Event` ou `Note`.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            Une instance de `Task`, `Event` ou `Note`.

        Raises:
            PersistenceError: Si le dictionnaire, le type ou l'un des
                champs est invalide.
        """
        if not isinstance(data, dict):
            raise PersistenceError("Les données doivent être un dictionnaire.")
        raw_type = data.get("type")
        builders: dict[str, type[Entry]] = {
            EntryType.TASK.value: Task,
            EntryType.EVENT.value: Event,
            EntryType.NOTE.value: Note,
        }
        target_cls = builders.get(str(raw_type))
        if target_cls is None:
            raise PersistenceError(f"Type d'entrée inconnu : {raw_type!r}.")
        return target_cls.from_dict(data)


def _parse_common_fields(
    data: dict[str, Any], expected: EntryType
) -> dict[str, Any]:
    """Extrait et valide les champs communs depuis un dictionnaire.

    Args:
        data: Dictionnaire issu de la désérialisation JSON.
        expected: Type d'entrée attendu pour la clé `"type"`.

    Returns:
        Les arguments nommés communs à passer au constructeur d'`Entry`.

    Raises:
        PersistenceError: Si les données ne sont pas un dictionnaire, si
            le type ne correspond pas ou si un champ obligatoire manque ou
            est corrompu.
    """
    if not isinstance(data, dict):
        raise PersistenceError("Les données doivent être un dictionnaire.")
    if data.get("type") != expected.value:
        raise PersistenceError(
            f"Type attendu {expected.value!r}, reçu {data.get('type')!r}."
        )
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


_EntryT = TypeVar("_EntryT", bound=Entry)


def _build_or_fail(cls: type[_EntryT], **kwargs: Any) -> _EntryT:
    """Construit une entrée en convertissant toute erreur en persistance.

    Args:
        cls: Sous-classe d'`Entry` à instancier.
        **kwargs: Arguments nommés du constructeur.

    Returns:
        L'entrée construite.

    Raises:
        PersistenceError: Si le constructeur rejette les données.
    """
    try:
        return cls(**kwargs)
    except PersistenceError:
        raise
    except (EmptyNameError, InvalidDateError, ValueError, TypeError) as exc:
        raise PersistenceError(f"Données invalides : {exc}") from exc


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
            PersistenceError: Si les données sont invalides.
        """
        common = _parse_common_fields(data, EntryType.NOTE)
        return _build_or_fail(cls, **common)


class Event(Entry):
    """Représente un événement daté dans le Bullet Journal.

    Un événement vit dans le log de sa date : `log_date` et `event_date`
    désignent toujours la même date. En plus des attributs hérités
    d'`Entry` :

    Attributes:
        event_date: Date de l'événement (synonyme de `log_date`).
        event_time: Heure de l'événement, ou `None`.
    """

    def __init__(
        self,
        name: str,
        event_date: date,
        description: str = "",
        event_time: time | None = None,
        signifier: Signifier = Signifier.NONE,
        collection: str | None = None,
        entry_id: str | None = None,
        created_at: datetime | None = None,
    ) -> None:
        """Initialise un événement à sa date et, éventuellement, son heure.

        Args:
            name: Titre court de l'événement.
            event_date: Date de l'événement, qui fixe aussi `log_date`.
            description: Détails complémentaires.
            event_time: Heure de l'événement, si elle est connue.
            signifier: Signifiant éventuel.
            collection: Nom de la collection associée.
            entry_id: Identifiant unique (généré si absent).
            created_at: Horodatage de création.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si `event_date`, `event_time` ou
                `created_at` est invalide.
            PersistenceError: Si `entry_id` fourni est invalide.
            ValueError: Si `signifier` n'est pas un `Signifier`.
        """
        super().__init__(
            name=name,
            description=description,
            log_date=validate_date(event_date),
            signifier=signifier,
            collection=collection,
            entry_id=entry_id,
            created_at=created_at,
        )
        self.event_time: time | None = (
            None if event_time is None else validate_time(event_time)
        )

    @property
    def event_date(self) -> date:
        """Retourne la date de l'événement.

        Returns:
            La date de l'événement, identique à `log_date`.
        """
        return self.log_date

    @event_date.setter
    def event_date(self, value: date) -> None:
        """Change la date de l'événement (et donc son `log_date`).

        Args:
            value: Nouvelle date de l'événement.

        Raises:
            InvalidDateError: Si `value` n'est pas une `date` stricte.
        """
        self.log_date = validate_date(value)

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
            Les champs communs complétés de `event_date` (ISO 8601) et de
            `event_time` (`"HH:MM:SS"` ou `None`).
        """
        data = super().to_dict()
        data["event_date"] = self.event_date.isoformat()
        data["event_time"] = (
            self.event_time.isoformat() if self.event_time is not None
            else None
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
            PersistenceError: Si les données sont invalides, notamment si
                `event_date` est absente ou corrompue.
        """
        common = _parse_common_fields(data, EntryType.EVENT)
        del common["log_date"]
        try:
            event_date = date.fromisoformat(data["event_date"])
            raw_time = data.get("event_time")
            event_time = (
                time.fromisoformat(raw_time) if raw_time is not None
                else None
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PersistenceError(
                f"Données d'événement invalides : {exc}"
            ) from exc
        return _build_or_fail(
            cls, **common, event_date=event_date, event_time=event_time
        )


class Task(Entry):
    """Représente une tâche actionnable dans le Bullet Journal.

    Le statut évolue via `complete`, `abandon`, `mark_migrated` et
    `mark_scheduled` selon `ALLOWED_TRANSITIONS`. La création de la
    nouvelle tâche lors d'une migration relève du `Journal`, qui renseigne
    aussi les liens `migrated_to` et `migrated_from`. En plus des
    attributs hérités d'`Entry` :

    Attributes:
        status: État courant de la tâche.
        migrated_to: `entry_id` de la tâche créée par migration ou
            planification, ou `None`.
        migrated_from: `entry_id` de la tâche d'origine si celle-ci est
            issue d'une migration, ou `None`.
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
        migrated_to: str | None = None,
        migrated_from: str | None = None,
    ) -> None:
        """Initialise une tâche avec son état et ses liens de migration.

        Args:
            name: Titre court de la tâche.
            description: Détails complémentaires.
            log_date: Date du log (aujourd'hui par défaut).
            signifier: Signifiant éventuel.
            collection: Nom de la collection associée.
            entry_id: Identifiant unique (généré si absent).
            created_at: Horodatage de création.
            status: État initial de la tâche (`TODO` par défaut).
            migrated_to: `entry_id` de la tâche issue de la migration.
            migrated_from: `entry_id` de la tâche d'origine.

        Raises:
            EmptyNameError: Si le nom est vide.
            InvalidDateError: Si `log_date` ou `created_at` est invalide.
            PersistenceError: Si un identifiant fourni est invalide.
            ValueError: Si `status` ou `signifier` est invalide.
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
        self.migrated_to: str | None = _validate_optional_id(
            migrated_to, "migrated_to"
        )
        self.migrated_from: str | None = _validate_optional_id(
            migrated_from, "migrated_from"
        )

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
    def is_pending(self) -> bool:
        """Indique si la tâche est encore à faire.

        Returns:
            `True` si le statut est `TODO`, `False` sinon.
        """
        return self.status is TaskStatus.TODO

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
        logger.debug(
            "Tâche %s : %s -> %s.",
            self.entry_id, self.status.value, target_status.value,
        )
        self.status = target_status

    def complete(self) -> None:
        """Marque la tâche comme terminée.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.DONE)

    def abandon(self) -> None:
        """Marque la tâche comme abandonnée.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.ABANDONED)

    def mark_migrated(self) -> None:
        """Marque la tâche comme migrée vers un autre log.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.MIGRATED)

    def mark_scheduled(self) -> None:
        """Marque la tâche comme planifiée dans le Future Log.

        Raises:
            InvalidStateTransitionError: Si la tâche n'est plus à faire.
        """
        self._transition_to(TaskStatus.SCHEDULED)

    def to_dict(self) -> dict[str, Any]:
        """Sérialise la tâche en dictionnaire.

        Returns:
            Les champs communs complétés de `status`, `migrated_to` et
            `migrated_from`.
        """
        data = super().to_dict()
        data["status"] = self.status.value
        data["migrated_to"] = self.migrated_to
        data["migrated_from"] = self.migrated_from
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Reconstruit une instance `Task` depuis un dictionnaire.

        Args:
            data: Dictionnaire issu de la désérialisation JSON.

        Returns:
            La tâche reconstruite (`TODO` si `status` est absent).

        Raises:
            PersistenceError: Si les données sont invalides.
        """
        common = _parse_common_fields(data, EntryType.TASK)
        try:
            status = TaskStatus(data.get("status", TaskStatus.TODO.value))
        except ValueError as exc:
            raise PersistenceError(
                f"Données de tâche invalides : {exc}"
            ) from exc
        return _build_or_fail(
            cls,
            **common,
            status=status,
            migrated_to=data.get("migrated_to"),
            migrated_from=data.get("migrated_from"),
        )
