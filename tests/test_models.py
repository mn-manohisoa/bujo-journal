"""Tests unitaires des modèles et exceptions du Bullet Journal."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any, Callable
import uuid

import pytest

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
    ALLOWED_TRANSITIONS,
    EVENT_SYMBOL,
    MONTHS,
    NOTE_SYMBOL,
    TASK_SYMBOLS,
    WEEKDAYS,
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

LOG_DATE = date(2026, 1, 15)
EVENT_DATE = date(2026, 2, 1)
CREATED_AT = datetime(2026, 1, 15, 9, 30, 0)

ALL_EXCEPTIONS = [
    EmptyNameError,
    InvalidDateError,
    EntryNotFoundError,
    InvalidStateTransitionError,
    CollectionError,
    PersistenceError,
]

TASK_ACTIONS: dict[str, Callable[[Entry], Any]] = {
    "complete": lambda entry: entry.complete(),
    "abandon": lambda entry: entry.abandon(),
    "mark_migrated": lambda entry: entry.mark_migrated(),
    "mark_scheduled": lambda entry: entry.mark_scheduled(),
}

ACTION_TARGETS: dict[str, TaskStatus] = {
    "complete": TaskStatus.DONE,
    "abandon": TaskStatus.ABANDONED,
    "mark_migrated": TaskStatus.MIGRATED,
    "mark_scheduled": TaskStatus.SCHEDULED,
}

FINAL_STATUSES = [s for s in TaskStatus if s is not TaskStatus.TODO]


@pytest.fixture
def full_note() -> Note:
    """Fournit une note dont tous les champs sont renseignés.

    Returns:
        Une `Note` avec description, signifiant, collection et dates.
    """
    return Note(
        "Idée de projet",
        description="Un carnet numérique",
        log_date=LOG_DATE,
        signifier=Signifier.IDEA,
        collection="Projets",
        created_at=CREATED_AT,
    )


@pytest.fixture
def full_event() -> Event:
    """Fournit un événement dont tous les champs sont renseignés.

    Returns:
        Un `Event` avec date, heure et attributs communs.
    """
    return Event(
        "Réunion d'équipe",
        EVENT_DATE,
        description="Point d'avancement",
        event_time=time(14, 0),
        signifier=Signifier.PRIORITY,
        collection="ING1",
        created_at=CREATED_AT,
    )


@pytest.fixture
def full_task() -> Task:
    """Fournit une tâche dont tous les champs sont renseignés.

    Returns:
        Une `Task` à l'état `TODO` avec signifiant et collection.
    """
    return Task(
        "Rendre le projet",
        description="Dépôt sur Moodle",
        log_date=LOG_DATE,
        signifier=Signifier.PRIORITY,
        collection="ING1",
        created_at=CREATED_AT,
    )


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class TestExceptions:
    """Tests de la hiérarchie des exceptions métier."""

    def test_base_error_is_an_exception(self) -> None:
        """Vérifie que `BujoError` dérive de `Exception`."""
        assert issubclass(BujoError, Exception)

    @pytest.mark.parametrize("exc_cls", ALL_EXCEPTIONS)
    def test_inherits_from_base_error(
        self, exc_cls: type[BujoError]
    ) -> None:
        """Vérifie que chaque exception métier dérive de `BujoError`.

        Args:
            exc_cls: Classe d'exception métier testée.
        """
        assert issubclass(exc_cls, BujoError)

    @pytest.mark.parametrize("exc_cls", ALL_EXCEPTIONS)
    def test_caught_by_base_error(self, exc_cls: type[BujoError]) -> None:
        """Vérifie qu'un ``except BujoError`` intercepte chaque exception.

        Args:
            exc_cls: Classe d'exception métier testée.
        """
        with pytest.raises(BujoError, match="message de test"):
            raise exc_cls("message de test")


# ---------------------------------------------------------------------------
# Validateurs
# ---------------------------------------------------------------------------


class TestValidateName:
    """Tests du validateur `validate_name`."""

    def test_returns_name_unchanged(self) -> None:
        """Vérifie qu'un nom propre est retourné tel quel."""
        assert validate_name("Courses") == "Courses"

    def test_strips_surrounding_spaces(self) -> None:
        """Vérifie que les espaces en début et fin sont retirés."""
        assert validate_name("  Courses \t\n") == "Courses"

    @pytest.mark.parametrize("value", ["", "   ", "\t\n"])
    def test_rejects_empty_or_blank(self, value: str) -> None:
        """Vérifie le rejet d'une chaîne vide ou composée d'espaces.

        Args:
            value: Chaîne vide ou ne contenant que des espaces.
        """
        with pytest.raises(EmptyNameError):
            validate_name(value)

    @pytest.mark.parametrize("value", [None, 42, ["nom"], b"nom"])
    def test_rejects_non_string(self, value: Any) -> None:
        """Vérifie le rejet d'une valeur qui n'est pas une chaîne.

        Args:
            value: Valeur d'un type autre que `str`.
        """
        with pytest.raises(EmptyNameError):
            validate_name(value)


