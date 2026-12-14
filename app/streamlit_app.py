"""Interface graphique Streamlit du Bullet Journal.

Lancement depuis la racine du dépôt::

    streamlit run app/streamlit_app.py

Chaque utilisateur crée un compte (identifiant et mot de passe), puis se
connecte pour retrouver son journal. Le journal est chiffré avec le mot de
passe et sauvegardé après chaque action, grâce à ``bujo.security.UserStore``.
Les comptes et les journaux chiffrés sont rangés dans le dossier indiqué par
la variable d'environnement ``BUJO_DATA_DIR`` (par défaut ``.bujo`` dans le
dossier personnel de l'utilisateur).

Une fois connecté, l'utilisateur dispose de trois vues : le jour, le mois et
les collections.
"""

from __future__ import annotations

import html
import os
import sys
from collections.abc import Callable
from datetime import date, time, timedelta
from pathlib import Path
from typing import Any

import streamlit as st

# Rend le paquet ``bujo`` importable quand l'appli est lancée depuis le dépôt.
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from bujo import (  # noqa: E402
    BujoError,
    Entry,
    EntryType,
    Event,
    Journal,
    Signifier,
    Task,
    TaskStatus,
    UserStore,
    format_collection,
    format_daily_log,
    format_legend,
    format_monthly_log,
)
from bujo.models import MONTHS, WEEKDAYS  # noqa: E402
from bujo.security import MIN_PASSWORD_LENGTH  # noqa: E402

#: Dossier des comptes utilisé si ``BUJO_DATA_DIR`` n'est pas défini.
DEFAULT_DATA_DIR: Path = Path.home() / ".bujo"

#: Clés de session qui décrivent l'utilisateur connecté.
SESSION_KEYS: tuple[str, ...] = ("user", "password", "journal")

#: Libellés affichés pour chaque type d'entrée.
ENTRY_TYPES: dict[str, EntryType] = {
    "Tâche": EntryType.TASK,
    "Événement": EntryType.EVENT,
    "Note": EntryType.NOTE,
}

#: Libellés affichés pour chaque signifiant.
SIGNIFIERS: dict[str, Signifier] = {
    "Aucun": Signifier.NONE,
    "* Priorité": Signifier.PRIORITY,
    "! Idée": Signifier.IDEA,
}

#: Classe CSS et texte du badge de chaque signifiant.
SIGNIFIER_BADGES: dict[Signifier, tuple[str, str]] = {
    Signifier.PRIORITY: ("bujo-priority", "* priorité"),
    Signifier.IDEA: ("bujo-idea", "! idée"),
}

#: Texte du badge des tâches qui ne sont plus à faire.
STATUS_BADGES: dict[TaskStatus, str] = {
    TaskStatus.DONE: "terminée",
    TaskStatus.MIGRATED: "migrée",
    TaskStatus.SCHEDULED: "planifiée",
    TaskStatus.ABANDONED: "abandonnée",
}

#: Choix « pas de collection » dans les listes déroulantes.
NO_COLLECTION: str = "(aucune)"

#: Police de l'interface (Google Fonts), avec repli sur celle de Streamlit.
FONT_URL: str = (
    "https://fonts.googleapis.com/css2"
    "?family=Inter:wght@400;500;600;700&display=swap"
)

