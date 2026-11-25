"""Sauvegarde et rechargement du journal en JSON, et export en Markdown.

Sécurité : le format est du JSON pur (jamais ``pickle``, qui peut exécuter
du code au chargement). Les données lues sont validées, la taille du fichier
est limitée, et l'écriture est atomique : un fichier temporaire est écrit
puis renommé, pour ne jamais laisser un journal à moitié écrit.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Callable
import logging
from datetime import date
from pathlib import Path
from typing import Any

from bujo.exceptions import PersistenceError
from bujo.journal import Journal, DailyLog, MonthlyLog
from bujo.models import MONTHS, WEEKDAYS, Entry, Event, Signifier, Task, TaskStatus


logger = logging.getLogger(__name__)
PathLike = str | os.Pathlike

# Taille maximale acceptée pour un fichier de sauvegarde (10 Mo)
MAX_FILE_SIZE = 10 * 1024 * 1024    # 1 ko = 1024 octets, 1 Mo = 1024 ko


def save_journal_to_json(journal: Journal, filepath: PathLike) -> None:
    """Sauvegarde le journal dans un fichier JSON (UTF-8, indenté).

    Args:
        journal: Le journal à sauvegarder.
        filepath: Le chemin du fichier de sauvegarde.

    Raises:
        PersistenceError: si le fichier ne peut pas être créé ou écrit.
    """
    path = Path(filepath)
    data = journal.to_dict()  # Convertir le journal en dictionnaire
    tmp_path: Path | None = None

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as handle:
            tmp_path = Path(handle.name)
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError) as exc:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        logger.error("Sauvegarde impossible dans %s : %s", path, exc)
        raise PersistenceError(f"Impossible d'écrire {path} : {exc}") from exc
    logger.info("Journal sauvegardé dans %s (%d entrée(s))", path, len(journal.entries))


def _markdown_line(entry: Entry) -> str:
    """Retourne l'entrée sous forme d'élément de liste Markdown.

    Args:
        entry: L'entrée du journal à convertir.

    Returns:
        Une chaîne de caractères représentant l'entrée en Markdown.
    """
    parts: list[str] = []
    if entry.signifier is not Signifier.NONE:
        sign = entry.signifier.value
        parts.append("\\" + sign if sign == "*" else sign)
    parts.append(entry.symbol)

    if isinstance(entry, Event) and entry.event_time is not None:
        parts.append(entry.event_time.strftime("%H:%M"))
    if isinstance(entry, Task) and entry.status is TaskStatus.ABANDONED:
        parts.append(f"~~{entry.name}~~")
    else:
        parts.append(entry.name)

    line = "- " + " ".join(parts)
    if entry.description:
        line += f"  \n  _{entry.description}_"
    return line


def _write_markdown(text: str, filepath: PathLike) -> str:
    """Écrit le texte dans un fichier Markdown.

    Args:
        text: Le texte à écrire.
        filepath: Le chemin du fichier Markdown.

    Raises:
        PersistenceError: si le fichier ne peut pas être créé ou écrit.

    Returns:
        Le chemin du fichier Markdown créé.
    """
    path = Path(filepath)

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        logger.error("Éxport Markdown impossible dans %s : %s", path, exc)
        raise PersistenceError(f"Impossible d'écrire {path} : {exc}") from exc
    logger.info("Journal exporté en Markdown dans %s", path)
    return text


def export_daily_log_to_markdown(daily_log: DailyLog, filepath: PathLike) -> str:
    """Exporte un log quotidien en Markdown, écrit le fichier et retourne le texte.

    Args:
        daily_log: Le log quotidien à exporter.
        filepath: Le chemin du fichier Markdown.

    Raises:
        PersistenceError: si le fichier ne peut pas être créé ou écrit.

    Returns:
        Le texte du log quotidien exporté en Markdown.
    """
    day = daily_log.log_date
    lines = [f"# Daily Log : {WEEKDAYS[day.weekday()]} {day.isoformat()}", ""]
    if daily_log.entries:
        lines.extend(_markdown_line(entry) for entry in daily_log.entries)
    else:
        lines.append("_Aucune entrée._")
    return _write_markdown("\n".join(lines) + "\n", filepath)


def export_monthly_log_to_markdown(monthly_log: MonthlyLog, filepath: PathLike) -> str:
    """Exporte un log mensuel en Markdown, écrit le fichier et retourne le texte.

    Args:
        monthly_log: Le log mensuel à exporter.
        filepath: Le chemin du fichier Markdown.

    Raises:
        PersistenceError: si le fichier ne peut pas être créé ou écrit.

    Returns:
        Le texte du log mensuel exporté en Markdown.
    """
    lines: list[str] = [f"# Monthly Log : {MONTHS[monthly_log.month - 1]} {monthly_log.year}", ""]
    daily_logs: dict[date, Any] = monthly_log.get_daily_logs()
    if not daily_logs:
        lines.append("_Aucune entrée._")
    for day, daily in daily_logs.items():
        lines.extend([f"## {WEEKDAYS[day.weekday()]} {day.isoformat()}", ""])
        lines.extend(_markdown_line(entry) for entry in daily.entries)
        lines.append("")
    pending = len(monthly_log.get_pending_tasks())
    lines.append(f"**Tâches en attente : {pending}**")
    return _write_markdown("\n".join(lines) + "\n", filepath)


def load_journal_from_json(filepath: PathLike, clock: Callable[[], date] = date.today) -> Journal:
    """Charge un journal depuis un fichier JSON.

    Args:
        filepath: Le chemin du fichier JSON.
        clock: Une fonction qui retourne la date actuelle (par défaut : ``date.today``).

    Raises:
        PersistenceError: si le fichier est absent, trop gros, illisible, ou
            si son contenu n'est pas un journal valide.

    Returns:
        Le journal chargé depuis le fichier JSON.
    """
    path = Path(filepath)
    try:
        if path.stat().st_size > MAX_FILE_SIZE:
            raise PersistenceError(f"Fichier trop volumineux (plus de {MAX_FILE_SIZE} octets).")
        text = path.read_text(encoding="utf-8")
    except PersistenceError as exc:
        logger.error("Chargement refusé pour %s : %s", path, exc)
        raise
    except (OSError, UnicodeDecodeError) as exc:
        logger.error("Lecture impossible de %s : %s", path, exc)
        raise PersistenceError(f"Impossible de lire {path} : {exc}") from exc
    try:
        data = json.loads(text)
        journal = Journal.from_dict(data, clock)
    except json.JSONDecodeError as exc:
        logger.critical("Journal corrompu (%s) : JSON invalide : %s", path, exc)
        raise PersistenceError(f"Le fichier {path} n'est pas un JSON valide : {exc}") from exc
    except PersistenceError as exc:
        logger.critical("Journal corrompu (%s) : %s", path, exc)
        raise
    logger.info("Journal chargé depuis %s (%d entrée(s))", path, len(journal.entries))
    return journal