class TestValidateDate:
    """Tests du validateur `validate_date`."""

    def test_accepts_date(self) -> None:
        """Vérifie qu'un objet `date` est retourné tel quel."""
        assert validate_date(LOG_DATE) is LOG_DATE

    def test_rejects_datetime(self) -> None:
        """Vérifie le rejet explicite d'un `datetime`."""
        with pytest.raises(InvalidDateError):
            validate_date(CREATED_AT)

    @pytest.mark.parametrize("value", ["2026-01-15", None, 20260115])
    def test_rejects_other_types(self, value: Any) -> None:
        """Vérifie le rejet d'une chaîne, de `None` ou d'un entier.

        Args:
            value: Valeur qui n'est pas un objet `date`.
        """
        with pytest.raises(InvalidDateError):
            validate_date(value)


class TestValidateTime:
    """Tests du validateur `validate_time`."""

    def test_accepts_time(self) -> None:
        """Vérifie qu'un objet `time` est retourné tel quel."""
        value = time(8, 15)
        assert validate_time(value) is value

    @pytest.mark.parametrize("value", [CREATED_AT, "08:15", None, 815])
    def test_rejects_other_types(self, value: Any) -> None:
        """Vérifie le rejet d'un `datetime`, d'une chaîne ou autre.

        Args:
            value: Valeur qui n'est pas un objet `time`.
        """
        with pytest.raises(InvalidDateError):
            validate_time(value)


# ---------------------------------------------------------------------------
# Énumérations et constantes
# ---------------------------------------------------------------------------


class TestEnumsAndConstants:
    """Tests des énumérations et constantes du module."""

    def test_entry_type_values(self) -> None:
        """Vérifie les valeurs sérialisées de `EntryType`."""
        assert {member.value for member in EntryType} == {
            "task",
            "event",
            "note",
        }

    def test_task_status_values(self) -> None:
        """Vérifie les valeurs sérialisées de `TaskStatus`."""
        assert {member.value for member in TaskStatus} == {
            "todo",
            "done",
            "migrated",
            "scheduled",
            "abandoned",
        }

    def test_signifier_values(self) -> None:
        """Vérifie les valeurs des signifiants."""
        assert Signifier.NONE.value == ""
        assert Signifier.PRIORITY.value == "*"
        assert Signifier.IDEA.value == "!"

    @pytest.mark.parametrize(
        ("status", "symbol"),
        [
            (TaskStatus.TODO, "•"),
            (TaskStatus.DONE, "×"),
            (TaskStatus.MIGRATED, ">"),
            (TaskStatus.SCHEDULED, "<"),
            (TaskStatus.ABANDONED, "•"),
        ],
    )
    def test_task_symbols(self, status: TaskStatus, symbol: str) -> None:
        """Vérifie le symbole associé à chaque statut de tâche.

        Args:
            status: Statut de tâche testé.
            symbol: Symbole rapid logging attendu pour ce statut.
        """
        assert TASK_SYMBOLS[status] == symbol

    def test_every_status_has_a_symbol(self) -> None:
        """Vérifie que chaque statut possède un symbole."""
        assert set(TASK_SYMBOLS) == set(TaskStatus)

    def test_event_and_note_symbols(self) -> None:
        """Vérifie les symboles d'événement et de note."""
        assert EVENT_SYMBOL == "○"
        assert NOTE_SYMBOL == "–"

    def test_weekdays_and_months(self) -> None:
        """Vérifie les noms de jours et de mois en français."""
        assert len(WEEKDAYS) == 7
        assert len(MONTHS) == 12
        assert WEEKDAYS[0] == "lundi"
        assert MONTHS[-1] == "décembre"

    def test_only_todo_has_outgoing_transitions(self) -> None:
        """Vérifie que seuls les états `TODO` peuvent évoluer."""
        assert set(ALLOWED_TRANSITIONS) == set(TaskStatus)
        for status, targets in ALLOWED_TRANSITIONS.items():
            if status is TaskStatus.TODO:
                assert targets == set(FINAL_STATUSES)
            else:
                assert targets == frozenset()


