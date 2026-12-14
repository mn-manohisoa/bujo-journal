"""Tests de `bujo.journal`.

Aucun test n'utilise la vraie date du jour : chaque journal reçoit une
horloge qui retourne toujours `TODAY`. Les tests donnent donc le même
résultat quel que soit le jour où on les lance.

Organisation : un bloc par sujet (ajout, lecture, migration, etc.).
Chaque test vérifie une seule idée, et son nom la décrit.
"""

import copy
import json
import logging
from datetime import date, time

import pytest

from bujo.exceptions import (
    CollectionError,
    EmptyNameError,
    EntryNotFoundError,
    InvalidDateError,
    InvalidStateTransitionError,
    PersistenceError,
)
from bujo.journal import (
    Collection,
    DailyLog,
    FutureLog,
    Index,
    Journal,
    MonthlyLog,
)
from bujo.models import EntryType, Event, Note, Signifier, Task, TaskStatus

TODAY = date(2026, 12, 1)


@pytest.fixture
def journal():
    """Fournit un journal vide dont « aujourd'hui » est le 1er décembre 2026."""
    return Journal(clock=lambda: TODAY)


def make_full_journal():
    """Construit un journal contenant un peu de tout (pour la sérialisation)."""
    full = Journal(title="Test", clock=lambda: TODAY)
    full.create_collection("Courses", "Liste")
    full.add_task("pain", collection="Courses", signifier=Signifier.PRIORITY)
    full.add_note("idée", signifier=Signifier.IDEA)
    full.add_event("dîner", date(2026, 12, 4), event_time=time(19, 30))
    to_migrate = full.add_task("migrée")
    full.migrate_task_to_day(to_migrate.entry_id, date(2026, 12, 2))
    done = full.add_task("faite")
    full.complete_task(done.entry_id)
    return full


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


# ======================================================================
# Création du journal et ajout d'entrées
# ======================================================================


def test_new_journal_is_empty(journal):
    """Un journal neuf a un titre par défaut et ne contient rien."""
    assert journal.title == "Mon Bullet Journal"
    assert journal.entries == {}
    assert journal.collections == {}
    assert journal.index.list_all() == []


def test_today_comes_from_the_clock(journal):
    """La date du jour vient de l'horloge fournie, pas de la vraie date."""
    assert journal.today == TODAY


def test_add_task_without_date_uses_clock(journal):
    """Sans date, la tâche est rangée au jour de l'horloge."""
    task = journal.add_task("  Courses ", "Lait", signifier=Signifier.PRIORITY)
    assert isinstance(task, Task)
    assert task.name == "Courses"
    assert task.log_date == TODAY
    assert task.status == TaskStatus.TODO
    assert task.signifier == Signifier.PRIORITY
    assert journal.entries[task.entry_id] is task


def test_add_task_with_date(journal):
    """Une date donnée est respectée."""
    task = journal.add_task("x", log_date=date(2026, 12, 9))
    assert task.log_date == date(2026, 12, 9)


def test_same_name_gives_different_ids(journal):
    """Deux entrées de même nom ont des identifiants différents."""
    first = journal.add_task("doublon")
    second = journal.add_task("doublon")
    assert first.entry_id != second.entry_id
    assert len(journal.entries) == 2


def test_add_event_lives_on_its_date(journal):
    """Un événement est rangé dans le log de sa date."""
    event = journal.add_event("Dentiste", date(2026, 12, 4), event_time=time(9, 30))
    assert isinstance(event, Event)
    assert event.log_date == date(2026, 12, 4)
    assert event.event_date == date(2026, 12, 4)
    assert event.event_time == time(9, 30)


def test_add_note(journal):
    """Une note sans date est rangée au jour de l'horloge."""
    note = journal.add_note("Idée", signifier=Signifier.IDEA)
    assert isinstance(note, Note)
    assert note.log_date == TODAY


def test_add_with_empty_name_is_refused(journal):
    """Un nom vide est refusé pour les trois types, et rien n'est ajouté."""
    with pytest.raises(EmptyNameError):
        journal.add_task("")
    with pytest.raises(EmptyNameError):
        journal.add_note("   ")
    with pytest.raises(EmptyNameError):
        journal.add_event("", TODAY)
    assert journal.entries == {}


def test_add_with_invalid_date_is_refused(journal):
    """Une date invalide est refusée (ici : du texte à la place d'une date)."""
    with pytest.raises(InvalidDateError):
        journal.add_task("x", log_date="2026-12-01")
    with pytest.raises(InvalidDateError):
        journal.add_event("x", "demain")
    with pytest.raises(InvalidDateError):
        journal.add_event("x", TODAY, event_time="9h")
    assert journal.entries == {}


