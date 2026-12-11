"""Tests de l'interface Streamlit ``app/streamlit_app.py``.

Les tests pilotent l'application sans navigateur grâce à ``AppTest``.
Ils sont ignorés si Streamlit n'est pas installé.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, time
from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

from bujo import Journal, Signifier, TaskStatus, UserStore  # noqa: E402

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
PASSWORD = "MotDePasse1"


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Range les comptes dans un dossier temporaire et accélère PBKDF2.

    Args:
        tmp_path: Dossier temporaire fourni par pytest.
        monkeypatch: Outil pytest pour modifier l'environnement.

    Returns:
        Le dossier des comptes utilisé par l'application.
    """
    monkeypatch.setenv("BUJO_DATA_DIR", str(tmp_path))
    # 600 000 itérations ralentiraient inutilement les tests d'interface.
    monkeypatch.setattr("bujo.security._PBKDF2_ITERATIONS", 1_000)
    return tmp_path


def start_app() -> AppTest:
    """Lance l'application une première fois.

    Returns:
        L'application prête à être pilotée.
    """
    app = AppTest.from_file(str(APP_PATH), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def login(app: AppTest, username: str, password: str) -> None:
    """Remplit et envoie le formulaire de connexion.

    Args:
        app: Application pilotée.
        username: Identifiant saisi.
        password: Mot de passe saisi.
    """
    app.text_input(key="login-username").input(username)
    app.text_input(key="login-password").input(password)
    app.button(key="FormSubmitter:login-form-Se connecter").click().run()


def register(app: AppTest, username: str, password: str,
             confirm: str | None = None) -> None:
    """Remplit et envoie le formulaire de création de compte.

    Args:
        app: Application pilotée.
        username: Identifiant choisi.
        password: Mot de passe choisi.
        confirm: Confirmation saisie (le mot de passe si ``None``).
    """
    app.text_input(key="register-username").input(username)
    app.text_input(key="register-password").input(password)
    app.text_input(key="register-confirm").input(
        password if confirm is None else confirm
    )
    app.button(
        key="FormSubmitter:register-form-Créer mon compte"
    ).click().run()


def logged_in_app(data_dir: Path,
                  setup: Callable[[Journal], None] | None = None) -> AppTest:
    """Crée le compte « alice », prépare son journal et la connecte.

    Args:
        data_dir: Dossier des comptes.
        setup: Fonction qui remplit le journal avant la connexion.

    Returns:
        L'application, connectée au compte « alice ».
    """
    store = UserStore(data_dir)
    journal = store.register_user("alice", PASSWORD)
    if setup is not None:
        setup(journal)
        store.save_user_journal("alice", PASSWORD, journal)
    app = start_app()
    login(app, "alice", PASSWORD)
    assert not app.exception
    return app


def saved_journal(data_dir: Path) -> Journal:
    """Relit le journal chiffré d'« alice » sur le disque.

    Args:
        data_dir: Dossier des comptes.

    Returns:
        Le journal déchiffré.
    """
    return UserStore(data_dir).authenticate("alice", PASSWORD)


def page_text(app: AppTest) -> str:
    """Rassemble le texte Markdown et HTML affiché.

    Args:
        app: Application pilotée.

    Returns:
        Le contenu de tous les blocs Markdown, un par ligne.
    """
    return "\n".join(block.value for block in app.markdown)


def tab_labels(app: AppTest) -> list[str]:
    """Liste les libellés des onglets affichés.

    Args:
        app: Application pilotée.

    Returns:
        Les libellés, dans l'ordre.
    """
    return [tab.label for tab in app.tabs]


# ---------------------------------------------------------------------------
# Comptes
# ---------------------------------------------------------------------------


def test_starts_on_login_page(data_dir: Path) -> None:
    """Vérifie qu'un visiteur voit d'abord la connexion, pas un journal.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = start_app()
    assert tab_labels(app) == ["Se connecter", "Créer un compte"]
    assert "journal" not in app.session_state


def test_register_opens_encrypted_journal(data_dir: Path) -> None:
    """Vérifie la création d'un compte et l'ouverture de son journal.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = start_app()
    register(app, "alice", PASSWORD)

    assert not app.exception
    assert app.toast[0].value == "Compte créé. Bienvenue, alice !"
    assert any("Jour" in label for label in tab_labels(app))
    assert "Bonjour, alice" in page_text(app)
    assert (data_dir / "users.json").exists()
    assert (data_dir / "alice.bujo.enc").exists()


@pytest.mark.parametrize(
    ("username", "password", "confirm"),
    [
        ("alice", PASSWORD, "Autre-mot-2"),
        ("../dehors", PASSWORD, None),
        ("alice", "court", None),
    ],
)
def test_register_errors(data_dir: Path, username: str, password: str,
                         confirm: str | None) -> None:
    """Vérifie les refus : confirmation, identifiant ou mot de passe.

    Args:
        data_dir: Dossier des comptes temporaire.
        username: Identifiant saisi.
        password: Mot de passe saisi.
        confirm: Confirmation saisie.
    """
    app = start_app()
    register(app, username, password, confirm)

    assert not app.exception
    assert len(app.error) == 1
    assert "journal" not in app.session_state
    assert not (data_dir / "users.json").exists()


def test_login_with_wrong_password(data_dir: Path) -> None:
    """Vérifie qu'un mauvais mot de passe laisse sur la page de connexion.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    UserStore(data_dir).register_user("alice", PASSWORD)
    app = start_app()
    login(app, "alice", "Faux-mot-de-passe")

    assert app.error[0].value == "Identifiant ou mot de passe incorrect."
    assert "journal" not in app.session_state


def test_logout_forgets_session(data_dir: Path) -> None:
    """Vérifie que la déconnexion oublie le journal et le mot de passe.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(data_dir)
    app.button(key="logout").click().run()

    assert tab_labels(app) == ["Se connecter", "Créer un compte"]
    assert "journal" not in app.session_state
    assert "password" not in app.session_state


def test_dark_mode_is_kept_for_the_session(data_dir: Path) -> None:
    """Vérifie que le mode nuit reste actif après connexion et déconnexion.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    UserStore(data_dir).register_user("alice", PASSWORD)
    app = start_app()
    assert "/* Mode nuit */" not in page_text(app)

    app.toggle(key="dark-mode").set_value(True).run()
    assert "/* Mode nuit */" in page_text(app)

    login(app, "alice", PASSWORD)
    assert app.toggle(key="dark-mode").value
    assert "/* Mode nuit */" in page_text(app)

    app.button(key="logout").click().run()
    assert tab_labels(app) == ["Se connecter", "Créer un compte"]
    assert "/* Mode nuit */" in page_text(app)

    app.toggle(key="dark-mode").set_value(False).run()
    assert "/* Mode nuit */" not in page_text(app)


# ---------------------------------------------------------------------------
# Vue du jour
# ---------------------------------------------------------------------------


def test_add_task_is_saved_encrypted(data_dir: Path) -> None:
    """Vérifie l'ajout d'une tâche, son affichage et sa sauvegarde chiffrée.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(data_dir)
    app.text_input(key="day-form-name").input("Réviser l'oral")
    app.selectbox(key="day-form-signifier").select("* Priorité")
    app.button(key="FormSubmitter:day-form-Ajouter").click().run()

    assert not app.exception
    assert "Réviser l'oral" in page_text(app)
    assert "* priorité" in page_text(app)
    raw = (data_dir / "alice.bujo.enc").read_text(encoding="utf-8")
    assert "Réviser" not in raw
    [task] = saved_journal(data_dir).entries.values()
    assert task.name == "Réviser l'oral"
    assert task.signifier is Signifier.PRIORITY


def test_empty_name_shows_error(data_dir: Path) -> None:
    """Vérifie qu'un nom vide affiche l'erreur de la bibliothèque.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(data_dir)
    app.text_input(key="day-form-name").input("   ")
    app.button(key="FormSubmitter:day-form-Ajouter").click().run()

    assert app.error[0].value == "Le nom ne peut pas être vide."
    assert saved_journal(data_dir).entries == {}


def test_complete_task(data_dir: Path) -> None:
    """Vérifie que le bouton « terminer » marque la tâche d'un ×.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir, lambda journal: ids.append(
            journal.add_task("Rendre le projet").entry_id
        )
    )
    app.button(key=f"day-{ids[0]}-done").click().run()

    assert '<span class="bujo-symbol">×</span>' in page_text(app)
    task = saved_journal(data_dir).get_entry(ids[0])
    assert task.status is TaskStatus.DONE