# ---------------------------------------------------------------------------
# Classe abstraite Entry
# ---------------------------------------------------------------------------


class TestEntry:
    """Tests du comportement commun hérité de `Entry`."""

    def test_cannot_instantiate_abstract_class(self) -> None:
        """Vérifie que `Entry` ne peut pas être instanciée directement."""
        with pytest.raises(TypeError):
            Entry("Abstraite")  # type: ignore[abstract]

    def test_default_values(self) -> None:
        """Vérifie les valeurs par défaut d'une entrée minimale."""
        before = datetime.now()
        note = Note("Minimal")
        after = datetime.now()
        assert note.description == ""
        assert note.log_date in {before.date(), after.date()}
        assert note.signifier is Signifier.NONE
        assert note.collection is None
        assert before <= note.created_at <= after

    def test_name_is_stripped(self) -> None:
        """Vérifie que le nom est nettoyé à la création."""
        assert Note("  Nettoyé  ").name == "Nettoyé"

    @pytest.mark.parametrize("value", ["", "   ", None])
    def test_rejects_invalid_name(self, value: Any) -> None:
        """Vérifie le rejet d'un nom invalide à la création.

        Args:
            value: Nom vide, blanc ou non textuel.
        """
        with pytest.raises(EmptyNameError):
            Note(value)

    def test_name_setter_validates(self) -> None:
        """Vérifie que le setter nettoie puis contrôle le nom."""
        note = Note("Initial")
        note.name = "  Renommé  "
        assert note.name == "Renommé"
        with pytest.raises(EmptyNameError):
            note.name = "   "
        assert note.name == "Renommé"

    def test_generates_uuid4_identifier(self) -> None:
        """Vérifie la génération automatique d'un UUID version 4."""
        note = Note("Identifiée")
        assert uuid.UUID(note.entry_id).version == 4

    def test_same_name_gives_distinct_identifiers(self) -> None:
        """Vérifie que deux entrées de même nom restent distinctes."""
        first, second = Note("A"), Note("A")
        assert first.entry_id != second.entry_id
        assert first != second

    def test_keeps_given_identifier(self) -> None:
        """Vérifie qu'un identifiant fourni est conservé."""
        assert Note("Fixe", entry_id="id-42").entry_id == "id-42"

    @pytest.mark.parametrize("value", ["", "   ", 42])
    def test_rejects_invalid_identifier(self, value: Any) -> None:
        """Vérifie le rejet d'un `entry_id` vide ou non textuel.

        Args:
            value: Identifiant vide, blanc ou d'un type autre que `str`.
        """
        with pytest.raises(PersistenceError):
            Note("Erronée", entry_id=value)

    @pytest.mark.parametrize("value", [CREATED_AT, "2026-01-15"])
    def test_rejects_invalid_log_date(self, value: Any) -> None:
        """Vérifie le rejet d'un `log_date` qui n'est pas une `date`.

        Args:
            value: Valeur de `log_date` invalide.
        """
        with pytest.raises(InvalidDateError):
            Note("Erronée", log_date=value)

    @pytest.mark.parametrize("value", [LOG_DATE, "2026-01-15T09:30"])
    def test_rejects_invalid_created_at(self, value: Any) -> None:
        """Vérifie le rejet d'un `created_at` qui n'est pas un datetime.

        Args:
            value: Valeur de `created_at` invalide.
        """
        with pytest.raises(InvalidDateError):
            Note("Erronée", created_at=value)

    @pytest.mark.parametrize("value", ["*", None, 1])
    def test_rejects_invalid_signifier(self, value: Any) -> None:
        """Vérifie le rejet d'un signifiant hors énumération.

        Args:
            value: Valeur qui n'est pas un membre de `Signifier`.
        """
        with pytest.raises(ValueError):
            Note("Erronée", signifier=value)

    def test_equality_based_on_identifier(self) -> None:
        """Vérifie que l'égalité repose uniquement sur `entry_id`."""
        first = Note("Première", entry_id="same")
        second = Task("Seconde", entry_id="same")
        third = Note("Première", entry_id="other")
        assert first == second
        assert first != third

    def test_equality_with_foreign_object(self) -> None:
        """Vérifie qu'une entrée n'est pas égale à un objet étranger."""
        note = Note("Seule", entry_id="same")
        assert note.__eq__("same") is NotImplemented
        assert note != "same"

    def test_hash_based_on_identifier(self) -> None:
        """Vérifie que le hash permet le dédoublonnage par identifiant."""
        first = Note("Première", entry_id="same")
        second = Note("Seconde", entry_id="same")
        assert hash(first) == hash(second)
        assert len({first, second}) == 1

    @pytest.mark.parametrize("action", list(TASK_ACTIONS))
    @pytest.mark.parametrize("fixture_name", ["full_note", "full_event"])
    def test_task_actions_rejected_on_non_task(
        self,
        request: pytest.FixtureRequest,
        fixture_name: str,
        action: str,
    ) -> None:
        """Vérifie qu'une action de tâche est refusée hors `Task`.

        Args:
            request: Objet pytest permettant de charger une fixture.
            fixture_name: Fixture fournissant une note ou un événement.
            action: Nom de l'action de tâche tentée.
        """
        entry: Entry = request.getfixturevalue(fixture_name)
        snapshot = entry.to_dict()
        with pytest.raises(InvalidStateTransitionError):
            TASK_ACTIONS[action](entry)
        assert entry.to_dict() == snapshot