def test_add_in_unknown_collection_is_refused(journal):
    """On ne peut pas ajouter une entrée dans une collection qui n'existe pas."""
    with pytest.raises(CollectionError):
        journal.add_task("x", collection="Fantôme")
    with pytest.raises(CollectionError):
        journal.add_note("x", collection="Fantôme")
    with pytest.raises(CollectionError):
        journal.add_event("x", TODAY, collection="Fantôme")
    assert journal.entries == {}


def test_add_in_existing_collection(journal):
    """Une entrée peut être créée directement dans une collection existante."""
    journal.create_collection("Courses")
    task = journal.add_task("pain", collection="Courses")
    assert task.collection == "Courses"


# ======================================================================
# Lecture
# ======================================================================


def test_get_entry(journal):
    """get_entry retrouve une entrée par son identifiant."""
    task = journal.add_task("x")
    assert journal.get_entry(task.entry_id) is task


def test_get_entry_unknown_id(journal):
    """Un identifiant inconnu lève EntryNotFoundError."""
    with pytest.raises(EntryNotFoundError):
        journal.get_entry("inconnu")


def test_get_pending_tasks_only_todo_sorted_by_date(journal):
    """Seules les tâches TODO sont retournées, dans l'ordre des dates."""
    later = journal.add_task("plus tard", log_date=date(2026, 12, 5))
    first = journal.add_task("d'abord", log_date=date(2026, 12, 2))
    done = journal.add_task("fini")
    journal.complete_task(done.entry_id)
    journal.add_note("une note")
    journal.add_event("un événement", TODAY)
    assert journal.get_pending_tasks() == [first, later]


def test_get_pending_tasks_for_one_day(journal):
    """Avec une date, on ne garde que les tâches de ce jour."""
    today_task = journal.add_task("aujourd'hui")
    journal.add_task("demain", log_date=date(2026, 12, 2))
    assert journal.get_pending_tasks(TODAY) == [today_task]


def test_get_pending_tasks_invalid_day(journal):
    """Un jour invalide est refusé."""
    with pytest.raises(InvalidDateError):
        journal.get_pending_tasks("hier")


def test_find_by_name_ignores_case(journal):
    """find_by_name ignore les majuscules et les espaces autour du nom."""
    task = journal.add_task("Courses")
    note = journal.add_note("courses")
    journal.add_task("Courses du soir")
    assert journal.find_by_name("  COURSES ") == [task, note]
    assert journal.find_by_name("absent") == []


# ======================================================================
# Cycle de vie et suppression
# ======================================================================


def test_complete_task(journal):
    """complete_task passe la tâche à DONE."""
    task = journal.add_task("x")
    assert journal.complete_task(task.entry_id) is task
    assert task.status == TaskStatus.DONE


def test_abandon_task(journal):
    """abandon_task passe la tâche à ABANDONED."""
    task = journal.add_task("x")
    assert journal.abandon_task(task.entry_id) is task
    assert task.status == TaskStatus.ABANDONED


def test_final_states_cannot_change(journal):
    """Une tâche terminée ne peut ni être terminée à nouveau ni abandonnée."""
    task = journal.add_task("x")
    journal.complete_task(task.entry_id)
    with pytest.raises(InvalidStateTransitionError):
        journal.complete_task(task.entry_id)
    with pytest.raises(InvalidStateTransitionError):
        journal.abandon_task(task.entry_id)


def test_task_actions_refused_on_note_and_event(journal):
    """Terminer ou abandonner une note ou un événement est interdit."""
    note = journal.add_note("n")
    event = journal.add_event("e", TODAY)
    for entry in (note, event):
        with pytest.raises(InvalidStateTransitionError):
            journal.complete_task(entry.entry_id)
        with pytest.raises(InvalidStateTransitionError):
            journal.abandon_task(entry.entry_id)


def test_unknown_id_in_lifecycle_methods(journal):
    """Terminer, abandonner ou supprimer un identifiant inconnu est une erreur."""
    with pytest.raises(EntryNotFoundError):
        journal.complete_task("inconnu")
    with pytest.raises(EntryNotFoundError):
        journal.abandon_task("inconnu")
    with pytest.raises(EntryNotFoundError):
        journal.delete_entry("inconnu")


def test_delete_entry(journal):
    """Après suppression, l'entrée n'existe plus."""
    task = journal.add_task("x")
    journal.delete_entry(task.entry_id)
    assert task.entry_id not in journal.entries
    with pytest.raises(EntryNotFoundError):
        journal.get_entry(task.entry_id)


