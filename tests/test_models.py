
"""Tests unitaires des modèles et exceptions du Bullet Journal."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Callable
import uuid

import pytest

from bujo.exceptions import (
    EmptyNameError,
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
TARGET_DATE = date(2026, 2, 1)
CREATED_AT = datetime(2026, 1, 15, 9, 30, 0)
TODAY = date.today()


def _make_terminal_task(status: TaskStatus) -> Task:
    """Construit une tâche amenée dans l'état terminal demandé.

    Args:
        status: État terminal à atteindre (tout statut sauf `TODO`).

    Returns:
        Une tâche dont le statut courant vaut `status`.
    """
    task = Task("Tâche terminale", log_date=LOG_DATE)
    actions: dict[TaskStatus, Callable[[], Any]] = {
        TaskStatus.DONE: task.complete,
        TaskStatus.ABANDONED: task.abandon,
        TaskStatus.MIGRATED: lambda: task.migrate(TARGET_DATE),
        TaskStatus.SCHEDULED: lambda: task.schedule(TARGET_DATE),
    }
    actions[status]()
    return task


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
        Un `Event` avec date, horaires, lieu et attributs communs.
    """
    return Event(
        "Réunion d'équipe",
        description="Point d'avancement",
        log_date=LOG_DATE,
        signifier=Signifier.PRIORITY,
        collection="ING1",
        created_at=CREATED_AT,
        event_date=TARGET_DATE,
        start_time=time(14, 0),
        end_time=time(15, 30),
        location="Salle B12",
    )


