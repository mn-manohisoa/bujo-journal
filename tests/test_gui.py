"""Tests de l'interface Streamlit ``app/streamlit_app.py``.

Les tests pilotent l'application sans navigateur grâce à ``AppTest``.
Ils sont ignorés si Streamlit n'est pas installé.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

from bujo import Journal, save_journal_to_json  # noqa: E402

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


@pytest.fixture
def journal_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dirige la sauvegarde de l'application vers un fichier temporaire.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
        monkeypatch: Outil pytest pour définir la variable d'environnement.

    Returns:
        Le chemin du fichier JSON utilisé par l'application.
    """
    path = tmp_path / "journal.json"
    monkeypatch.setenv("BUJO_JOURNAL", str(path))
    return path


def start_app() -> AppTest:
    """Lance l'application une première fois.

    Returns:
        L'application prête à être pilotée.
    """
    app = AppTest.from_file(str(APP_PATH), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def saved_names(path: Path) -> list[str]:
    """Lit les noms des entrées enregistrées dans le fichier JSON.

    Args:
        path: Fichier JSON du journal.

    Returns:
        Les noms des entrées sauvegardées.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    return [entry["name"] for entry in data["entries"]]


def markdown_texts(app: AppTest) -> list[str]:
    """Rassemble les textes Markdown affichés.

    Args:
        app: Application pilotée.

    Returns:
        Le texte de chaque bloc Markdown.
    """
    return [block.value for block in app.markdown]


def test_shows_three_views(journal_file: Path) -> None:
    """Vérifie les onglets Jour, Mois et Collections au démarrage.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    app = start_app()
    assert [tab.label for tab in app.tabs] == ["Jour", "Mois", "Collections"]
    assert "Mon Bullet Journal" in [title.value for title in app.title]
    assert not journal_file.exists()


def test_add_task_from_day_view(journal_file: Path) -> None:
    """Vérifie l'ajout d'une tâche, son affichage et sa sauvegarde.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    app = start_app()
    app.text_input(key="day-form-name").input("Réviser l'oral")
    app.selectbox(key="day-form-signifier").select("* Priorité")
    app.button(key="FormSubmitter:day-form-Ajouter").click().run()

    assert not app.exception
    assert app.success[0].value == "« Réviser l'oral » ajouté."
    assert "\\* • Réviser l'oral" in markdown_texts(app)
    assert saved_names(journal_file) == ["Réviser l'oral"]


def test_empty_name_shows_error(journal_file: Path) -> None:
    """Vérifie qu'un nom vide affiche l'erreur de la bibliothèque.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    app = start_app()
    app.text_input(key="day-form-name").input("   ")
    app.button(key="FormSubmitter:day-form-Ajouter").click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert not journal_file.exists()


def test_complete_task(journal_file: Path) -> None:
    """Vérifie que le bouton « × » termine une tâche du jour.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    journal = Journal()
    task = journal.add_task("Rendre le projet")
    save_journal_to_json(journal, journal_file)

    app = start_app()
    app.button(key=f"day-{task.entry_id}-done").click().run()

    assert not app.exception
    assert "× Rendre le projet" in markdown_texts(app)
    data = json.loads(journal_file.read_text(encoding="utf-8"))
    assert data["entries"][0]["status"] == "done"


def test_abandoned_task_is_struck(journal_file: Path) -> None:
    """Vérifie qu'une tâche abandonnée s'affiche barrée.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    journal = Journal()
    task = journal.add_task("Inutile")
    save_journal_to_json(journal, journal_file)

    app = start_app()
    app.button(key=f"day-{task.entry_id}-abandon").click().run()

    assert "• ~~Inutile~~" in markdown_texts(app)


def test_month_view_lists_days(journal_file: Path) -> None:
    """Vérifie que la vue du mois affiche chaque jour ayant des entrées.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    journal = Journal()
    journal.add_event("Soutenance", date(2026, 12, 15))
    journal.add_task("Rendu", log_date=date(2026, 12, 14))
    save_journal_to_json(journal, journal_file)

    app = start_app()
    app.number_input(key="month-year").set_value(2026)
    app.selectbox(key="month-month").select(12)
    app.run()

    texts = markdown_texts(app)
    assert "**Lundi 14**" in texts
    assert "**Mardi 15**" in texts
    assert "○ Soutenance" in texts


def test_migrate_task_to_next_month(journal_file: Path) -> None:
    """Vérifie la migration des tâches en attente vers le mois suivant.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    journal = Journal()
    journal.add_task("Lire", log_date=date(2026, 12, 14))
    save_journal_to_json(journal, journal_file)

    app = start_app()
    app.number_input(key="month-year").set_value(2026)
    app.selectbox(key="month-month").select(12)
    app.run()
    app.button(key="month-migrate-all").click().run()

    assert not app.exception
    data = json.loads(journal_file.read_text(encoding="utf-8"))
    dates = sorted(entry["log_date"] for entry in data["entries"])
    assert dates == ["2026-12-14", "2027-01-01"]


def test_create_collection_and_add_entry(journal_file: Path) -> None:
    """Vérifie la création d'une collection puis l'ajout d'une entrée.

    Args:
        journal_file: Fichier de sauvegarde temporaire.
    """
    app = start_app()
    app.text_input(key="new-collection-name").input("Lectures")
    app.text_input(key="new-collection-description").input("Livres 2026")
    app.button(key="FormSubmitter:collection-form-Créer").click().run()

    assert not app.exception
    assert app.selectbox(key="collection").value == "Lectures"

    app.text_input(key="collection-entry-form-name").input("Dune")
    app.selectbox(key="collection-entry-form-signifier").select("! Idée")
    app.button(
        key="FormSubmitter:collection-entry-form-Ajouter"
    ).click().run()

    assert "! • Dune" in markdown_texts(app)
    data = json.loads(journal_file.read_text(encoding="utf-8"))
    assert data["collections"][0]["name"] == "Lectures"
    assert data["entries"][0]["collection"] == "Lectures"