def test_abandoned_task_is_struck(data_dir: Path) -> None:
    """Vérifie qu'une tâche abandonnée s'affiche barrée.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir,
        lambda journal: ids.append(journal.add_task("Inutile").entry_id),
    )
    app.button(key=f"day-{ids[0]}-abandon").click().run()

    assert "<s>Inutile</s>" in page_text(app)


def test_edit_task_changes_text_and_is_saved(data_dir: Path) -> None:
    """Vérifie qu'on peut modifier le nom, la description et le signifiant.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir,
        lambda journal: ids.append(journal.add_task("Ancien nom").entry_id),
    )
    key = f"day-{ids[0]}-edit"
    app.text_input(key=f"{key}-name").input("  Nouveau nom ")
    app.text_input(key=f"{key}-description").input("Un détail")
    app.selectbox(key=f"{key}-signifier").select("* Priorité")
    app.button(key=f"FormSubmitter:{key}-form-Enregistrer").click().run()

    assert not app.exception
    assert "Nouveau nom" in page_text(app)
    assert "Ancien nom" not in page_text(app)
    assert "* priorité" in page_text(app)
    task = saved_journal(data_dir).get_entry(ids[0])  # même identifiant
    assert task.name == "Nouveau nom"
    assert task.description == "Un détail"
    assert task.signifier is Signifier.PRIORITY
    assert task.status is TaskStatus.TODO