#: Feuille de style de l'application. Les couleurs semi-transparentes
#: fonctionnent avec le thème clair comme avec le thème sombre.
STYLE: str = f'@import url("{FONT_URL}");' + """
.stApp { font-family: "Inter", "Source Sans Pro", sans-serif; }
.stAppDeployButton { display: none; }
.block-container { padding-top: 2.5rem; }
button { border-radius: 10px !important; }

.bujo-hero {
    margin-bottom: 1rem;
    padding: 1.3rem 1.5rem;
    border: 1px solid rgba(99, 102, 241, 0.25);
    border-radius: 18px;
    background: linear-gradient(
        135deg, rgba(99, 102, 241, 0.18), rgba(236, 72, 153, 0.12)
    );
}
.bujo-kicker {
    margin: 0;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    opacity: 0.7;
}
.bujo-title {
    margin: 0.15rem 0 0;
    font-size: 1.8rem;
    font-weight: 700;
    line-height: 1.2;
}
.bujo-subtitle { margin: 0.25rem 0 0; opacity: 0.75; }

.bujo-auth { padding: 1.5rem 1rem 1rem; text-align: center; }
.bujo-auth .bujo-title { margin-top: 0.8rem; font-size: 2.1rem; }
.bujo-logo {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 4rem;
    height: 4rem;
    border-radius: 20px;
    font-size: 2rem;
    background: linear-gradient(135deg, #6366f1, #ec4899);
    box-shadow: 0 10px 30px rgba(99, 102, 241, 0.35);
}

[data-testid="stMetric"] {
    padding: 0.9rem 1rem;
    border: 1px solid rgba(128, 128, 128, 0.18);
    border-radius: 14px;
    background: rgba(128, 128, 128, 0.07);
}

div[class*="st-key-card-"] {
    --bujo-accent: #94a3b8;
    border-left: 4px solid var(--bujo-accent) !important;
    border-radius: 14px !important;
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}
div[class*="st-key-card-"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12);
}
div[class*="st-key-card-"] button {
    min-height: 2rem;
    padding: 0.15rem 0.5rem;
}
div[class*="st-key-card-task-todo"] { --bujo-accent: #6366f1; }
div[class*="st-key-card-task-done"] { --bujo-accent: #10b981; }
div[class*="st-key-card-task-migrated"],
div[class*="st-key-card-task-scheduled"] { --bujo-accent: #f59e0b; }
div[class*="st-key-card-event"] { --bujo-accent: #0ea5e9; }
div[class*="st-key-card-note"] { --bujo-accent: #a855f7; }

.bujo-entry { display: flex; align-items: flex-start; gap: 0.75rem; }
.bujo-symbol {
    display: inline-flex;
    flex: none;
    align-items: center;
    justify-content: center;
    width: 2rem;
    height: 2rem;
    border-radius: 50%;
    font-weight: 700;
    color: var(--bujo-accent, inherit);
    background: color-mix(in srgb, var(--bujo-accent, #94a3b8) 18%,
                          transparent);
}
.bujo-line {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.4rem;
    min-height: 2rem;
}
.bujo-name { font-weight: 500; }
.bujo-desc { margin-top: 0.1rem; font-size: 0.875rem; opacity: 0.7; }
.bujo-badge {
    display: inline-block;
    padding: 0.05rem 0.55rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    background: rgba(128, 128, 128, 0.15);
}
.bujo-priority { color: #ef4444; background: rgba(239, 68, 68, 0.15); }
.bujo-idea { color: #d97706; background: rgba(245, 158, 11, 0.18); }
.bujo-time { color: #0284c7; background: rgba(14, 165, 233, 0.15); }
.bujo-collection { color: #9333ea; background: rgba(168, 85, 247, 0.15); }

.bujo-day-title { margin: 1.1rem 0 0.4rem; font-size: 1.05rem;
                  font-weight: 700; }
.bujo-empty {
    padding: 1.4rem;
    border: 1px dashed rgba(128, 128, 128, 0.35);
    border-radius: 14px;
    text-align: center;
    opacity: 0.75;
}

.bujo-profile { display: flex; align-items: center; gap: 0.75rem; }
.bujo-avatar {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2.6rem;
    height: 2.6rem;
    border-radius: 50%;
    font-weight: 700;
    color: #ffffff;
    background: linear-gradient(135deg, #6366f1, #ec4899);
}
.bujo-profile-name { font-weight: 700; }
.bujo-profile-title { font-size: 0.85rem; opacity: 0.7; }
.bujo-legend {
    display: grid;
    grid-template-columns: 1.6rem 1fr;
    row-gap: 0.25rem;
    font-size: 0.9rem;
}
"""

#: Clé de session de l'interrupteur « Mode nuit ».
DARK_MODE_KEY: str = "dark-mode"

#: Feuille de style ajoutée en mode nuit, par-dessus le thème clair de
#: Streamlit. Les couleurs reprennent celles du thème sombre de Streamlit.
DARK_STYLE: str = """
/* Mode nuit */
.stApp, [data-testid="stHeader"] {
    color-scheme: dark;
    color: #fafafa;
    background-color: #0e1117;
}
[data-testid="stSidebar"] { background-color: #161a23; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li,
.stApp label, .stApp summary, [data-testid="stWidgetLabel"],
[data-testid="stMetricLabel"], [data-testid="stMetricValue"],
[data-testid="stMarkdownContainer"], [data-testid="stHeader"] button,
[data-testid="stSidebar"] button[kind="headerNoPadding"],
[data-testid="stExpandSidebarButton"] {
    color: #fafafa;
}
[data-testid="stCaptionContainer"] { color: #a3a8b8; }

[data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="textarea"], [data-baseweb="select"] > div,
.stApp input, .stApp textarea {
    color: #fafafa !important;
    background-color: #262730 !important;
    border-color: #3a3f4b !important;
}
[data-testid="stNumberInputContainer"] button {
    color: #fafafa;
    background-color: #262730;
}

.stApp button[kind^="secondary"], [data-testid="stPopover"] button {
    color: #fafafa;
    border-color: #3a3f4b;
    background-color: #262730;
}
.stApp button[kind^="secondary"]:hover,
[data-testid="stPopover"] button:hover {
    color: #a5b4fc;
    border-color: #6366f1;
}
.stApp button[kind="tertiary"] { color: #fafafa; }

[data-baseweb="tab"] { color: #fafafa; }
[data-baseweb="tab-border"] { background-color: #3a3f4b; }
.stApp hr { border-color: #3a3f4b; }

[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"],
[data-testid="stExpander"] details {
    border-color: #3a3f4b !important;
}
div[class*="st-key-card-"] {
    border-top-color: #3a3f4b !important;
    border-right-color: #3a3f4b !important;
    border-bottom-color: #3a3f4b !important;
}
div[class*="st-key-card-"]:hover { box-shadow: 0 6px 18px rgba(0, 0, 0, 0.5); }

[data-baseweb="popover"], [data-baseweb="popover"] > div,
[data-baseweb="popover"] ul, [data-baseweb="popover"] li,
[data-baseweb="tooltip"] div, [data-baseweb="calendar"],
[data-baseweb="calendar"] div, [data-testid="stPopoverBody"],
[data-testid="stToast"] {
    color: #fafafa;
    background-color: #262730;
}
[data-baseweb="calendar"] button, [data-baseweb="calendar"] svg {
    color: #fafafa;
    fill: #fafafa;
}
[data-baseweb="calendar"] [role="gridcell"]:not([aria-label])::after {
    background-color: #262730;
}
[data-baseweb="popover"] li:hover { background-color: #3a3f4b; }
[data-testid="stCode"] pre, .stApp code {
    color: #fafafa;
    background-color: #262730;
}

.bujo-priority { color: #f87171; }
.bujo-idea { color: #fbbf24; }
.bujo-time { color: #38bdf8; }
.bujo-collection { color: #c084fc; }
"""