class TestEntryFromDict:
    """Tests de la fabrique polymorphique `Entry.from_dict`."""

    @pytest.mark.parametrize(
        ("fixture_name", "expected_cls"),
        [
            ("full_note", Note),
            ("full_event", Event),
            ("full_task", Task),
        ],
    )
    def test_dispatches_on_type_key(
        self,
        request: pytest.FixtureRequest,
        fixture_name: str,
        expected_cls: type[Entry],
    ) -> None:
        """Vérifie que le bon type est reconstruit selon la clé `type`.

        Args:
            request: Objet pytest permettant de charger une fixture.
            fixture_name: Nom de la fixture fournissant l'entrée source.
            expected_cls: Sous-classe d'`Entry` attendue après lecture.
        """
        original: Entry = request.getfixturevalue(fixture_name)
        rebuilt = Entry.from_dict(original.to_dict())
        assert type(rebuilt) is expected_cls
        assert rebuilt.to_dict() == original.to_dict()

    @pytest.mark.parametrize("data", [None, [], "note", 42])
    def test_rejects_non_dict(self, data: Any) -> None:
        """Vérifie le rejet de données qui ne sont pas un dictionnaire.

        Args:
            data: Donnée d'un type autre que `dict`.
        """
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    @pytest.mark.parametrize("cls", [Note, Event, Task])
    def test_subclass_rejects_non_dict(self, cls: type[Entry]) -> None:
        """Vérifie que chaque sous-classe rejette un non-dictionnaire.

        Args:
            cls: Sous-classe d'`Entry` testée.
        """
        with pytest.raises(PersistenceError):
            cls.from_dict([])  # type: ignore[arg-type]

    @pytest.mark.parametrize("raw_type", ["inconnu", None, "", "TASK"])
    def test_rejects_unknown_type(
        self, full_note: Note, raw_type: Any
    ) -> None:
        """Vérifie le rejet d'une clé `type` inconnue.

        Args:
            full_note: Note de référence servant de base aux données.
            raw_type: Valeur de `type` non reconnue.
        """
        data = full_note.to_dict()
        data["type"] = raw_type
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_rejects_missing_type(self, full_note: Note) -> None:
        """Vérifie le rejet d'un dictionnaire sans clé `type`.

        Args:
            full_note: Note de référence servant de base aux données.
        """
        data = full_note.to_dict()
        del data["type"]
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_subclass_rejects_mismatched_type(
        self, full_note: Note
    ) -> None:
        """Vérifie qu'une sous-classe refuse un dictionnaire d'autre type.

        Args:
            full_note: Note dont le dictionnaire est relu comme tâche.
        """
        with pytest.raises(PersistenceError):
            Task.from_dict(full_note.to_dict())

    @pytest.mark.parametrize("key", ["name", "log_date", "created_at"])
    def test_rejects_missing_required_field(
        self, full_note: Note, key: str
    ) -> None:
        """Vérifie le rejet si un champ obligatoire est manquant.

        Args:
            full_note: Note de référence servant de base aux données.
            key: Nom du champ obligatoire supprimé.
        """
        data = full_note.to_dict()
        del data[key]
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("name", "   "),
            ("name", 42),
            ("entry_id", ""),
            ("log_date", "15/01/2026"),
            ("log_date", None),
            ("created_at", "hier"),
            ("signifier", "?"),
        ],
    )
    def test_rejects_invalid_field(
        self, full_note: Note, key: str, value: Any
    ) -> None:
        """Vérifie que toute donnée invalide lève `PersistenceError`.

        Args:
            full_note: Note de référence servant de base aux données.
            key: Nom du champ altéré.
            value: Valeur invalide injectée dans le champ.
        """
        data = full_note.to_dict()
        data[key] = value
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_optional_fields_have_defaults(self) -> None:
        """Vérifie les valeurs par défaut des champs optionnels."""
        data = {
            "type": "note",
            "name": "Minimal",
            "log_date": "2026-01-15",
            "created_at": "2026-01-15T09:30:00",
        }
        note = Entry.from_dict(data)
        assert note.description == ""
        assert note.signifier is Signifier.NONE
        assert note.collection is None
        assert uuid.UUID(note.entry_id).version == 4


