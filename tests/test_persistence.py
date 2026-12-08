"""Tests de ``bujo.persistence`` : sauvegarde JSON, chargement et export Markdown."""

import json
from datetime import date, time
from pathlib import Path

import pytest

from bujo import (
    Journal,
    PersistenceError,
    Signifier,
    export_daily_log_to_markdown,
    export_monthly_log_to_markdown,
    load_journal_from_json,
    save_journal_to_json,
)
from bujo import persistence

TODAY = date(2026, 12, 1)


@pytest.fixture
def filled(journal: Journal) -> Journal:
    """Journal rempli pour les tests de sauvegarde."""
    journal.create_collection("Projet", "Rendu Python")
    journal.add_task("Rendre le rapport", "Avant minuit", signifier=Signifier.PRIORITY,
                     collection="Projet")
    abandoned = journal.add_task("Appeler Paul")
    journal.abandon_task(abandoned.entry_id)
    journal.add_event("Réunion", date(2026, 12, 3), event_time=time(14, 30))
    journal.add_note("Idée", "Un journal", signifier=Signifier.IDEA)
    return journal


class TestJson:
    """Sauvegarde et chargement."""

    def test_round_trip(self, filled: Journal, tmp_path: Path) -> None:
        """Le journal rechargé est identique à l'original."""
        path = tmp_path / "journal.json"
        save_journal_to_json(filled, path)
        loaded = load_journal_from_json(path, clock=lambda: TODAY)
        assert loaded.to_dict() == filled.to_dict()
        assert loaded.today == TODAY

    def test_file_is_plain_json_utf8(self, filled: Journal, tmp_path: Path) -> None:
        """Le fichier est du JSON lisible, avec accents, et la version."""
        path = tmp_path / "journal.json"
        save_journal_to_json(filled, path)
        text = path.read_text(encoding="utf-8")
        assert "Réunion" in text
        assert json.loads(text)["version"] == 1

    def test_creates_parent_dirs_and_no_temp_left(self, filled: Journal, tmp_path: Path) -> None:
        """Les dossiers sont créés et aucun fichier temporaire ne reste."""
        path = tmp_path / "a" / "b" / "journal.json"
        save_journal_to_json(filled, path)
        assert [p.name for p in path.parent.iterdir()] == ["journal.json"]

    def test_overwrite(self, journal: Journal, tmp_path: Path) -> None:
        """Une seconde sauvegarde remplace la première."""
        path = tmp_path / "journal.json"
        save_journal_to_json(journal, path)
        journal.add_task("nouvelle")
        save_journal_to_json(journal, path)
        assert len(load_journal_from_json(path).entries) == 1

    def test_save_error(self, journal: Journal, tmp_path: Path) -> None:
        """Écrire sous un fichier (et non un dossier) échoue proprement."""
        blocker = tmp_path / "fichier"
        blocker.write_text("x")
        with pytest.raises(PersistenceError):
            save_journal_to_json(journal, blocker / "journal.json")

    def test_save_cleans_temp_on_failure(
        self, journal: Journal, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Si le remplacement échoue, le fichier temporaire est supprimé."""
        def broken_replace(src: object, dst: object) -> None:
            raise OSError("disque plein")

        monkeypatch.setattr(persistence.os, "replace", broken_replace)
        with pytest.raises(PersistenceError):
            save_journal_to_json(journal, tmp_path / "journal.json")
        assert list(tmp_path.iterdir()) == []

    def test_load_missing_file(self, tmp_path: Path) -> None:
        """Un fichier absent lève PersistenceError."""
        with pytest.raises(PersistenceError):
            load_journal_from_json(tmp_path / "absent.json")

    def test_load_invalid_json(self, tmp_path: Path) -> None:
        """Un JSON invalide lève PersistenceError."""
        path = tmp_path / "bad.json"
        path.write_text("{pas du json", encoding="utf-8")
        with pytest.raises(PersistenceError):
            load_journal_from_json(path)

    def test_load_not_utf8(self, tmp_path: Path) -> None:
        """Un fichier binaire lève PersistenceError."""
        path = tmp_path / "bin.json"
        path.write_bytes(b"\xff\xfe\x00\x80")
        with pytest.raises(PersistenceError):
            load_journal_from_json(path)

    @pytest.mark.parametrize("content", ["[]", '{"version": 2}', '{"version": 1}', "null"])
    def test_load_invalid_structure(self, tmp_path: Path, content: str) -> None:
        """Une structure invalide lève PersistenceError."""
        path = tmp_path / "bad.json"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(PersistenceError):
            load_journal_from_json(path)

    def test_load_too_large(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Un fichier trop volumineux est refusé avant lecture."""
        monkeypatch.setattr(persistence, "MAX_FILE_SIZE", 10)
        path = tmp_path / "big.json"
        path.write_text("x" * 100, encoding="utf-8")
        with pytest.raises(PersistenceError):
            load_journal_from_json(path)

    def test_never_uses_pickle(self) -> None:
        """Le module n'importe pas pickle."""
        source = Path(persistence.__file__).read_text(encoding="utf-8")
        assert "import pickle" not in source and "from pickle" not in source


class TestMarkdown:
    """Export Markdown."""

    def test_daily(self, filled: Journal, tmp_path: Path) -> None:
        """Le log quotidien est écrit et retourné."""
        path = tmp_path / "out" / "jour.md"
        text = export_daily_log_to_markdown(filled.get_daily_log(TODAY), path)
        assert path.read_text(encoding="utf-8") == text
        lines = [line.rstrip() for line in text.splitlines()]
        assert lines[0] == "# Daily Log : mardi 2026-12-01"
        assert "- \\* • Rendre le rapport" in lines
        assert "  _Avant minuit_" in lines
        assert "- • ~~Appeler Paul~~" in lines
        assert "- ! – Idée" in lines

    def test_daily_empty(self, journal: Journal, tmp_path: Path) -> None:
        """Un jour vide est signalé."""
        text = export_daily_log_to_markdown(journal.get_daily_log(TODAY), tmp_path / "j.md")
        assert "_Aucune entrée._" in text

    def test_monthly(self, filled: Journal, tmp_path: Path) -> None:
        """Le log mensuel contient un titre par jour et le nombre de tâches en attente."""
        text = export_monthly_log_to_markdown(filled.get_monthly_log(2026, 12), tmp_path / "m.md")
        assert text.startswith("# Monthly Log : décembre 2026")
        assert "## mardi 2026-12-01" in text
        assert "## jeudi 2026-12-03" in text
        assert "- ○ 14:30 Réunion" in text
        assert text.rstrip().endswith("**Tâches en attente : 1**")

    def test_monthly_empty(self, journal: Journal, tmp_path: Path) -> None:
        """Un mois vide est signalé."""
        text = export_monthly_log_to_markdown(journal.get_monthly_log(2027, 2), tmp_path / "m.md")
        assert "_Aucune entrée._" in text

    def test_write_error(self, journal: Journal, tmp_path: Path) -> None:
        """Une erreur d'écriture lève PersistenceError."""
        blocker = tmp_path / "fichier"
        blocker.write_text("x")
        with pytest.raises(PersistenceError):
            export_daily_log_to_markdown(journal.get_daily_log(TODAY), blocker / "j.md")