# ---------------------------------------------------------------------------
# Session et sauvegarde
# ---------------------------------------------------------------------------


def data_dir() -> Path:
    """Donne le dossier des comptes et des journaux chiffrés.

    Returns:
        Le chemin lu dans ``BUJO_DATA_DIR``, sinon ``DEFAULT_DATA_DIR``.
    """
    return Path(os.environ.get("BUJO_DATA_DIR", DEFAULT_DATA_DIR))


def get_store() -> UserStore:
    """Ouvre le gestionnaire des comptes utilisateurs.

    Returns:
        Un ``UserStore`` rangé dans ``data_dir()``.
    """
    return UserStore(data_dir())


def is_logged_in() -> bool:
    """Indique si un utilisateur est connecté dans cette session.

    Returns:
        Vrai si un journal est chargé dans la session.
    """
    return "journal" in st.session_state


def get_journal() -> Journal:
    """Renvoie le journal de l'utilisateur connecté.

    Returns:
        Le journal déchiffré à la connexion.
    """
    return st.session_state["journal"]


def set_message(kind: str, text: str) -> None:
    """Mémorise un message à afficher au prochain affichage de la page.

    Args:
        kind: ``"success"`` ou ``"error"``.
        text: Texte du message.
    """
    st.session_state["message"] = (kind, text)


def show_message() -> None:
    """Affiche puis oublie le dernier message mémorisé.

    Une réussite s'affiche dans une notification discrète, une erreur
    dans un encadré rouge.
    """
    message = st.session_state.pop("message", None)
    if message is None:
        return
    kind, text = message
    if kind == "error":
        st.error(text, icon=":material/error:")
    else:
        st.toast(text, icon=":material/check_circle:")


def save_journal() -> None:
    """Chiffre et sauvegarde le journal de l'utilisateur connecté."""
    state = st.session_state
    get_store().save_user_journal(
        state["user"], state["password"], state["journal"]
    )


def run_action(action: Callable[[], Any], success: str) -> None:
    """Exécute une action sur le journal puis le sauvegarde.

    Les erreurs de la bibliothèque (nom vide, transition interdite...)
    sont affichées à l'utilisateur au lieu d'interrompre l'application.

    Args:
        action: Fonction sans argument qui modifie le journal.
        success: Message affiché si l'action réussit.
    """
    try:
        action()
        save_journal()
    except BujoError as exc:
        set_message("error", str(exc))
    else:
        set_message("success", success)


# ---------------------------------------------------------------------------
# Comptes : connexion, création, déconnexion
# ---------------------------------------------------------------------------


def open_session(username: str, password: str, journal: Journal) -> None:
    """Ouvre la session d'un utilisateur authentifié.

    Le mot de passe reste en mémoire côté serveur, le temps de la session :
    il sert à chiffrer le journal à chaque sauvegarde. Il n'est jamais
    écrit sur le disque.

    Args:
        username: Identifiant de l'utilisateur.
        password: Mot de passe du compte.
        journal: Journal déchiffré de l'utilisateur.
    """
    st.session_state["user"] = username
    st.session_state["password"] = password
    st.session_state["journal"] = journal


def login() -> None:
    """Connecte l'utilisateur décrit par le formulaire de connexion."""
    state = st.session_state
    username = state["login-username"].strip()
    password = state["login-password"]
    try:
        journal = get_store().authenticate(username, password)
    except BujoError as exc:
        set_message("error", str(exc))
        return
    open_session(username, password, journal)
    set_message("success", f"Bon retour, {username} !")