@pytest.fixture
def full_task() -> Task:
    """Fournit une tâche dont tous les champs sont renseignés.

    Returns:
        Une `Task` à l'état `TODO` avec une échéance au `TARGET_DATE`.
    """
    return Task(
        "Rendre le projet",
        description="Dépôt sur Moodle",
        log_date=LOG_DATE,
        signifier=Signifier.PRIORITY,
        collection="ING1",
        created_at=CREATED_AT,
        due_date=TARGET_DATE,
    )


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class TestExceptions:
    """Tests de la hiérarchie des exceptions métier."""

    @pytest.mark.parametrize(
        "exc_cls",
        [
            EmptyNameError,
            InvalidDateError,
            InvalidStateTransitionError,
            PersistenceError,
        ],
    )
    def test_exceptions_are_raisable_with_message(
        self, exc_cls: type[Exception]
    ) -> None:
        """Vérifie que chaque exception se lève et conserve son message.

        Args:
            exc_cls: Classe d'exception métier testée.
        """
        with pytest.raises(exc_cls, match="message de test"):
            raise exc_cls("message de test")

    @pytest.mark.parametrize(
        "exc_cls",
        [
            EmptyNameError,
            InvalidDateError,
            InvalidStateTransitionError,
            PersistenceError,
        ],
    )
    def test_exceptions_inherit_from_exception(
        self, exc_cls: type[Exception]
    ) -> None:
        """Vérifie que chaque exception dérive de `Exception`.

        Args:
            exc_cls: Classe d'exception métier testée.
        """
        assert issubclass(exc_cls, Exception)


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

    def test_weekdays_and_months_lengths(self) -> None:
        """Vérifie le nombre de jours et de mois en français."""
        assert len(WEEKDAYS) == 7
        assert len(MONTHS) == 12
        assert WEEKDAYS[0] == "lundi"
        assert MONTHS[-1] == "décembre"

    def test_only_todo_has_outgoing_transitions(self) -> None:
        """Vérifie que seuls les états `TODO` peuvent évoluer."""
        assert set(ALLOWED_TRANSITIONS) == set(TaskStatus)
        for status, targets in ALLOWED_TRANSITIONS.items():
            if status is TaskStatus.TODO:
                assert targets == set(TaskStatus) - {TaskStatus.TODO}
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
        assert note.log_date == TODAY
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

    def test_generated_identifiers_are_unique(self) -> None:
        """Vérifie que deux entrées n'ont pas le même identifiant."""
        assert Note("A").entry_id != Note("A").entry_id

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
    def test_dispatches_to_subclass(
        self,
        request: pytest.FixtureRequest,
        fixture_name: str,
        expected_cls: type[Entry],
    ) -> None:
        """Vérifie que le bon type est reconstruit selon `entry_type`.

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

    @pytest.mark.parametrize("raw_type", ["inconnu", None, "", "TASK"])
    def test_rejects_unknown_type(
        self, full_note: Note, raw_type: Any
    ) -> None:
        """Vérifie le rejet d'un `entry_type` inconnu ou absent.

        Args:
            full_note: Note de référence servant de base aux données.
            raw_type: Valeur d'`entry_type` non reconnue.
        """
        data = full_note.to_dict()
        data["entry_type"] = raw_type
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_rejects_missing_type(self, full_note: Note) -> None:
        """Vérifie le rejet d'un dictionnaire sans `entry_type`.

        Args:
            full_note: Note de référence servant de base aux données.
        """
        data = full_note.to_dict()
        del data["entry_type"]
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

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
            ("log_date", "15/01/2026"),
            ("log_date", None),
            ("created_at", "hier"),
            ("signifier", "?"),
        ],
    )
    def test_rejects_corrupted_field(
        self, full_note: Note, key: str, value: Any
    ) -> None:
        """Vérifie le rejet d'un champ commun corrompu.

        Args:
            full_note: Note de référence servant de base aux données.
            key: Nom du champ altéré.
            value: Valeur corrompue injectée dans le champ.
        """
        data = full_note.to_dict()
        data[key] = value
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_rejects_empty_identifier(self, full_note: Note) -> None:
        """Vérifie le rejet d'un `entry_id` vide dans les données.

        Args:
            full_note: Note de référence servant de base aux données.
        """
        data = full_note.to_dict()
        data["entry_id"] = ""
        with pytest.raises(PersistenceError):
            Entry.from_dict(data)

    def test_empty_name_raises_empty_name_error(
        self, full_note: Note
    ) -> None:
        """Vérifie qu'un nom vide stocké lève `EmptyNameError`.

        Args:
            full_note: Note de référence servant de base aux données.
        """
        data = full_note.to_dict()
        data["name"] = "   "
        with pytest.raises(EmptyNameError):
            Entry.from_dict(data)

    def test_optional_fields_have_defaults(self) -> None:
        """Vérifie les valeurs par défaut des champs optionnels."""
        data = {
            "entry_type": "note",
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

    def test_to_dict_content(self, full_note: Note) -> None:
        """Vérifie le contenu exact du dictionnaire sérialisé.

        Args:
            full_note: Note construite avec toutes ses options.
        """
        assert full_note.to_dict() == {
            "entry_id": full_note.entry_id,
            "entry_type": "note",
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
        event = Event("Anniversaire")
        assert event.entry_type is EntryType.EVENT
        assert event.symbol == "○"

    def test_defaults(self) -> None:
        """Vérifie les valeurs par défaut d'un événement minimal."""
        event = Event("Anniversaire", log_date=LOG_DATE)
        assert event.event_date == LOG_DATE
        assert event.start_time is None
        assert event.end_time is None
        assert event.location == ""

    def test_event_date_defaults_to_today(self) -> None:
        """Vérifie que `event_date` vaut aujourd'hui sans `log_date`."""
        assert Event("Aujourd'hui").event_date == TODAY

    def test_stores_options(self, full_event: Event) -> None:
        """Vérifie la conservation de la date, des horaires et du lieu.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        assert full_event.event_date == TARGET_DATE
        assert full_event.start_time == time(14, 0)
        assert full_event.end_time == time(15, 30)
        assert full_event.location == "Salle B12"

    def test_accepts_equal_start_and_end(self) -> None:
        """Vérifie qu'un événement ponctuel (début = fin) est accepté."""
        event = Event("Ponctuel", start_time=time(9), end_time=time(9))
        assert event.start_time == event.end_time

    def test_accepts_only_one_bound(self) -> None:
        """Vérifie qu'une seule borne horaire suffit."""
        assert Event("Début", start_time=time(9)).end_time is None
        assert Event("Fin", end_time=time(9)).start_time is None

    def test_rejects_end_before_start(self) -> None:
        """Vérifie le rejet d'une heure de fin antérieure au début."""
        with pytest.raises(InvalidDateError):
            Event("Inversé", start_time=time(15), end_time=time(14))

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"event_date": CREATED_AT},
            {"event_date": "2026-02-01"},
            {"start_time": "14:00"},
            {"end_time": CREATED_AT},
        ],
    )
    def test_rejects_invalid_temporal_values(
        self, kwargs: dict[str, Any]
    ) -> None:
        """Vérifie le rejet d'une date ou d'une heure mal typée.

        Args:
            kwargs: Argument temporel invalide passé au constructeur.
        """
        with pytest.raises(InvalidDateError):
            Event("Erroné", **kwargs)

    def test_to_dict_specific_fields(self, full_event: Event) -> None:
        """Vérifie la sérialisation des champs propres à l'événement.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        data = full_event.to_dict()
        assert data["entry_type"] == "event"
        assert data["event_date"] == "2026-02-01"
        assert data["start_time"] == "14:00:00"
        assert data["end_time"] == "15:30:00"
        assert data["location"] == "Salle B12"

    def test_round_trip_with_times(self, full_event: Event) -> None:
        """Vérifie l'aller-retour complet d'un événement avec horaires.

        Args:
            full_event: Événement construit avec toutes ses options.
        """
        rebuilt = Event.from_dict(full_event.to_dict())
        assert isinstance(rebuilt, Event)
        assert rebuilt.to_dict() == full_event.to_dict()

    def test_round_trip_without_times(self) -> None:
        """Vérifie l'aller-retour complet d'un événement sans horaire."""
        event = Event("Journée", log_date=LOG_DATE)
        data = event.to_dict()
        assert data["start_time"] is None
        assert data["end_time"] is None
        rebuilt = Event.from_dict(data)
        assert rebuilt.start_time is None
        assert rebuilt.end_time is None
        assert rebuilt.to_dict() == data

    def test_from_dict_without_event_date(self) -> None:
        """Vérifie que `event_date` absent reprend `log_date`."""
        data = Event("Ancien", log_date=LOG_DATE).to_dict()
        del data["event_date"]
        assert Event.from_dict(data).event_date == LOG_DATE

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("event_date", "demain"),
            ("start_time", "14h"),
            ("end_time", 1530),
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

    def test_from_dict_rejects_inverted_times(
        self, full_event: Event
    ) -> None:
        """Vérifie que des horaires inversés restent refusés au chargement.

        Args:
            full_event: Événement de référence servant de base aux données.
        """
        data = full_event.to_dict()
        data["start_time"] = "16:00:00"
        with pytest.raises(InvalidDateError):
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
        assert task.due_date is None
        assert task.migrated_to is None
        assert task.completed_at is None

    def test_stores_options(self, full_task: Task) -> None:
        """Vérifie la conservation des options de la tâche.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        assert full_task.due_date == TARGET_DATE
        assert full_task.signifier is Signifier.PRIORITY
        assert full_task.collection == "ING1"

    @pytest.mark.parametrize("status", list(TaskStatus))
    def test_accepts_any_status(self, status: TaskStatus) -> None:
        """Vérifie qu'un statut valide est accepté à la création.

        Args:
            status: Statut passé au constructeur.
        """
        assert Task("Statut", status=status).status is status

    @pytest.mark.parametrize("value", ["todo", None, 0])
    def test_rejects_invalid_status(self, value: Any) -> None:
        """Vérifie le rejet d'un statut hors énumération.

        Args:
            value: Valeur qui n'est pas un membre de `TaskStatus`.
        """
        with pytest.raises(ValueError):
            Task("Erronée", status=value)

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"due_date": CREATED_AT},
            {"due_date": "2026-02-01"},
            {"migrated_to": "2026-02-01"},
            {"completed_at": LOG_DATE},
            {"completed_at": "2026-01-15T10:00:00"},
        ],
    )
    def test_rejects_invalid_temporal_values(
        self, kwargs: dict[str, Any]
    ) -> None:
        """Vérifie le rejet d'échéances ou d'horodatages mal typés.

        Args:
            kwargs: Argument temporel invalide passé au constructeur.
        """
        with pytest.raises(InvalidDateError):
            Task("Erronée", **kwargs)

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