# ---------------------------------------------------------------------------
# Note
# ---------------------------------------------------------------------------


class TestNote:
    """Tests de la classe `Note`."""

    def test_type_and_symbol(self) -> None:
        """Vérifie le type et le symbole d'une note."""
        note = Note("Observation")
        assert note.entry_type is EntryType.NOTE
        assert note.symbol == "–"

    def test_stores_options(self, full_note: Note) -> None:
        """Vérifie la conservation des options passées au constructeur.

        Args:
            full_note: Note construite avec toutes ses options.
        """
        assert full_note.name == "Idée de projet"
        assert full_note.description == "Un carnet numérique"
        assert full_note.log_date == LOG_DATE
        assert full_note.signifier is Signifier.IDEA
        assert full_note.collection == "Projets"
        assert full_note.created_at == CREATED_AT

    def test_to_dict_matches_contract(self, full_note: Note) -> None:
        """Vérifie le dictionnaire sérialisé selon le format du contrat.

        Args:
            full_note: Note construite avec toutes ses options.
        """
        assert full_note.to_dict() == {
            "type": "note",
            "entry_id": full_note.entry_id,
            "name": "Idée de projet",
            "description": "Un carnet numérique",
            "log_date": "2026-01-15",
            "created_at": "2026-01-15T09:30:00",
            "signifier": "!",
            "collection": "Projets",
        }

    def test_round_trip(self, full_note: Note) -> None:
        """Vérifie l'aller-retour `to_dict` puis `Note.from_dict`.

        Args:
            full_note: Note construite avec toutes ses options.
        """
        rebuilt = Note.from_dict(full_note.to_dict())
        assert isinstance(rebuilt, Note)
        assert rebuilt == full_note
        assert rebuilt.to_dict() == full_note.to_dict()


# ---------------------------------------------------------------------------
# Event
# ---------------------------------------------------------------------------