def test_delete_copy_clears_link_of_original(journal):
    """Supprimer la copie migrée remet migrated_to de l'original à None."""
    original = journal.add_task("x")
    copy_ = journal.migrate_task_to_day(original.entry_id, date(2026, 12, 2))
    journal.delete_entry(copy_.entry_id)
    assert original.migrated_to is None


def test_delete_original_clears_link_of_copy(journal):
    """Supprimer l'original remet migrated_from de la copie à None."""
    original = journal.add_task("x")
    copy_ = journal.migrate_task_to_day(original.entry_id, date(2026, 12, 2))
    journal.delete_entry(original.entry_id)
    assert copy_.migrated_from is None


# ======================================================================
# Modification d'une entrée
# ======================================================================


def test_update_entry_changes_name_description_and_signifier(journal):
    """update_entry remplace le nom, la description et le signifiant."""
    task = journal.add_task("ancien", "vieux détail")
    result = journal.update_entry(
        task.entry_id, "  nouveau  ", "nouveau détail", Signifier.PRIORITY
    )
    assert result is task
    assert task.name == "nouveau"  # espaces retirés
    assert task.description == "nouveau détail"
    assert task.signifier == Signifier.PRIORITY


def test_update_entry_can_clear_description_and_signifier(journal):
    """Une description vide et Signifier.NONE effacent les anciennes valeurs."""
    task = journal.add_task("x", "détail", signifier=Signifier.IDEA)
    journal.update_entry(task.entry_id, "x")
    assert task.description == ""
    assert task.signifier == Signifier.NONE


def test_update_entry_keeps_the_other_fields(journal):
    """L'identifiant, la date, la collection et l'état ne changent pas."""
    journal.create_collection("Pro")
    task = journal.add_task("x", log_date=date(2026, 12, 3), collection="Pro")
    journal.complete_task(task.entry_id)
    entry_id = task.entry_id
    journal.update_entry(entry_id, "renommée")
    assert task.entry_id == entry_id
    assert journal.entries[entry_id] is task
    assert task.log_date == date(2026, 12, 3)
    assert task.collection == "Pro"
    assert task.status == TaskStatus.DONE


def test_update_note(journal):
    """Une note se modifie comme une tâche."""
    note = journal.add_note("idée", "a")
    journal.update_entry(note.entry_id, "meilleure idée", "b", Signifier.IDEA)
    assert (note.name, note.description) == ("meilleure idée", "b")
    assert note.signifier == Signifier.IDEA


def test_update_event_time(journal):
    """L'heure d'un événement peut être changée puis retirée."""
    event = journal.add_event("Dentiste", TODAY, event_time=time(9, 30))
    journal.update_entry(event.entry_id, "Dentiste", event_time=time(14, 0))
    assert event.event_time == time(14, 0)
    journal.update_entry(event.entry_id, "Dentiste")  # sans heure
    assert event.event_time is None


def test_update_entry_unknown_id(journal):
    """Un identifiant inconnu lève EntryNotFoundError."""
    with pytest.raises(EntryNotFoundError):
        journal.update_entry("inconnu", "x")


def test_update_entry_empty_name_changes_nothing(journal):
    """Un nom vide est refusé et l'entrée reste intacte."""
    task = journal.add_task("x", "détail", signifier=Signifier.IDEA)
    for bad in ("", "   "):
        with pytest.raises(EmptyNameError):
            journal.update_entry(task.entry_id, bad, "autre", Signifier.PRIORITY)
    assert task.name == "x"
    assert task.description == "détail"
    assert task.signifier == Signifier.IDEA


def test_update_entry_invalid_signifier_changes_nothing(journal):
    """Un signifiant invalide est refusé et l'entrée reste intacte."""
    task = journal.add_task("x", "détail")
    with pytest.raises(ValueError):
        journal.update_entry(task.entry_id, "autre nom", "autre", "*")
    assert task.name == "x"
    assert task.description == "détail"


def test_update_event_invalid_time_changes_nothing(journal):
    """Une heure invalide est refusée et l'événement reste intact."""
    event = journal.add_event("e", TODAY, event_time=time(9, 0))
    with pytest.raises(InvalidDateError):
        journal.update_entry(event.entry_id, "autre nom", event_time="9h")
    assert event.name == "e"
    assert event.event_time == time(9, 0)


def test_update_time_is_refused_on_task_and_note(journal):
    """Seul un événement peut avoir une heure."""
    task = journal.add_task("t")
    note = journal.add_note("n")
    for entry in (task, note):
        with pytest.raises(InvalidDateError):
            journal.update_entry(entry.entry_id, "x", event_time=time(9, 0))
        assert entry.name in ("t", "n")  # pas renommée