def register() -> None:
    """Crée le compte décrit par le formulaire puis connecte l'utilisateur."""
    state = st.session_state
    username = state["register-username"].strip()
    password = state["register-password"]
    if password != state["register-confirm"]:
        set_message("error", "Les deux mots de passe ne sont pas identiques.")
        return
    try:
        journal = get_store().register_user(
            username, password, state["register-title"].strip()
        )
    except BujoError as exc:
        set_message("error", str(exc))
        return
    open_session(username, password, journal)
    set_message("success", f"Compte créé. Bienvenue, {username} !")


def logout() -> None:
    """Ferme la session : journal, mot de passe et saisies sont oubliés."""
    for key in list(st.session_state):
        if key not in ("logout", DARK_MODE_KEY):
            del st.session_state[key]
    set_message("success", "Vous êtes déconnecté.")


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------


def escape(text: str) -> str:
    """Protège un texte saisi par l'utilisateur avant de l'insérer en HTML.

    Args:
        text: Texte brut.

    Returns:
        Le texte sans balise interprétable, les retours à la ligne
        remplacés par ``<br>``.
    """
    lines = html.escape(text, quote=False).splitlines()
    return "<br>".join(lines)


def day_title(day: date, with_year: bool = True) -> str:
    """Construit le titre d'un jour, par exemple « Jeudi 15 janvier 2026 ».

    Args:
        day: Jour à mettre en forme.
        with_year: Ajoute le mois et l'année si vrai.

    Returns:
        Le titre en français.
    """
    title = f"{WEEKDAYS[day.weekday()].capitalize()} {day.day}"
    if with_year:
        title += f" {MONTHS[day.month - 1]} {day.year}"
    return title


def entry_kind(entry: Entry) -> str:
    """Donne le genre d'une entrée, qui fixe la couleur de sa carte.

    Args:
        entry: Entrée affichée.

    Returns:
        ``task-<statut>``, ``event`` ou ``note``.
    """
    if isinstance(entry, Task):
        return f"task-{entry.status.value}"
    if isinstance(entry, Event):
        return "event"
    return "note"


def badge(text: str, css_class: str = "") -> str:
    """Construit une petite pastille de texte.

    Args:
        text: Texte de la pastille.
        css_class: Classe CSS de couleur facultative.

    Returns:
        Le code HTML de la pastille.
    """
    return f'<span class="bujo-badge {css_class}">{escape(text)}</span>'


def entry_html(entry: Entry) -> str:
    """Met en forme une entrée : symbole, nom, pastilles et description.

    Le symbole est celui du rapid logging (``entry.symbol``) ; le nom d'une
    tâche abandonnée est barré. Tout le texte saisi est protégé.

    Args:
        entry: Entrée à afficher.

    Returns:
        Le code HTML de l'entrée, sur une seule ligne logique.
    """
    name = escape(entry.name)
    if isinstance(entry, Task) and entry.status is TaskStatus.ABANDONED:
        name = f"<s>{name}</s>"
    badges = []
    if isinstance(entry, Event) and entry.event_time is not None:
        badges.append(badge(entry.event_time.strftime("%H:%M"), "bujo-time"))
    if entry.signifier in SIGNIFIER_BADGES:
        css_class, text = SIGNIFIER_BADGES[entry.signifier]
        badges.append(badge(text, css_class))
    if isinstance(entry, Task) and entry.status in STATUS_BADGES:
        badges.append(badge(STATUS_BADGES[entry.status]))
    if entry.collection:
        badges.append(badge(entry.collection, "bujo-collection"))
    description = ""
    if entry.description:
        text = escape(entry.description)
        description = f'<div class="bujo-desc">{text}</div>'
    return (
        '<div class="bujo-entry">'
        f'<span class="bujo-symbol">{escape(entry.symbol)}</span>'
        '<div><div class="bujo-line">'
        f'<span class="bujo-name">{name}</span>{"".join(badges)}'
        f"</div>{description}</div></div>"
    )


def empty_state(text: str) -> None:
    """Affiche un encadré discret quand une liste est vide.

    Args:
        text: Message à afficher.
    """
    st.markdown(
        f'<div class="bujo-empty">{escape(text)}</div>',
        unsafe_allow_html=True,
    )


def collection_options(journal: Journal) -> list[str]:
    """Liste les choix de collection pour une liste déroulante.

    Args:
        journal: Journal affiché.

    Returns:
        ``NO_COLLECTION`` suivi des noms de collections triés.
    """
    return [NO_COLLECTION, *sorted(journal.collections)]


# ---------------------------------------------------------------------------
# Actions sur les entrées (appelées par les boutons)
# ---------------------------------------------------------------------------