class TestTaskOverdue:
    """Tests de la propriété `Task.is_overdue`."""

    def test_overdue_when_todo_and_past(self) -> None:
        """Vérifie qu'une tâche à faire et échue est en retard."""
        task = Task("Retard", due_date=TODAY - timedelta(days=1))
        assert task.is_overdue is True

    @pytest.mark.parametrize(
        "due_date",
        [None, TODAY, TODAY + timedelta(days=1)],
    )
    def test_not_overdue_when_not_past(self, due_date: date | None) -> None:
        """Vérifie l'absence de retard sans échéance passée.

        Args:
            due_date: Échéance absente, du jour ou future.
        """
        assert Task("À l'heure", due_date=due_date).is_overdue is False

    @pytest.mark.parametrize(
        "status",
        [s for s in TaskStatus if s is not TaskStatus.TODO],
    )
    def test_not_overdue_when_not_todo(self, status: TaskStatus) -> None:
        """Vérifie qu'une tâche close n'est jamais en retard.

        Args:
            status: Statut final de la tâche (tout sauf `TODO`).
        """
        task = Task(
            "Close",
            status=status,
            due_date=TODAY - timedelta(days=10),
        )
        assert task.is_overdue is False


class TestTaskStateMachine:
    """Tests de la machine à états d'une `Task`."""

    def test_complete(self) -> None:
        """Vérifie que `complete` passe en `DONE` et horodate."""
        task = Task("Finir")
        before = datetime.now()
        task.complete()
        after = datetime.now()
        assert task.status is TaskStatus.DONE
        assert task.symbol == "×"
        assert task.completed_at is not None
        assert before <= task.completed_at <= after

    def test_abandon(self) -> None:
        """Vérifie que `abandon` passe en `ABANDONED` sans horodatage."""
        task = Task("Oublier")
        task.abandon()
        assert task.status is TaskStatus.ABANDONED
        assert task.completed_at is None

    @pytest.mark.parametrize(
        ("method", "expected"),
        [
            ("migrate", TaskStatus.MIGRATED),
            ("schedule", TaskStatus.SCHEDULED),
        ],
    )
    def test_source_task_after_move(
        self, full_task: Task, method: str, expected: TaskStatus
    ) -> None:
        """Vérifie l'état de la tâche source après déplacement.

        Args:
            full_task: Tâche source à déplacer.
            method: Nom de la méthode appelée (`migrate` ou `schedule`).
            expected: Statut attendu de la tâche source.
        """
        getattr(full_task, method)(TARGET_DATE)
        assert full_task.status is expected
        assert full_task.migrated_to == TARGET_DATE
        assert full_task.log_date == LOG_DATE

    @pytest.mark.parametrize("method", ["migrate", "schedule"])
    def test_clone_after_move(self, full_task: Task, method: str) -> None:
        """Vérifie la copie retournée par `migrate` et `schedule`.

        Args:
            full_task: Tâche source à déplacer.
            method: Nom de la méthode appelée (`migrate` ou `schedule`).
        """
        clone = getattr(full_task, method)(TARGET_DATE)
        assert isinstance(clone, Task)
        assert clone is not full_task
        assert clone.entry_id != full_task.entry_id
        assert clone.status is TaskStatus.TODO
        assert clone.log_date == TARGET_DATE
        assert clone.name == full_task.name
        assert clone.description == full_task.description
        assert clone.signifier is full_task.signifier
        assert clone.collection == full_task.collection
        assert clone.due_date == full_task.due_date
        assert clone.migrated_to is None
        assert clone.completed_at is None

    def test_clone_can_continue_its_life(self, full_task: Task) -> None:
        """Vérifie que la copie migrée peut elle-même être terminée.

        Args:
            full_task: Tâche source à migrer.
        """
        clone = full_task.migrate(TARGET_DATE)
        clone.complete()
        assert clone.status is TaskStatus.DONE

    @pytest.mark.parametrize("method", ["migrate", "schedule"])
    @pytest.mark.parametrize("target", [CREATED_AT, "2026-02-01", None])
    def test_move_rejects_invalid_target(
        self, full_task: Task, method: str, target: Any
    ) -> None:
        """Vérifie qu'une cible invalide laisse la tâche inchangée.

        Args:
            full_task: Tâche source à déplacer.
            method: Nom de la méthode appelée (`migrate` ou `schedule`).
            target: Date cible invalide.
        """
        with pytest.raises(InvalidDateError):
            getattr(full_task, method)(target)
        assert full_task.status is TaskStatus.TODO
        assert full_task.migrated_to is None

    @pytest.mark.parametrize(
        "status",
        [s for s in TaskStatus if s is not TaskStatus.TODO],
    )
    @pytest.mark.parametrize(
        "action",
        [
            lambda task: task.complete(),
            lambda task: task.abandon(),
            lambda task: task.migrate(TARGET_DATE),
            lambda task: task.schedule(TARGET_DATE),
        ],
        ids=["complete", "abandon", "migrate", "schedule"],
    )
    def test_terminal_states_are_locked(
        self,
        status: TaskStatus,
        action: Callable[[Task], Any],
    ) -> None:
        """Vérifie qu'aucune action n'est possible après un état final.

        Args:
            status: État terminal dans lequel se trouve la tâche.
            action: Action tentée sur la tâche.
        """
        task = _make_terminal_task(status)
        snapshot = task.to_dict()
        with pytest.raises(InvalidStateTransitionError):
            action(task)
        assert task.to_dict() == snapshot

    def test_transition_error_message(self) -> None:
        """Vérifie que le message cite les états source et cible."""
        task = _make_terminal_task(TaskStatus.DONE)
        with pytest.raises(InvalidStateTransitionError, match="done -> "):
            task.abandon()