def test_update_entry_is_logged(journal, caplog):
    """Une modification réussie écrit un INFO, un échec écrit un ERROR."""
    task = journal.add_task("x")
    with caplog.at_level(logging.INFO, logger="bujo.journal"):
        journal.update_entry(task.entry_id, "y")
        with pytest.raises(EmptyNameError):
            journal.update_entry(task.entry_id, " ")
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.INFO, logging.ERROR]


# ======================================================================
# Migration
# ======================================================================


def test_migrate_to_day_creates_linked_copy(journal):
    """Migrer crée une nouvelle tâche liée à l'ancienne."""
    journal.create_collection("Pro")
    original = journal.add_task(
        "Rapport", "Section 2", signifier=Signifier.PRIORITY, collection="Pro"
    )
    new = journal.migrate_task_to_day(original.entry_id, date(2026, 12, 3))

    assert original.status == TaskStatus.MIGRATED
    assert new.status == TaskStatus.TODO
    assert new.entry_id != original.entry_id
    assert new.log_date == date(2026, 12, 3)
    assert new.name == "Rapport"
    assert new.description == "Section 2"
    assert new.signifier == Signifier.PRIORITY
    assert new.collection == "Pro"
    assert original.migrated_to == new.entry_id
    assert new.migrated_from == original.entry_id
    assert journal.entries[new.entry_id] is new


def test_migrate_to_day_needs_a_later_date(journal):
    """La date cible doit être strictement après celle de la tâche."""
    task = journal.add_task("x")
    with pytest.raises(InvalidDateError):
        journal.migrate_task_to_day(task.entry_id, date(2026, 12, 1))  # même jour
    with pytest.raises(InvalidDateError):
        journal.migrate_task_to_day(task.entry_id, date(2026, 11, 30))  # avant
    # La tâche n'a pas bougé et aucune copie n'a été créée.
    assert task.status == TaskStatus.TODO
    assert len(journal.entries) == 1


def test_migrate_to_day_with_wrong_type(journal):
    """Une date cible qui n'est pas une date est refusée."""
    task = journal.add_task("x")
    with pytest.raises(InvalidDateError):
        journal.migrate_task_to_day(task.entry_id, "demain")


def test_migrate_to_month(journal):
    """Migrer vers un mois date la copie du 1er de ce mois."""
    task = journal.add_task("x")
    new = journal.migrate_task_to_month(task.entry_id, 2027, 3)
    assert new.log_date == date(2027, 3, 1)
    assert task.status == TaskStatus.MIGRATED


def test_migrate_to_month_invalid(journal):
    """Le mois doit être valide et après le mois de la tâche."""
    task = journal.add_task("x")
    for year, month in [(2026, 12), (2026, 11), (2026, 13), (2026, 0)]:
        with pytest.raises(InvalidDateError):
            journal.migrate_task_to_month(task.entry_id, year, month)
    assert task.status == TaskStatus.TODO


def test_schedule_to_future(journal):
    """Planifier crée une copie au 1er du mois futur."""
    task = journal.add_task("x")
    new = journal.schedule_task_to_future(task.entry_id, 2027, 1)
    assert task.status == TaskStatus.SCHEDULED
    assert new.log_date == date(2027, 1, 1)
    assert task.migrated_to == new.entry_id
    assert new.migrated_from == task.entry_id


def test_schedule_to_future_invalid(journal):
    """Le mois cible doit être valide et après le mois courant."""
    task = journal.add_task("x")
    for year, month in [(2026, 12), (2026, 1), (2027, 14)]:
        with pytest.raises(InvalidDateError):
            journal.schedule_task_to_future(task.entry_id, year, month)
    assert task.status == TaskStatus.TODO


def test_migrate_note_or_event_is_refused(journal):
    """On ne peut migrer ni une note ni un événement."""
    note = journal.add_note("n")
    event = journal.add_event("e", TODAY)
    for entry in (note, event):
        with pytest.raises(InvalidStateTransitionError):
            journal.migrate_task_to_day(entry.entry_id, date(2026, 12, 5))
        with pytest.raises(InvalidStateTransitionError):
            journal.migrate_task_to_month(entry.entry_id, 2027, 1)
        with pytest.raises(InvalidStateTransitionError):
            journal.schedule_task_to_future(entry.entry_id, 2027, 1)


def test_migrate_task_that_is_not_todo_is_refused(journal):
    """On ne migre ni une tâche terminée, ni une tâche déjà migrée."""
    done = journal.add_task("fait")
    journal.complete_task(done.entry_id)
    with pytest.raises(InvalidStateTransitionError):
        journal.migrate_task_to_day(done.entry_id, date(2026, 12, 5))

    already = journal.add_task("déjà migrée")
    journal.migrate_task_to_day(already.entry_id, date(2026, 12, 5))
    with pytest.raises(InvalidStateTransitionError):
        journal.migrate_task_to_day(already.entry_id, date(2026, 12, 6))