def add_entry(key: str, fixed_collection: str | None) -> None:
    """Ajoute l'entrée décrite par un formulaire.

    Args:
        key: Préfixe des clés des champs du formulaire.
        fixed_collection: Collection imposée, ou ``None`` pour utiliser
            le choix du formulaire.
    """
    state = st.session_state
    journal = get_journal()
    kind = ENTRY_TYPES[state[f"{key}-type"]]
    name = state[f"{key}-name"]
    description = state[f"{key}-description"]
    log_date = state[f"{key}-date"]
    signifier = SIGNIFIERS[state[f"{key}-signifier"]]
    collection = fixed_collection
    if collection is None and state[f"{key}-collection"] != NO_COLLECTION:
        collection = state[f"{key}-collection"]
    event_time = state[f"{key}-time"] if state[f"{key}-has-time"] else None

    def action() -> None:
        """Appelle la méthode d'ajout qui correspond au type choisi."""
        common = {
            "description": description,
            "signifier": signifier,
            "collection": collection,
        }
        if kind is EntryType.TASK:
            journal.add_task(name, log_date=log_date, **common)
        elif kind is EntryType.EVENT:
            journal.add_event(name, log_date, event_time=event_time, **common)
        else:
            journal.add_note(name, log_date=log_date, **common)

    run_action(action, f"« {name.strip()} » ajouté.")


def edit_entry(entry_id: str, key: str) -> None:
    """Enregistre les modifications faites dans le formulaire d'une entrée.

    Args:
        entry_id: Identifiant de l'entrée modifiée.
        key: Préfixe des clés des champs du formulaire de modification.
    """
    state = st.session_state
    journal = get_journal()
    name = state[f"{key}-edit-name"]
    description = state[f"{key}-edit-description"]
    signifier = SIGNIFIERS[state[f"{key}-edit-signifier"]]
    # La case « heure » n'existe que pour les événements.
    has_time = state.get(f"{key}-edit-has-time", False)
    event_time = state[f"{key}-edit-time"] if has_time else None

    run_action(
        lambda: journal.update_entry(
            entry_id, name, description, signifier, event_time
        ),
        f"« {name.strip()} » modifié.",
    )


def migrate_to_day(entry_id: str, key: str) -> None:
    """Migre une tâche vers le jour choisi dans son menu.

    Args:
        entry_id: Identifiant de la tâche.
        key: Clé du champ date du menu de migration.
    """
    target = st.session_state[key]
    run_action(
        lambda: get_journal().migrate_task_to_day(entry_id, target),
        f"Tâche migrée au {day_title(target).lower()}.",
    )


def schedule_to_month(entry_id: str, key: str) -> None:
    """Planifie une tâche dans le Future Log, au mois choisi.

    Args:
        entry_id: Identifiant de la tâche.
        key: Clé du champ date du menu de planification.
    """
    target = st.session_state[key]
    run_action(
        lambda: get_journal().schedule_task_to_future(
            entry_id, target.year, target.month
        ),
        f"Tâche planifiée en {MONTHS[target.month - 1]} {target.year}.",
    )


def create_collection() -> None:
    """Crée la collection décrite par le formulaire des collections."""
    state = st.session_state
    name = state["new-collection-name"]
    description = state["new-collection-description"]
    run_action(
        lambda: get_journal().create_collection(name, description),
        f"Collection « {name.strip()} » créée.",
    )


# ---------------------------------------------------------------------------
# Composants
# ---------------------------------------------------------------------------


def render_actions(entry: Entry, key: str) -> None:
    """Affiche les boutons d'action d'une entrée.

    Une tâche à faire propose : terminer, abandonner, migrer (``>``) et
    planifier (``<``). Toute entrée peut être modifiée ou supprimée.

    Args:
        entry: Entrée concernée.
        key: Préfixe unique des clés des boutons.
    """
    journal = get_journal()
    entry_id = entry.entry_id
    pending = isinstance(entry, Task) and entry.status is TaskStatus.TODO
    with st.container(horizontal=True, horizontal_alignment="right"):
        if pending:
            st.button(
                ":material/check:",
                key=f"{key}-done",
                help="Terminer (×)",
                on_click=run_action,
                args=(lambda: journal.complete_task(entry_id),
                      "Tâche terminée."),
            )
            st.button(
                ":material/block:",
                key=f"{key}-abandon",
                help="Abandonner (nom barré)",
                on_click=run_action,
                args=(lambda: journal.abandon_task(entry_id),
                      "Tâche abandonnée."),
            )
            # Chaque menu contient un formulaire : choisir la date ne
            # relance pas la page, donc le menu reste ouvert.
            with st.popover(":material/arrow_forward:",
                            help="Migrer vers un autre jour (>)"):
                with st.form(f"{key}-migrate-form", border=False):
                    st.date_input(
                        "Nouveau jour",
                        value=entry.log_date + timedelta(days=1),
                        format="DD/MM/YYYY",
                        key=f"{key}-migrate-date",
                    )
                    st.form_submit_button(
                        "Migrer",
                        type="primary",
                        on_click=migrate_to_day,
                        args=(entry_id, f"{key}-migrate-date"),
                    )
            with st.popover(":material/event_upcoming:",
                            help="Planifier dans un mois futur (<)"):
                with st.form(f"{key}-schedule-form", border=False):
                    st.date_input(
                        "Mois visé",
                        value=journal.today + timedelta(days=31),
                        format="DD/MM/YYYY",
                        key=f"{key}-schedule-date",
                    )
                    st.form_submit_button(
                        "Planifier",
                        type="primary",
                        on_click=schedule_to_month,
                        args=(entry_id, f"{key}-schedule-date"),
                    )
        with st.popover(":material/edit:", help="Modifier"):
            edit_form(entry, key)
        st.button(
            ":material/delete:",
            key=f"{key}-delete",
            help="Supprimer",
            on_click=run_action,
            args=(lambda: journal.delete_entry(entry_id),
                  "Entrée supprimée."),
        )