class TestEvent:
    """Tests de la classe `Event`."""

    def test_type_and_symbol(self) -> None:
        """Vérifie le type et le symbole d'un événement."""
        event = Event("Anniversaire", EVENT_DATE)
        assert event.entry_type is EntryType.EVENT
        assert event.symbol == "○"

    def test_log_date_equals_event_date(self) -> None:
        """Vérifie qu'un événement vit dans le log de sa date."""
        event = Event("Anniversaire", EVENT_DATE)
        assert event.event_date == EVENT_DATE
        assert event.log_date == EVENT_DATE
        assert event.event_time is None

    def test_event_date_is_required(self) -> None:
        """Vérifie que `event_date` est un argument obligatoire."""
        with pytest.raises(TypeError):
            Event("Sans date")  # type: ignore[call-arg]

    def test_stores_options(self, full_event: Event) -> None:
        """Vérifie la conservation de la date, de l'heure et des options.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        assert full_event.event_date == EVENT_DATE
        assert full_event.event_time == time(14, 0)
        assert full_event.description == "Point d'avancement"
        assert full_event.signifier is Signifier.PRIORITY
        assert full_event.collection == "ING1"

    def test_event_date_setter_keeps_log_date_in_sync(
        self, full_event: Event
    ) -> None:
        """Vérifie que changer `event_date` change aussi `log_date`.

        Args:
            full_event: Événement dont la date est modifiée.
        """
        full_event.event_date = LOG_DATE
        assert full_event.log_date == LOG_DATE
        with pytest.raises(InvalidDateError):
            full_event.event_date = CREATED_AT  # type: ignore[assignment]
        assert full_event.event_date == LOG_DATE

    @pytest.mark.parametrize(
        ("event_date", "event_time"),
        [
            (CREATED_AT, None),
            ("2026-02-01", None),
            (None, None),
            (EVENT_DATE, "14:00"),
            (EVENT_DATE, CREATED_AT),
        ],
    )
    def test_rejects_invalid_temporal_values(
        self, event_date: Any, event_time: Any
    ) -> None:
        """Vérifie le rejet d'une date ou d'une heure mal typée.

        Args:
            event_date: Date de l'événement, éventuellement invalide.
            event_time: Heure de l'événement, éventuellement invalide.
        """
        with pytest.raises(InvalidDateError):
            Event("Erroné", event_date, event_time=event_time)

    def test_to_dict_specific_fields(self, full_event: Event) -> None:
        """Vérifie la sérialisation des champs propres à l'événement.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        data = full_event.to_dict()
        assert data["type"] == "event"
        assert data["log_date"] == "2026-02-01"
        assert data["event_date"] == "2026-02-01"
        assert data["event_time"] == "14:00:00"

    def test_round_trip_with_time(self, full_event: Event) -> None:
        """Vérifie l'aller-retour complet d'un événement avec heure.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        rebuilt = Event.from_dict(full_event.to_dict())
        assert isinstance(rebuilt, Event)
        assert rebuilt.to_dict() == full_event.to_dict()

    def test_round_trip_without_time(self) -> None:
        """Vérifie l'aller-retour complet d'un événement sans heure."""
        event = Event("Journée", EVENT_DATE)
        data = event.to_dict()
        assert data["event_time"] is None
        rebuilt = Event.from_dict(data)
        assert rebuilt.event_time is None
        assert rebuilt.to_dict() == data

    def test_from_dict_uses_event_date(self, full_event: Event) -> None:
        """Vérifie que `event_date` prime sur un `log_date` incohérent.

        Args:
            full_event: Événement de référence servant de base aux données.
        """
        data = full_event.to_dict()
        data["log_date"] = "2000-01-01"
        rebuilt = Event.from_dict(data)
        assert rebuilt.log_date == EVENT_DATE

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("event_date", "demain"),
            ("event_date", None),
            ("event_time", "14h"),
            ("event_time", 1400),
        ],
    )
    def test_from_dict_rejects_corrupted_field(
        self, full_event: Event, key: str, value: Any
    ) -> None:
        """Vérifie le rejet d'un champ d'événement corrompu.

        Args:
            full_event: Événement de référence servant de base aux données.
            key: Nom du champ altéré.
            value: Valeur corrompue injectée dans le champ.
        """
        data = full_event.to_dict()
        data[key] = value
        with pytest.raises(PersistenceError):
            Event.from_dict(data)

    def test_from_dict_rejects_missing_event_date(
        self, full_event: Event
    ) -> None:
        """Vérifie le rejet d'un événement sans `event_date`.

        Args:
            full_event: Événement de référence servant de base aux données.
        """
        data = full_event.to_dict()
        del data["event_date"]
        with pytest.raises(PersistenceError):
            Event.from_dict(data)


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------


class TestTaskCreation:
    """Tests de la création d'une `Task`."""

    def test_defaults(self) -> None:
        """Vérifie les valeurs par défaut d'une tâche minimale."""
        task = Task("Lire")
        assert task.entry_type is EntryType.TASK
        assert task.status is TaskStatus.TODO
        assert task.is_pending is True
        assert task.migrated_to is None
        assert task.migrated_from is None

    def test_stores_options(self, full_task: Task) -> None:
        """Vérifie la conservation des options de la tâche.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        assert full_task.log_date == LOG_DATE
        assert full_task.signifier is Signifier.PRIORITY
        assert full_task.collection == "ING1"

    def test_stores_migration_links(self) -> None:
        """Vérifie la conservation des liens de migration."""
        task = Task(
            "Liée",
            status=TaskStatus.MIGRATED,
            migrated_to="id-nouvelle",
            migrated_from="id-ancienne",
        )
        assert task.migrated_to == "id-nouvelle"
        assert task.migrated_from == "id-ancienne"

    @pytest.mark.parametrize("status", list(TaskStatus))
    def test_accepts_any_status(self, status: TaskStatus) -> None:
        """Vérifie qu'un statut valide est accepté à la création.

        Args:
            status: Statut passé au constructeur.
        """
        task = Task("Statut", status=status)
        assert task.status is status
        assert task.is_pending is (status is TaskStatus.TODO)

    @pytest.mark.parametrize("value", ["todo", None, 0])
    def test_rejects_invalid_status(self, value: Any) -> None:
        """Vérifie le rejet d'un statut hors énumération.

        Args:
            value: Valeur qui n'est pas un membre de `TaskStatus`.
        """
        with pytest.raises(ValueError):
            Task("Erronée", status=value)

    @pytest.mark.parametrize("field", ["migrated_to", "migrated_from"])
    @pytest.mark.parametrize("value", ["", "   ", 42, LOG_DATE])
    def test_rejects_invalid_migration_link(
        self, field: str, value: Any
    ) -> None:
        """Vérifie le rejet d'un lien de migration qui n'est pas un id.

        Args:
            field: Nom du lien testé.
            value: Valeur invalide (vide, blanche ou non textuelle).
        """
        with pytest.raises(PersistenceError):
            Task("Erronée", **{field: value})

    @pytest.mark.parametrize(
        ("status", "symbol"),
        [
            (TaskStatus.TODO, "•"),
            (TaskStatus.DONE, "×"),
            (TaskStatus.MIGRATED, ">"),
            (TaskStatus.SCHEDULED, "<"),
            (TaskStatus.ABANDONED, "•"),
        ],
    )
    def test_symbol_follows_status(
        self, status: TaskStatus, symbol: str
    ) -> None:
        """Vérifie que le symbole dépend du statut courant.

        Args:
            status: Statut de la tâche créée.
            symbol: Symbole rapid logging attendu pour ce statut.
        """
        assert Task("Symbole", status=status).symbol == symbol


class TestTaskStateMachine:
    """Tests de la machine à états d'une `Task`."""

    @pytest.mark.parametrize("action", list(TASK_ACTIONS))
    def test_allowed_transition_from_todo(
        self, full_task: Task, action: str
    ) -> None:
        """Vérifie chaque transition autorisée depuis `TODO`.

        Args:
            full_task: Tâche à l'état `TODO`.
            action: Nom de l'action appliquée.
        """
        TASK_ACTIONS[action](full_task)
        assert full_task.status is ACTION_TARGETS[action]
        assert full_task.symbol == TASK_SYMBOLS[ACTION_TARGETS[action]]
        assert full_task.is_pending is False

    @pytest.mark.parametrize("action", list(TASK_ACTIONS))
    def test_transition_keeps_other_fields(
        self, full_task: Task, action: str
    ) -> None:
        """Vérifie qu'une transition ne modifie que le statut.

        Args:
            full_task: Tâche à l'état `TODO`.
            action: Nom de l'action appliquée.
        """
        before = full_task.to_dict()
        TASK_ACTIONS[action](full_task)
        after = full_task.to_dict()
        del before["status"], after["status"]
        assert after == before

    @pytest.mark.parametrize("status", FINAL_STATUSES)
    @pytest.mark.parametrize("action", list(TASK_ACTIONS))
    def test_final_states_are_locked(
        self, status: TaskStatus, action: str
    ) -> None:
        """Vérifie qu'aucune action n'est possible depuis un état final.

        Args:
            status: État final dans lequel se trouve la tâche.
            action: Nom de l'action tentée.
        """
        task = Task("Finale", log_date=LOG_DATE, status=status)
        with pytest.raises(InvalidStateTransitionError):
            TASK_ACTIONS[action](task)
        assert task.status is status

    def test_transition_error_message(self) -> None:
        """Vérifie que le message cite les états source et cible."""
        task = Task("Finie", status=TaskStatus.DONE)
        with pytest.raises(
            InvalidStateTransitionError, match="done -> abandoned"
        ):
            task.abandon()