def test_migrate_unknown_id(journal):
    """Migrer un identifiant inconnu lève EntryNotFoundError."""
    with pytest.raises(EntryNotFoundError):
        journal.migrate_task_to_day("inconnu", date(2026, 12, 5))


def test_migrate_day_default_target_is_tomorrow(journal):
    """migrate_day migre les tâches TODO du jour vers le lendemain."""
    a = journal.add_task("a")
    b = journal.add_task("b")
    done = journal.add_task("fait")
    journal.complete_task(done.entry_id)
    other_day = journal.add_task("autre jour", log_date=date(2026, 12, 8))

    new_tasks = journal.migrate_day(TODAY)

    assert len(new_tasks) == 2
    assert {task.name for task in new_tasks} == {"a", "b"}
    for task in new_tasks:
        assert task.log_date == date(2026, 12, 2)
    assert a.status == TaskStatus.MIGRATED
    assert b.status == TaskStatus.MIGRATED
    assert done.status == TaskStatus.DONE  # pas touchée
    assert other_day.status == TaskStatus.TODO  # pas touchée


def test_migrate_day_with_explicit_target(journal):
    """On peut choisir la date cible."""
    journal.add_task("a")
    new_tasks = journal.migrate_day(TODAY, date(2026, 12, 10))
    assert len(new_tasks) == 1
    assert new_tasks[0].log_date == date(2026, 12, 10)


def test_migrate_day_without_tasks(journal):
    """Un jour sans tâche à migrer retourne une liste vide."""
    assert journal.migrate_day(TODAY) == []


def test_migrate_day_target_must_be_later(journal):
    """La cible doit suivre la source, même s'il n'y a aucune tâche."""
    with pytest.raises(InvalidDateError):
        journal.migrate_day(TODAY, date(2026, 12, 1))
    with pytest.raises(InvalidDateError):
        journal.migrate_day(TODAY, date(2026, 11, 1))


def test_migrate_month_goes_to_first_of_next_month(journal):
    """migrate_month envoie les tâches TODO au 1er du mois suivant."""
    in_month = journal.add_task("décembre", log_date=date(2026, 12, 20))
    journal.add_task("janvier", log_date=date(2027, 1, 3))
    done = journal.add_task("fait")
    journal.complete_task(done.entry_id)

    new_tasks = journal.migrate_month(2026, 12)

    assert [task.name for task in new_tasks] == ["décembre"]
    assert new_tasks[0].log_date == date(2027, 1, 1)  # décembre -> janvier suivant
    assert in_month.status == TaskStatus.MIGRATED


def test_migrate_month_in_the_middle_of_the_year(journal):
    """Hors décembre, le mois suivant reste dans la même année."""
    journal.add_task("déc", log_date=date(2026, 12, 3))
    assert journal.migrate_month(2026, 3) == []  # rien en mars
    journal.add_task("mars", log_date=date(2026, 3, 3))
    new_tasks = journal.migrate_month(2026, 3)
    assert new_tasks[0].log_date == date(2026, 4, 1)


def test_migrate_month_invalid_month(journal):
    """Un mois invalide est refusé."""
    with pytest.raises(InvalidDateError):
        journal.migrate_month(2026, 0)
    with pytest.raises(InvalidDateError):
        journal.migrate_month(2026, 13)


# ======================================================================
# Vues construites par le journal
# ======================================================================


def test_get_daily_log(journal):
    """Le DailyLog contient les entrées du jour, événements compris."""
    task = journal.add_task("t")
    event = journal.add_event("e", TODAY)
    journal.add_task("demain", log_date=date(2026, 12, 2))
    log = journal.get_daily_log(TODAY)
    assert log.log_date == TODAY
    assert len(log.entries) == 2
    assert task in log.entries
    assert event in log.entries


def test_get_daily_log_of_empty_day(journal):
    """Un jour sans entrée donne un log vide."""
    assert journal.get_daily_log(date(2030, 1, 1)).entries == []


def test_get_daily_log_invalid_date(journal):
    """Une date invalide est refusée."""
    with pytest.raises(InvalidDateError):
        journal.get_daily_log("lundi")


def test_get_monthly_log(journal):
    """Le MonthlyLog ne contient que les entrées du mois demandé."""
    first = journal.add_task("a", log_date=date(2026, 12, 3))
    second = journal.add_note("b", log_date=date(2026, 12, 25))
    journal.add_task("janvier", log_date=date(2027, 1, 3))
    log = journal.get_monthly_log(2026, 12)
    assert log.year == 2026
    assert log.month == 12
    assert log.entries == [first, second]
    assert journal.get_monthly_log(2020, 1).entries == []