def edit_form(entry: Entry, key: str) -> None:
    """Affiche le formulaire de modification d'une entrée.

    Les champs sont préremplis avec les valeurs actuelles. On peut changer
    le nom, la description, le signifiant et, pour un événement, l'heure.
    Pour changer une tâche de jour, on utilise la migration.

    Args:
        entry: Entrée à modifier.
        key: Préfixe unique des clés des champs.
    """
    signifiers = list(SIGNIFIERS.values())
    with st.form(f"{key}-edit-form", border=False):
        st.text_input("Nom", value=entry.name, key=f"{key}-edit-name")
        st.text_input(
            "Description (facultative)",
            value=entry.description,
            key=f"{key}-edit-description",
        )
        st.selectbox(
            "Signifiant",
            list(SIGNIFIERS),
            index=signifiers.index(entry.signifier),
            key=f"{key}-edit-signifier",
        )
        if isinstance(entry, Event):
            st.checkbox(
                "Événement avec une heure",
                value=entry.event_time is not None,
                key=f"{key}-edit-has-time",
            )
            st.time_input(
                "Heure",
                value=entry.event_time or time(9, 0),
                key=f"{key}-edit-time",
            )
        st.form_submit_button(
            "Enregistrer",
            type="primary",
            on_click=edit_entry,
            args=(entry.entry_id, key),
        )


def render_entry(entry: Entry, prefix: str) -> None:
    """Affiche une entrée dans une carte colorée selon son genre.

    Args:
        entry: Entrée à afficher.
        prefix: Préfixe rendant les clés uniques dans chaque vue.
    """
    key = f"{prefix}-{entry.entry_id}"
    with st.container(border=True, key=f"card-{entry_kind(entry)}-{key}"):
        text_col, actions_col = st.columns(
            [5, 4], vertical_alignment="center"
        )
        text_col.markdown(entry_html(entry), unsafe_allow_html=True)
        with actions_col:
            render_actions(entry, key)


def render_entries(entries: list[Entry], prefix: str, empty: str) -> None:
    """Affiche une liste d'entrées, ou un encadré si elle est vide.

    Args:
        entries: Entrées à afficher.
        prefix: Préfixe des clés des boutons.
        empty: Message affiché si la liste est vide.
    """
    if not entries:
        empty_state(empty)
    for entry in entries:
        render_entry(entry, prefix)


def entry_form(key: str, default_date: date,
               fixed_collection: str | None = None) -> None:
    """Affiche le formulaire d'ajout d'une tâche, d'un événement ou d'une note.

    Args:
        key: Préfixe unique des clés des champs.
        default_date: Date proposée par défaut.
        fixed_collection: Collection imposée ; si ``None``, le formulaire
            propose de choisir une collection.
    """
    with st.form(key, clear_on_submit=True, border=False):
        type_col, signifier_col = st.columns(2)
        type_col.selectbox("Type", list(ENTRY_TYPES), key=f"{key}-type")
        signifier_col.selectbox(
            "Signifiant", list(SIGNIFIERS), key=f"{key}-signifier"
        )
        st.text_input(
            "Nom", key=f"{key}-name", placeholder="Ex. : Réviser l'oral"
        )
        st.text_input("Description (facultative)", key=f"{key}-description")
        date_col, time_col = st.columns(2)
        date_col.date_input(
            "Date", value=default_date, format="DD/MM/YYYY",
            key=f"{key}-date",
        )
        time_col.time_input("Heure", value=time(9, 0), key=f"{key}-time")
        st.checkbox("Événement avec une heure", key=f"{key}-has-time")
        if fixed_collection is None:
            st.selectbox(
                "Collection",
                collection_options(get_journal()),
                key=f"{key}-collection",
            )
        st.form_submit_button(
            "Ajouter",
            type="primary",
            icon=":material/add:",
            on_click=add_entry,
            args=(key, fixed_collection),
        )


def text_version(text: str) -> None:
    """Affiche la version texte (rapid logging) d'une vue.

    Args:
        text: Texte produit par une fonction de ``bujo.display``.
    """
    with st.expander("Version texte (rapid logging)",
                     icon=":material/notes:"):
        st.code(text, language=None)


