"""bujo : bibliothèque Python de gestion d'un Bullet Journal.

Exemple rapide ::

    from bujo import Journal, format_daily_log

    journal = Journal()
    task = journal.add_task("Faire les courses", "Lait, pain, œufs")
    journal.complete_task(task.entry_id)
    print(format_daily_log(journal.get_daily_log(journal.today)))

Organisation du package :

* :mod:`bujo.models` : entrées (classe abstraite, tâches, événements, notes) ;
* :mod:`bujo.journal` : logs, collections, index et classe Journal ;
* :mod:`bujo.display` : affichage texte avec les symboles du rapid logging ;
* :mod:`bujo.persistence` : sauvegarde JSON et export Markdown ;
* :mod:`bujo.logger` : fichiers de log ;
* :mod:`bujo.exceptions` : exceptions personnalisées.
"""

import logging

from bujo.display import (
    format_collection,
    format_daily_log,
    format_entry,
    format_legend,
    format_monthly_log,
)
from bujo.exceptions import (
    BujoError,
    CollectionError,
    EmptyNameError,
    EntryNotFoundError,
    InvalidDateError,
    InvalidStateTransitionError,
    PersistenceError,
)
from bujo.journal import Collection, DailyLog, FutureLog, Index, Journal, MonthlyLog
from bujo.logger import setup_logger
from bujo.models import Entry, EntryType, Event, Note, Signifier, Task, TaskStatus
from bujo.persistence import (
    export_daily_log_to_markdown,
    export_monthly_log_to_markdown,
    load_journal_from_json,
    save_journal_to_json,
)

#: Version de la bibliothèque.
__version__ = "0.1.0"

__all__ = [
    "BujoError",
    "Collection",
    "CollectionError",
    "DailyLog",
    "EmptyNameError",
    "Entry",
    "EntryNotFoundError",
    "EntryType",
    "Event",
    "FutureLog",
    "Index",
    "InvalidDateError",
    "InvalidStateTransitionError",
    "Journal",
    "MonthlyLog",
    "Note",
    "PersistenceError",
    "Signifier",
    "Task",
    "TaskStatus",
    "export_daily_log_to_markdown",
    "export_monthly_log_to_markdown",
    "format_collection",
    "format_daily_log",
    "format_entry",
    "format_legend",
    "format_monthly_log",
    "load_journal_from_json",
    "save_journal_to_json",
    "setup_logger",
]

# Évite l'avertissement « No handlers could be found » quand l'application
# n'a pas configuré la journalisation (bonne pratique pour une bibliothèque).
logging.getLogger(__name__).addHandler(logging.NullHandler())