def test_get_monthly_log_invalid_month(journal):
    """Un mois invalide est refusé."""
    with pytest.raises(InvalidDateError):
        journal.get_monthly_log(2026, 0)
    with pytest.raises(InvalidDateError):
        journal.get_monthly_log(2026, 13)


def test_get_future_log(journal):
    """Le FutureLog regroupe les entrées des mois après le mois courant."""
    journal.add_task("mois courant", log_date=date(2026, 12, 31))
    journal.add_task("passé", log_date=date(2026, 11, 30))
    february = journal.add_note("février", log_date=date(2027, 2, 14))
    january_event = journal.add_event("conférence", date(2027, 1, 10))
    to_plan = journal.add_task("à planifier")
    planned = journal.schedule_task_to_future(to_plan.entry_id, 2027, 1)

    log = journal.get_future_log()

    assert log.get_months() == [(2027, 1), (2027, 2)]
    assert log.get_entries_for_month(2027, 1) == [planned, january_event]
    assert log.get_entries_for_month(2027, 2) == [february]


def test_get_future_log_empty(journal):
    """Sans entrée future, le FutureLog est vide."""
    journal.add_task("x")
    assert journal.get_future_log().get_months() == []


# ======================================================================
# Collections
# ======================================================================


def test_create_collection_registers_it_in_the_index(journal):
    """Une collection créée est aussi inscrite dans l'index."""
    collection = journal.create_collection(" Lectures ", "Livres")
    assert collection.name == "Lectures"
    assert collection.description == "Livres"
    assert journal.collections["Lectures"] is collection
    assert journal.index.references == {"Lectures": "collection"}


def test_create_collection_twice_is_refused(journal):
    """Créer deux fois la même collection est refusé."""
    journal.create_collection("Lectures")
    with pytest.raises(CollectionError):
        journal.create_collection("Lectures")


def test_create_collection_empty_name(journal):
    """Un nom de collection vide est refusé."""
    with pytest.raises(EmptyNameError):
        journal.create_collection(" ")


def test_add_list_and_remove_from_collection(journal):
    """On peut ajouter, lister et retirer des entrées d'une collection."""
    journal.create_collection("Courses")
    task = journal.add_task("pain")
    note = journal.add_note("rayon bio", log_date=date(2026, 12, 2))
    journal.add_task("hors collection")

    journal.add_to_collection(note.entry_id, "Courses")
    journal.add_to_collection(task.entry_id, "Courses")
    assert task.collection == "Courses"
    assert journal.get_collection_entries("Courses") == [task, note]

    journal.remove_from_collection(task.entry_id)
    assert task.collection is None
    assert journal.get_collection_entries("Courses") == [note]
    journal.remove_from_collection(task.entry_id)  # déjà retirée : pas d'erreur


def test_entry_is_in_one_collection_at_most(journal):
    """Ajouter une entrée à une autre collection la déplace."""
    journal.create_collection("A")
    journal.create_collection("B")
    task = journal.add_task("x")
    journal.add_to_collection(task.entry_id, "A")
    journal.add_to_collection(task.entry_id, "B")
    assert journal.get_collection_entries("A") == []
    assert journal.get_collection_entries("B") == [task]


def test_collection_errors(journal):
    """Collection ou entrée inconnue : erreurs prévues."""
    task = journal.add_task("x")
    with pytest.raises(CollectionError):
        journal.add_to_collection(task.entry_id, "Fantôme")
    with pytest.raises(EntryNotFoundError):
        journal.add_to_collection("inconnu", "Fantôme")
    with pytest.raises(EntryNotFoundError):
        journal.remove_from_collection("inconnu")
    with pytest.raises(CollectionError):
        journal.get_collection_entries("Fantôme")
    with pytest.raises(CollectionError):
        journal.delete_collection("Fantôme")


def test_delete_collection_keeps_its_entries(journal):
    """Supprimer une collection conserve ses entrées."""
    journal.create_collection("Courses")
    task = journal.add_task("pain", collection="Courses")
    journal.delete_collection("Courses")
    assert "Courses" not in journal.collections
    assert journal.index.references == {}
    assert task.entry_id in journal.entries
    assert task.collection is None


def test_migrated_copy_stays_in_the_collection(journal):
    """La copie migrée reste dans la collection de l'original."""
    journal.create_collection("Pro")
    task = journal.add_task("x", collection="Pro")
    new = journal.migrate_task_to_day(task.entry_id, date(2026, 12, 2))
    assert journal.get_collection_entries("Pro") == [task, new]


# ======================================================================
# Recherche
# ======================================================================