# ---------------------------------------------------------------------------
# Pages et vues
# ---------------------------------------------------------------------------


def theme_toggle() -> None:
    """Interrupteur du mode nuit, conservé pendant toute la session."""
    st.toggle(":material/dark_mode: Mode nuit", key=DARK_MODE_KEY)


def login_page() -> None:
    """Page d'accueil : connexion ou création d'un compte."""
    with st.container(horizontal=True, horizontal_alignment="right"):
        theme_toggle()
    st.markdown(
        '<div class="bujo-auth"><div class="bujo-logo">📓</div>'
        '<div class="bujo-title">Bullet Journal</div>'
        '<p class="bujo-subtitle">Tâches, événements et notes, au jour le '
        "jour, avec les symboles du rapid logging.</p></div>",
        unsafe_allow_html=True,
    )
    show_message()
    login_tab, register_tab = st.tabs(["Se connecter", "Créer un compte"])
    with login_tab:
        with st.form("login-form", clear_on_submit=True):
            st.text_input("Identifiant", key="login-username")
            st.text_input(
                "Mot de passe", type="password", key="login-password"
            )
            st.form_submit_button(
                "Se connecter",
                type="primary",
                icon=":material/login:",
                width="stretch",
                on_click=login,
            )
    with register_tab:
        with st.form("register-form", clear_on_submit=True):
            st.text_input(
                "Identifiant",
                key="register-username",
                help="Lettres sans accent, chiffres, « - » et « _ ».",
            )
            st.text_input(
                "Mot de passe",
                type="password",
                key="register-password",
                help=f"Au moins {MIN_PASSWORD_LENGTH} caractères.",
            )
            st.text_input(
                "Confirmer le mot de passe",
                type="password",
                key="register-confirm",
            )
            st.text_input(
                "Titre du journal (facultatif)",
                key="register-title",
                placeholder="Journal de …",
            )
            st.form_submit_button(
                "Créer mon compte",
                type="primary",
                icon=":material/person_add:",
                width="stretch",
                on_click=register,
            )
        st.caption(
            ":material/lock: Votre journal est chiffré avec votre mot de "
            "passe : il ne peut pas être récupéré si vous l'oubliez."
        )


def sidebar() -> None:
    """Barre latérale : profil, déconnexion et légende des symboles."""
    user = st.session_state["user"]
    journal = get_journal()
    with st.sidebar:
        st.markdown(
            '<div class="bujo-profile">'
            f'<span class="bujo-avatar">{escape(user[:1].upper())}</span>'
            f'<div><div class="bujo-profile-name">{escape(user)}</div>'
            f'<div class="bujo-profile-title">{escape(journal.title)}'
            "</div></div></div>",
            unsafe_allow_html=True,
        )
        st.button(
            "Se déconnecter",
            key="logout",
            icon=":material/logout:",
            width="stretch",
            on_click=logout,
        )
        theme_toggle()
        st.divider()
        lines = format_legend().splitlines()
        rows = []
        for line in lines[1:]:
            symbol, label = line.split(maxsplit=1)
            text = escape(label.strip("~"))
            if label.startswith("~~"):
                text = f"<s>{text}</s>"
            rows.append(f"<span>{escape(symbol)}</span><span>{text}</span>")
        st.markdown(f"**{lines[0]}**")
        st.markdown(
            f'<div class="bujo-legend">{"".join(rows)}</div>',
            unsafe_allow_html=True,
        )


def header() -> None:
    """En-tête : date du jour, salutation et titre du journal."""
    journal = get_journal()
    user = st.session_state["user"]
    st.markdown(
        '<div class="bujo-hero">'
        f'<p class="bujo-kicker">{escape(day_title(journal.today))}</p>'
        f'<div class="bujo-title">Bonjour, {escape(user)}</div>'
        f'<p class="bujo-subtitle">{escape(journal.title)}</p></div>',
        unsafe_allow_html=True,
    )


def overview() -> None:
    """Indicateurs : tâches du jour et du mois, événements à venir."""
    journal = get_journal()
    today = journal.today
    entries = list(journal.entries.values())
    this_month = [
        entry for entry in entries
        if (entry.log_date.year, entry.log_date.month)
        == (today.year, today.month)
    ]
    tasks = [entry for entry in this_month if isinstance(entry, Task)]
    upcoming = [
        entry for entry in entries
        if isinstance(entry, Event)
        and today <= entry.event_date <= today + timedelta(days=7)
    ]
    columns = st.columns(4)
    columns[0].metric("À faire aujourd'hui",
                      len(journal.get_pending_tasks(today)))
    columns[1].metric(
        "En attente ce mois",
        sum(task.status is TaskStatus.TODO for task in tasks),
    )
    columns[2].metric(
        "Terminées ce mois",
        sum(task.status is TaskStatus.DONE for task in tasks),
    )
    columns[3].metric("Événements (7 j)", len(upcoming))