class TestTaskSerialization:
    """Tests de la sérialisation d'une `Task`."""

    def test_to_dict_specific_fields(self, full_task: Task) -> None:
        """Vérifie la sérialisation des champs propres à la tâche.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        data = full_task.to_dict()
        assert data["entry_type"] == "task"
        assert data["status"] == "todo"
        assert data["due_date"] == "2026-02-01"
        assert data["migrated_to"] is None
        assert data["completed_at"] is None

    def test_round_trip_todo(self, full_task: Task) -> None:
        """Vérifie l'aller-retour complet d'une tâche à faire.

        Args:
            full_task: Tâche construite avec toutes ses options.
        """
        rebuilt = Task.from_dict(full_task.to_dict())
        assert isinstance(rebuilt, Task)
        assert rebuilt.to_dict() == full_task.to_dict()

    def test_round_trip_done(self, full_task: Task) -> None:
        """Vérifie l'aller-retour d'une tâche terminée et horodatée.

        Args:
            full_task: Tâche à terminer puis sérialiser.
        """
        full_task.complete()
        rebuilt = Task.from_dict(full_task.to_dict())
        assert rebuilt.status is TaskStatus.DONE
        assert rebuilt.completed_at == full_task.completed_at
        assert rebuilt.to_dict() == full_task.to_dict()

    def test_round_trip_migrated(self, full_task: Task) -> None:
        """Vérifie l'aller-retour d'une tâche migrée.

        Args:
            full_task: Tâche à migrer puis sérialiser.
        """
        full_task.migrate(TARGET_DATE)
        rebuilt = Entry.from_dict(full_task.to_dict())
        assert isinstance(rebuilt, Task)
        assert rebuilt.status is TaskStatus.MIGRATED
        assert rebuilt.migrated_to == TARGET_DATE

    def test_from_dict_without_status(self, full_task: Task) -> None:
        """Vérifie qu'un statut absent est interprété comme `TODO`.

        Args:
            full_task: Tâche de référence servant de base aux données.
        """
        data = full_task.to_dict()
        del data["status"]
        assert Task.from_dict(data).status is TaskStatus.TODO

    @pytest.mark.parametrize(
        ("key", "value"),
        [
            ("status", "finished"),
            ("status", None),
            ("due_date", "fin du mois"),
            ("migrated_to", 20260201),
            ("completed_at", "hier soir"),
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