@pytest.fixture
def searchable(journal):
    """Journal contenant cinq entrées variées pour tester la recherche."""
    journal.add_task("Acheter du pain", "boulangerie", log_date=date(2026, 12, 2))
    journal.add_task("Payer le loyer", signifier=Signifier.PRIORITY)
    done = journal.add_task("Appeler Paul", log_date=date(2026, 12, 3))
    journal.complete_task(done.entry_id)
    journal.add_note(
        "Idée de PAIN maison", signifier=Signifier.IDEA, log_date=date(2026, 12, 5)
    )
    journal.add_event("Dîner", date(2026, 12, 4), "chez Paul")
    return journal


def names(entries):
    """Retourne la liste des noms d'une liste d'entrées (pour comparer)."""
    return [entry.name for entry in entries]


def test_search_without_filter_returns_everything_sorted(searchable):
    """Sans filtre, tout est retourné, trié par date."""
    results = searchable.search()
    assert len(results) == 5
    dates = [entry.log_date for entry in results]
    assert dates == sorted(dates)


def test_search_query_ignores_case_and_looks_in_description(searchable):
    """La requête cherche dans le nom et la description, sans la casse."""
    assert set(names(searchable.search(query="pain"))) == {
        "Acheter du pain",
        "Idée de PAIN maison",
    }
    assert set(names(searchable.search(query="PAUL"))) == {"Appeler Paul", "Dîner"}
    assert searchable.search(query="introuvable") == []


def test_search_blank_query_is_not_a_filter(searchable):
    """Une requête faite d'espaces ne filtre rien."""
    assert len(searchable.search(query="  ")) == 5


def test_search_by_type(searchable):
    """Filtre par type d'entrée."""
    assert len(searchable.search(entry_type=EntryType.TASK)) == 3
    assert len(searchable.search(entry_type=EntryType.EVENT)) == 1


def test_search_by_status_only_returns_tasks(searchable):
    """Le filtre d'état exclut les notes et les événements."""
    todo = searchable.search(status=TaskStatus.TODO)
    assert set(names(todo)) == {"Acheter du pain", "Payer le loyer"}
    assert names(searchable.search(status=TaskStatus.DONE)) == ["Appeler Paul"]


def test_search_by_signifier(searchable):
    """Filtre par signifiant."""
    results = searchable.search(signifier=Signifier.PRIORITY)
    assert names(results) == ["Payer le loyer"]


def test_search_date_range_includes_both_ends(searchable):
    """Les deux bornes de dates sont incluses."""
    results = searchable.search(
        start_date=date(2026, 12, 2), end_date=date(2026, 12, 4)
    )
    assert set(names(results)) == {"Acheter du pain", "Appeler Paul", "Dîner"}
    assert len(searchable.search(start_date=date(2026, 12, 5))) == 1
    assert len(searchable.search(end_date=date(2026, 12, 1))) == 1


def test_search_filters_are_combined_with_and(searchable):
    """Les filtres se combinent : l'entrée doit tous les respecter."""
    results = searchable.search(
        query="pain", entry_type=EntryType.TASK, status=TaskStatus.TODO
    )
    assert names(results) == ["Acheter du pain"]
    assert searchable.search(query="pain", signifier=Signifier.PRIORITY) == []


def test_search_invalid_dates(searchable):
    """Dates invalides, ou début situé après la fin."""
    with pytest.raises(InvalidDateError):
        searchable.search(start_date="hier")
    with pytest.raises(InvalidDateError):
        searchable.search(end_date="demain")
    with pytest.raises(InvalidDateError):
        searchable.search(start_date=date(2026, 12, 9), end_date=date(2026, 12, 1))


# ======================================================================
# Sérialisation
# ======================================================================


def test_to_dict_follows_the_contract_format():
    """Le dictionnaire a les clés prévues par le contrat."""
    data = make_full_journal().to_dict()
    assert set(data) == {"version", "title", "entries", "collections", "index"}
    assert data["version"] == 1
    assert data["collections"] == [{"name": "Courses", "description": "Liste"}]
    assert data["index"] == {"Courses": "collection"}
    types = {entry["type"] for entry in data["entries"]}
    assert types == {"task", "note", "event"}


def test_roundtrip_through_json():
    """Journal -> dict -> texte JSON -> dict -> journal : rien ne se perd."""
    original = make_full_journal()
    text = json.dumps(original.to_dict())
    loaded = Journal.from_dict(json.loads(text), clock=lambda: TODAY)

    assert loaded.title == "Test"
    assert loaded.today == TODAY
    assert set(loaded.entries) == set(original.entries)
    for entry_id, entry in original.entries.items():
        assert loaded.entries[entry_id].to_dict() == entry.to_dict()
    assert loaded.collections["Courses"].description == "Liste"
    assert loaded.index.references == original.index.references


