"""Affichage texte du journal avec les symboles du rapid logging.

Les fonctions de ce module ne modifient jamais les données : elles
transforment des entrées et des logs en chaînes de caractères prêtes à
être affichées dans un terminal.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from bujo.models import (
    EVENT_SYMBOL,
    MONTHS,
    NOTE_SYMBOL,
    TASK_SYMBOLS,
    WEEKDAYS,
    Entry,
    Event,
    Signifier,
    Task,
    TaskStatus,
)

if TYPE_CHECKING:
    from datetime import date

    from bujo.journal import Collection, DailyLog, MonthlyLog

INDENT: str = "  "
EMPTY_LINE: str = f"{INDENT}(aucune entrée)"


def _format_day_title(day: date) -> str:
    """Construit le titre d'un jour, par exemple « Lundi 15 janvier 2026 ».

    Args:
        day: Jour à mettre en forme.

    Returns:
        Le nom du jour, le numéro, le mois et l'année, en français.
    """
    weekday = WEEKDAYS[day.weekday()].capitalize()
    return f"{weekday} {day.day} {MONTHS[day.month - 1]} {day.year}"


def _format_entries(entries: list[Entry]) -> list[str]:
    """Met en forme une liste d'entrées, une par ligne et indentée.

    Args:
        entries: Entrées à afficher, dans l'ordre fourni.

    Returns:
        Les lignes indentées, ou une ligne « (aucune entrée) » si la
        liste est vide.
    """
    if not entries:
        return [EMPTY_LINE]
    return [f"{INDENT}{format_entry(entry)}" for entry in entries]


def _format_pending(count: int) -> str:
    """Construit la ligne du nombre de tâches en attente.

    Args:
        count: Nombre de tâches encore à faire.

    Returns:
        La ligne « Tâches en attente : N ».
    """
    return f"Tâches en attente : {count}"


def format_entry(entry: Entry) -> str:
    """Met en forme une entrée sur une ligne : ``[signifiant ]symbole nom``.

    Un événement avec une heure s'affiche ``○ 09:30 nom``. Le nom d'une
    tâche abandonnée est barré : ``• ~~nom~~``.

    Args:
        entry: Tâche, événement ou note à afficher.

    Returns:
        La ligne de rapid logging correspondant à l'entrée.
    """
    parts: list[str] = []
    if entry.signifier is not Signifier.NONE:
        parts.append(entry.signifier.value)
    parts.append(entry.symbol)
    if isinstance(entry, Event) and entry.event_time is not None:
        parts.append(entry.event_time.strftime("%H:%M"))
    name = entry.name
    if isinstance(entry, Task) and entry.status is TaskStatus.ABANDONED:
        name = f"~~{name}~~"
    parts.append(name)
    return " ".join(parts)


def format_daily_log(daily_log: DailyLog) -> str:
    """Met en forme le log d'un jour : titre, entrées, tâches en attente.

    Args:
        daily_log: Vue du jour fournie par le ``Journal``.

    Returns:
        Le texte du Daily Log, une entrée par ligne.
    """
    lines = [_format_day_title(daily_log.log_date)]
    lines.extend(_format_entries(daily_log.entries))
    lines.append(_format_pending(len(daily_log.get_pending_tasks())))
    return "\n".join(lines)


def format_monthly_log(monthly_log: MonthlyLog) -> str:
    """Met en forme le log d'un mois : titre, puis les jours avec entrées.

    Args:
        monthly_log: Vue du mois fournie par le ``Journal``.

    Returns:
        Le texte du Monthly Log : le mois en titre, chaque jour ayant des
        entrées sous forme de bloc, puis le nombre de tâches en attente.
    """
    month_name = MONTHS[monthly_log.month - 1].capitalize()
    lines = [f"{month_name} {monthly_log.year}"]
    daily_logs = monthly_log.get_daily_logs()
    if not daily_logs:
        lines.append(EMPTY_LINE)
    for day, daily_log in daily_logs.items():
        weekday = WEEKDAYS[day.weekday()].capitalize()
        lines.append("")
        lines.append(f"{weekday} {day.day}")
        lines.extend(_format_entries(daily_log.entries))
    lines.append("")
    lines.append(_format_pending(len(monthly_log.get_pending_tasks())))
    return "\n".join(lines)


def format_collection(collection: Collection, entries: list[Entry]) -> str:
    """Met en forme une collection : nom, description éventuelle, entrées.

    Args:
        collection: Collection à afficher.
        entries: Entrées rattachées à cette collection.

    Returns:
        Le texte de la collection, une entrée par ligne.
    """
    lines = [collection.name]
    if collection.description:
        lines.append(collection.description)
    lines.extend(_format_entries(entries))
    return "\n".join(lines)


def format_legend() -> str:
    """Construit le rappel des symboles du rapid logging.

    Returns:
        La légende : un symbole et sa signification par ligne.
    """
    items = [
        (TASK_SYMBOLS[TaskStatus.TODO], "tâche à faire"),
        (TASK_SYMBOLS[TaskStatus.DONE], "tâche terminée"),
        (TASK_SYMBOLS[TaskStatus.MIGRATED], "tâche migrée"),
        (TASK_SYMBOLS[TaskStatus.SCHEDULED], "tâche planifiée"),
        (TASK_SYMBOLS[TaskStatus.ABANDONED], "~~tâche abandonnée~~"),
        (EVENT_SYMBOL, "événement"),
        (NOTE_SYMBOL, "note"),
        (Signifier.PRIORITY.value, "priorité"),
        (Signifier.IDEA.value, "idée"),
    ]
    lines = ["Légende"]
    lines.extend(f"{INDENT}{symbol}  {label}" for symbol, label in items)
    return "\n".join(lines)
