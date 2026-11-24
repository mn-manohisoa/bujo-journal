"""Logs, collections, index et classe `Journal` du Bullet Journal.

Le `Journal` est l'unique propriétaire des entrées (`Journal.entries`).
`DailyLog`, `MonthlyLog` et `FutureLog` sont des vues en lecture seule,
construites à la demande : on ne les modifie jamais directement.

Ce module ne configure pas le logging : il utilise seulement
`logging.getLogger(__name__)`. La configuration est faite dans
`bujo.logger`.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from typing import Any, TypeVar, cast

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
)