def test_edit_with_empty_name_shows_error(data_dir: Path) -> None:
    """Vérifie qu'un nom vide est refusé et que l'entrée reste intacte.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir,
        lambda journal: ids.append(journal.add_task("Garde-moi").entry_id),
    )
    key = f"day-{ids[0]}-edit"
    app.text_input(key=f"{key}-name").input("   ")
    app.button(key=f"FormSubmitter:{key}-form-Enregistrer").click().run()

    assert app.error[0].value == "Le nom ne peut pas être vide."
    assert saved_journal(data_dir).get_entry(ids[0]).name == "Garde-moi"


def test_edit_event_time(data_dir: Path) -> None:
    """Vérifie qu'on peut changer puis retirer l'heure d'un événement.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir,
        lambda journal: ids.append(
            journal.add_event(
                "Dentiste", journal.today, event_time=time(9, 30)
            ).entry_id
        ),
    )
    key = f"day-{ids[0]}-edit"
    submit = f"FormSubmitter:{key}-form-Enregistrer"

    app.time_input(key=f"{key}-time").set_value(time(14, 0))
    app.button(key=submit).click().run()
    assert not app.exception
    assert "14:00" in page_text(app)
    event = saved_journal(data_dir).get_entry(ids[0])
    assert event.event_time == time(14, 0)

    app.checkbox(key=f"{key}-has-time").uncheck()
    app.button(key=submit).click().run()
    assert saved_journal(data_dir).get_entry(ids[0]).event_time is None


def test_edit_note_has_no_time_field(data_dir: Path) -> None:
    """Vérifie qu'une note se modifie, sans champ d'heure.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    ids: list[str] = []
    app = logged_in_app(
        data_dir,
        lambda journal: ids.append(journal.add_note("Idée").entry_id),
    )
    key = f"day-{ids[0]}-edit"
    assert [c for c in app.checkbox if c.key == f"{key}-has-time"] == []
    app.text_input(key=f"{key}-name").input("Meilleure idée")
    app.button(key=f"FormSubmitter:{key}-form-Enregistrer").click().run()

    assert saved_journal(data_dir).get_entry(ids[0]).name == "Meilleure idée"


def test_entry_text_is_escaped(data_dir: Path) -> None:
    """Vérifie que le texte saisi ne peut pas injecter de HTML.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(
        data_dir, lambda journal: journal.add_note("<b>gras</b>")
    )
    assert "&lt;b&gt;gras&lt;/b&gt;" in page_text(app)
    assert "<b>gras</b>" not in page_text(app)


# ---------------------------------------------------------------------------
# Vue du mois
# ---------------------------------------------------------------------------


def show_december(app: AppTest) -> None:
    """Affiche décembre 2026 dans la vue du mois.

    Args:
        app: Application pilotée.
    """
    app.number_input(key="month-year").set_value(2026)
    app.selectbox(key="month-month").select(12)
    app.run()


def test_month_view_lists_days(data_dir: Path) -> None:
    """Vérifie que la vue du mois affiche chaque jour ayant des entrées.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    def setup(journal: Journal) -> None:
        """Ajoute deux entrées en décembre 2026.

        Args:
            journal: Journal d'« alice ».
        """
        journal.add_event("Soutenance", date(2026, 12, 15))
        journal.add_task("Rendu", log_date=date(2026, 12, 14))

    app = logged_in_app(data_dir, setup)
    show_december(app)

    text = page_text(app)
    assert "Lundi 14" in text
    assert "Mardi 15" in text
    assert "Soutenance" in text


def test_migrate_tasks_to_next_month(data_dir: Path) -> None:
    """Vérifie la migration des tâches en attente vers le mois suivant.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(
        data_dir,
        lambda journal: journal.add_task("Lire", log_date=date(2026, 12, 14)),
    )
    show_december(app)
    app.button(key="month-migrate-all").click().run()

    assert not app.exception
    dates = sorted(
        entry.log_date for entry in saved_journal(data_dir).entries.values()
    )
    assert dates == [date(2026, 12, 14), date(2027, 1, 1)]


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------


def test_create_collection_and_add_entry(data_dir: Path) -> None:
    """Vérifie la création d'une collection puis l'ajout d'une entrée.

    Args:
        data_dir: Dossier des comptes temporaire.
    """
    app = logged_in_app(data_dir)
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

    assert "Dune" in page_text(app)
    assert "! idée" in page_text(app)
    journal = saved_journal(data_dir)
    assert list(journal.collections) == ["Lectures"]
    [entry] = journal.get_collection_entries("Lectures")
    assert entry.name == "Dune"
