"""Tests de ``bujo.logger`` et de la journalisation des actions du journal."""

import logging
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from bujo import BujoError, Journal, PersistenceError, load_journal_from_json, setup_logger


@pytest.fixture
def bujo_logger(tmp_path: Path) -> Iterator[logging.Logger]:
    """Logger configuré dans un dossier temporaire, nettoyé après le test."""
    logger = setup_logger(log_dir=tmp_path / "logs")
    yield logger
    for handler in list(logger.handlers):
        if getattr(handler, "_bujo_handler", False):
            logger.removeHandler(handler)
            handler.close()


def _lines(path: Path) -> list[str]:
    """Retourne les lignes non vides d'un fichier de log."""
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_creates_both_files(bujo_logger: logging.Logger, tmp_path: Path) -> None:
    """Les deux fichiers de log sont créés."""
    assert (tmp_path / "logs" / "debug.log").exists()
    assert (tmp_path / "logs" / "error.log").exists()
    assert bujo_logger.name == "bujo"


def test_levels_are_routed(bujo_logger: logging.Logger, tmp_path: Path) -> None:
    """debug.log reçoit tout, error.log seulement ERROR et CRITICAL."""
    bujo_logger.debug("détail")
    bujo_logger.info("info")
    bujo_logger.error("erreur")
    bujo_logger.critical("critique")
    debug = "\n".join(_lines(tmp_path / "logs" / "debug.log"))
    errors = "\n".join(_lines(tmp_path / "logs" / "error.log"))
    for word in ("détail", "info", "erreur", "critique"):
        assert word in debug
    assert "erreur" in errors and "critique" in errors
    assert "détail" not in errors and "info" not in errors
    assert "| ERROR    | bujo |" in errors


def test_idempotent(tmp_path: Path) -> None:
    """Appeler setup_logger deux fois ne duplique pas les lignes."""
    setup_logger(log_dir=tmp_path)
    logger = setup_logger(log_dir=tmp_path)
    try:
        logger.info("une seule fois")
        assert len([m for m in _lines(tmp_path / "debug.log") if "une seule fois" in m]) == 1
        assert len([h for h in logger.handlers if getattr(h, "_bujo_handler", False)]) == 2
    finally:
        for handler in list(logger.handlers):
            if getattr(handler, "_bujo_handler", False):
                logger.removeHandler(handler)
                handler.close()


def test_unwritable_directory(tmp_path: Path) -> None:
    """Un dossier impossible à créer lève PersistenceError."""
    blocker = tmp_path / "fichier"
    blocker.write_text("x")
    with pytest.raises(PersistenceError):
        setup_logger(log_dir=blocker / "logs")


def test_actions_are_logged(bujo_logger: logging.Logger, tmp_path: Path) -> None:
    """Les actions réussies sont tracées en INFO, les échecs en ERROR."""
    journal = Journal(clock=lambda: date(2026, 12, 1))
    task = journal.add_task("Tracée")
    journal.complete_task(task.entry_id)
    with pytest.raises(BujoError):
        journal.abandon_task(task.entry_id)
    with pytest.raises(BujoError):
        journal.get_entry("inconnu")
    debug = "\n".join(_lines(tmp_path / "logs" / "debug.log"))
    errors = "\n".join(_lines(tmp_path / "logs" / "error.log"))
    assert "Tâche ajoutée : Tracée" in debug
    assert "Tâche terminée : Tracée" in debug
    assert "abandonner une tâche" in errors
    assert "Entrée introuvable" in errors


def test_corrupted_file_is_critical(bujo_logger: logging.Logger, tmp_path: Path) -> None:
    """Un journal corrompu est tracé au niveau CRITICAL."""
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(PersistenceError):
        load_journal_from_json(bad)
    assert any("CRITICAL" in line for line in _lines(tmp_path / "logs" / "error.log"))