class TestTaskSerialization:
    """Tests de la sérialisation d'une `Task`."""

    def test_to_dict_matches_contract(self, full_task: Task) -> None:
        """Vérifie le dictionnaire sérialisé selon le format du contrat.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        assert full_task.to_dict() == {
            "type": "task",
            "entry_id": full_task.entry_id,
            "name": "Rendre le projet",
            "description": "Dépôt sur Moodle",
            "log_date": "2026-01-15",
            "created_at": "2026-01-15T09:30:00",
            "signifier": "*",
            "collection": "ING1",
            "status": "todo",
            "migrated_to": None,
            "migrated_from": None,
        }

    def test_round_trip_todo(self, full_task: Task) -> None:
        """Vérifie l'aller-retour complet d'une tâche à faire.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        rebuilt = Task.from_dict(full_task.to_dict())
        assert isinstance(rebuilt, Task)
        assert rebuilt.to_dict() == full_task.to_dict()

    def test_round_trip_migrated_with_links(self) -> None:
        """Vérifie l'aller-retour d'une tâche migrée avec ses liens."""
        task = Task(
            "Migrée",
            log_date=LOG_DATE,
            created_at=CREATED_AT,
            status=TaskStatus.MIGRATED,
            migrated_to="id-nouvelle",
            migrated_from="id-ancienne",
        )
        rebuilt = Entry.from_dict(task.to_dict())
        assert isinstance(rebuilt, Task)
        assert rebuilt.status is TaskStatus.MIGRATED
        assert rebuilt.migrated_to == "id-nouvelle"
        assert rebuilt.migrated_from == "id-ancienne"

    def test_from_dict_without_optional_fields(
        self, full_task: Task
    ) -> None:
        """Vérifie les défauts si statut et liens sont absents.

        Args:
            full_task: Tâche de référence servant de base aux données.
        """
        data = full_task.to_dict()
        for key in ("status", "migrated_to", "migrated_from"):
            del data[key]
        rebuilt = Task.from_dict(data)
        assert rebuilt.status is TaskStatus.TODO
        assert rebuilt.migrated_to is None
        assert rebuilt.migrated_from is None

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("status", "finished"),
            ("status", None),
            ("migrated_to", ""),
            ("migrated_from", 42),
        ],
    )
    def test_from_dict_rejects_corrupted_field(
        self, full_task: Task, key: str, value: Any
    ) -> None:
        """Vérifie le rejet d'un champ de tâche corrompu.

        Args:
            full_task: Tâche de référence servant de base aux données.
            key: Nom du champ altéré.
            value: Valeur corrompue injectée dans le champ.
        """
        data = full_task.to_dict()
        data[key] = value
        with pytest.raises(PersistenceError):
            Task.from_dict(data)