def test_roundtrip_of_empty_journal():
    """Un journal vide se sérialise et se recharge."""
    loaded = Journal.from_dict(Journal().to_dict())
    assert loaded.entries == {}


def test_from_dict_rejects_non_dict():
    """Des données qui ne sont pas un dictionnaire sont refusées."""
    for bad in (None, [], "texte", 3):
        with pytest.raises(PersistenceError):
            Journal.from_dict(bad)


def test_from_dict_rejects_missing_key():
    """Chaque clé obligatoire manquante provoque une erreur."""
    for key in ("version", "title", "entries", "collections", "index"):
        data = make_full_journal().to_dict()
        del data[key]
        with pytest.raises(PersistenceError):
            Journal.from_dict(data)


def test_from_dict_rejects_wrong_values():
    """Version inconnue ou valeurs du mauvais type : refusées."""
    bad_values = [
        ("version", 99),
        ("title", 12),
        ("entries", {}),
        ("collections", "x"),
        ("index", []),
    ]
    for key, value in bad_values:
        data = make_full_journal().to_dict()
        data[key] = value
        with pytest.raises(PersistenceError):
            Journal.from_dict(data)


def test_from_dict_rejects_unknown_entry_type():
    """Une entrée d'un type inconnu est refusée."""
    data = make_full_journal().to_dict()
    data["entries"].append({"type": "banane"})
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_entry_that_is_not_an_object():
    """Une entrée qui n'est pas un objet est refusée."""
    data = make_full_journal().to_dict()
    data["entries"].append("pas un objet")
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_empty_name_in_file():
    """Un nom vide dans le fichier donne une PersistenceError."""
    data = make_full_journal().to_dict()
    data["entries"][0]["name"] = ""
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_bad_date_in_file():
    """Une date illisible dans le fichier donne une PersistenceError."""
    data = make_full_journal().to_dict()
    data["entries"][0]["log_date"] = "pas une date"
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_duplicate_entry_id():
    """Deux entrées avec le même identifiant sont refusées."""
    data = make_full_journal().to_dict()
    data["entries"].append(copy.deepcopy(data["entries"][0]))
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_bad_collections():
    """Collection invalide, au nom vide ou en double : refusée."""
    bad_lists = [
        [{"description": "pas de nom"}],
        ["pas un objet"],
        [{"name": " "}],
        [{"name": "A"}, {"name": "A"}],
    ]
    for bad in bad_lists:
        data = make_full_journal().to_dict()
        data["entries"] = []
        data["collections"] = bad
        with pytest.raises(PersistenceError):
            Journal.from_dict(data)


def test_from_dict_rejects_entry_with_unknown_collection():
    """Une entrée qui référence une collection absente est refusée."""
    data = make_full_journal().to_dict()
    data["collections"] = []
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


def test_from_dict_rejects_bad_index():
    """Une référence d'index invalide est refusée."""
    data = make_full_journal().to_dict()
    data["index"] = {"Courses": 3}
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)
    data["index"] = {" ": "collection"}
    with pytest.raises(PersistenceError):
        Journal.from_dict(data)


# ======================================================================
# Journalisation (logging)
# ======================================================================
# `caplog` est une fixture de pytest qui enregistre les messages de log
# pendant le test, ce qui permet de les compter.


def test_successful_actions_are_logged_as_info(journal, caplog):
    """Chaque action réussie écrit une ligne INFO."""
    with caplog.at_level(logging.INFO, logger="bujo.journal"):
        task = journal.add_task("x")
        journal.complete_task(task.entry_id)
        journal.delete_entry(task.entry_id)
    info_lines = [r for r in caplog.records if r.levelno == logging.INFO]
    assert len(info_lines) == 3


def test_each_failure_is_logged_once_as_error(journal, caplog):
    """Chaque échec écrit une seule ligne ERROR, puis l'erreur est levée."""
    with caplog.at_level(logging.INFO, logger="bujo.journal"):
        with pytest.raises(EntryNotFoundError):
            journal.complete_task("inconnu")
        with pytest.raises(EmptyNameError):
            journal.add_task("")
    error_lines = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(error_lines) == 2


def test_unreadable_journal_is_logged_as_error(caplog):
    """Un journal illisible écrit une ligne ERROR."""
    with caplog.at_level(logging.INFO, logger="bujo.journal"):
        with pytest.raises(PersistenceError):
            Journal.from_dict({})
        data = Journal().to_dict()
        data["collections"] = [{"name": " "}]
        with pytest.raises(PersistenceError):
            Journal.from_dict(data)
    error_lines = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(error_lines) == 2