def day_view() -> None:
    """Vue du jour : entrées du jour choisi, ajout et migration."""
    journal = get_journal()
    day_col, button_col = st.columns([2, 1], vertical_alignment="bottom")
    day = day_col.date_input(
        "Jour", value=journal.today, format="DD/MM/YYYY", key="day"
    )
    daily_log = journal.get_daily_log(day)
    pending = daily_log.get_pending_tasks()
    button_col.button(
        "Migrer au lendemain",
        key="day-migrate-all",
        icon=":material/fast_forward:",
        help="Recopie les tâches à faire de ce jour au lendemain.",
        width="stretch",
        disabled=not pending,
        on_click=run_action,
        args=(lambda: journal.migrate_day(day),
              "Tâches migrées au lendemain."),
    )
    st.subheader(day_title(day))
    st.caption(f"{len(pending)} tâche(s) en attente")
    render_entries(daily_log.entries, "day", "Rien de noté pour ce jour.")
    with st.expander("Ajouter une entrée", icon=":material/add_circle:"):
        entry_form("day-form", day)
    text_version(format_daily_log(daily_log))


def month_view() -> None:
    """Vue du mois : les jours ayant des entrées, et la migration du mois."""
    journal = get_journal()
    year_col, month_col = st.columns(2)
    year = year_col.number_input(
        "Année", min_value=1, max_value=9999, value=journal.today.year,
        step=1, key="month-year",
    )
    month = month_col.selectbox(
        "Mois",
        range(1, 13),
        index=journal.today.month - 1,
        format_func=lambda number: MONTHS[number - 1].capitalize(),
        key="month-month",
    )
    monthly_log = journal.get_monthly_log(int(year), month)
    pending = monthly_log.get_pending_tasks()
    title_col, button_col = st.columns([2, 1], vertical_alignment="bottom")
    title_col.subheader(f"{MONTHS[month - 1].capitalize()} {int(year)}")
    button_col.button(
        "Migrer au mois suivant",
        key="month-migrate-all",
        icon=":material/fast_forward:",
        help="Recopie les tâches à faire de ce mois au 1er du mois suivant.",
        width="stretch",
        disabled=not pending,
        on_click=run_action,
        args=(lambda: journal.migrate_month(int(year), month),
              "Tâches migrées au mois suivant."),
    )
    st.caption(f"{len(pending)} tâche(s) en attente")
    daily_logs = monthly_log.get_daily_logs()
    if not daily_logs:
        empty_state("Aucune entrée ce mois-ci.")
    for day, daily_log in daily_logs.items():
        st.markdown(
            '<div class="bujo-day-title">'
            f"{escape(day_title(day, with_year=False))}</div>",
            unsafe_allow_html=True,
        )
        render_entries(daily_log.entries, "month", "")
    text_version(format_monthly_log(monthly_log))


def collections_view() -> None:
    """Vue des collections : création, contenu et ajout d'entrées."""
    journal = get_journal()
    with st.expander("Nouvelle collection",
                     icon=":material/create_new_folder:",
                     expanded=not journal.collections):
        with st.form("collection-form", clear_on_submit=True, border=False):
            st.text_input("Nom", key="new-collection-name",
                          placeholder="Ex. : Livres à lire")
            st.text_input("Description", key="new-collection-description")
            st.form_submit_button("Créer", type="primary",
                                  on_click=create_collection)
    if not journal.collections:
        empty_state("Aucune collection pour le moment.")
        return
    name = st.selectbox(
        "Collection", sorted(journal.collections), key="collection"
    )
    collection = journal.collections[name]
    st.subheader(collection.name)
    if collection.description:
        st.caption(collection.description)
    entries = journal.get_collection_entries(name)
    render_entries(entries, "collection", "Cette collection est vide.")
    with st.expander("Ajouter une entrée à cette collection",
                     icon=":material/add_circle:"):
        entry_form("collection-entry-form", journal.today, name)
    text_version(format_collection(collection, entries))
    st.button(
        "Supprimer la collection",
        key="collection-delete",
        icon=":material/delete:",
        type="tertiary",
        on_click=run_action,
        args=(lambda: journal.delete_collection(name),
              f"Collection « {name} » supprimée."),
    )


def main() -> None:
    """Construit la page : connexion, ou journal de l'utilisateur connecté."""
    st.set_page_config(page_title="Bullet Journal", page_icon="📓")
    style = STYLE
    if st.session_state.get(DARK_MODE_KEY, False):
        style += DARK_STYLE
    st.markdown(f"<style>{style}</style>", unsafe_allow_html=True)
    if not is_logged_in():
        login_page()
        return
    sidebar()
    header()
    show_message()
    overview()
    day_tab, month_tab, collections_tab = st.tabs(
        [":material/today: Jour", ":material/calendar_month: Mois",
         ":material/folder: Collections"]
    )
    with day_tab:
        day_view()
    with month_tab:
        month_view()
    with collections_tab:
        collections_view()


main()
