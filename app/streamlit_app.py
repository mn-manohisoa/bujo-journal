"""Interface graphique Streamlit du Bullet Journal.

Lancement depuis la racine du dépôt::

    streamlit run app/streamlit_app.py

L'interface propose trois vues : le jour, le mois et les collections.
Le journal est sauvegardé en JSON après chaque action, dans le fichier
indiqué par la variable d'environnement ``BUJO_JOURNAL`` (par défaut
``bujo_journal.json`` dans le dossier personnel de l'utilisateur).
"""

from __future__ import annotations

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
    Journal,
    Signifier,
    Task,
    TaskStatus,
    format_entry,
    format_legend,
    format_monthly_log,
    load_journal_from_json,
    save_journal_to_json,
)
from bujo.models import MONTHS, WEEKDAYS  # noqa: E402

#: Fichier de sauvegarde utilisé si ``BUJO_JOURNAL`` n'est pas défini.
DEFAULT_PATH: Path = Path.home() / "bujo_journal.json"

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

#: Choix « pas de collection » dans les listes déroulantes.
NO_COLLECTION: str = "(aucune)"

#: Caractères Markdown à neutraliser dans le texte affiché.
MARKDOWN_SPECIALS: str = "\\`*_[]<>#|"


# ---------------------------------------------------------------------------
# État de l'application
# ---------------------------------------------------------------------------


def journal_path() -> Path:
    """Donne le chemin du fichier JSON du journal.

    Returns:
        Le chemin lu dans ``BUJO_JOURNAL``, sinon ``DEFAULT_PATH``.
    """
    return Path(os.environ.get("BUJO_JOURNAL", DEFAULT_PATH))


def get_journal() -> Journal:
    """Renvoie le journal de la session, en le chargeant au premier appel.

    Si le fichier n'existe pas encore, un journal vide est créé. S'il est
    illisible, un journal vide est utilisé et un message d'erreur est
    affiché, sans écraser le fichier tant que l'utilisateur n'agit pas.

    Returns:
        Le journal partagé par toutes les vues de la session.
    """
    if "journal" not in st.session_state:
        path = journal_path()
        journal = Journal()
        if path.exists():
            try:
                journal = load_journal_from_json(path)
            except BujoError as exc:
                set_message("error", f"Chargement impossible : {exc}")
        st.session_state["journal"] = journal
    return st.session_state["journal"]


def set_message(kind: str, text: str) -> None:
    """Mémorise un message à afficher en haut de la page.

    Args:
        kind: ``"success"`` ou ``"error"``.
        text: Texte du message.
    """
    st.session_state["message"] = (kind, text)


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
        save_journal_to_json(get_journal(), journal_path())
    except BujoError as exc:
        set_message("error", str(exc))
    else:
        set_message("success", success)


def show_message() -> None:
    """Affiche puis oublie le dernier message mémorisé."""
    message = st.session_state.pop("message", None)
    if message is None:
        return
    kind, text = message
    if kind == "error":
        st.error(text)
    else:
        st.success(text)


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------


def escape_markdown(text: str) -> str:
    """Neutralise les caractères Markdown, sauf le barré ``~~``.

    Args:
        text: Texte brut.

    Returns:
        Le texte à afficher tel quel avec ``st.markdown``.
    """
    for char in MARKDOWN_SPECIALS:
        text = text.replace(char, f"\\{char}")
    return text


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


def collection_options(journal: Journal) -> list[str]:
    """Liste les choix de collection pour une liste déroulante.

    Args:
        journal: Journal affiché.

    Returns:
        ``NO_COLLECTION`` suivi des noms de collections triés.
    """
    return [NO_COLLECTION, *sorted(journal.collections)]


# ---------------------------------------------------------------------------
# Actions (appelées par les boutons)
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


def render_entry(entry: Entry, prefix: str) -> None:
    """Affiche une entrée avec ses boutons d'action.

    Une tâche à faire propose : terminer, abandonner, migrer, planifier.
    Toute entrée peut être supprimée.

    Args:
        entry: Entrée à afficher.
        prefix: Préfixe rendant les clés des boutons uniques par vue.
    """
    journal = get_journal()
    key = f"{prefix}-{entry.entry_id}"
    text_col, actions_col = st.columns([3, 2])
    with text_col:
        st.markdown(escape_markdown(format_entry(entry)))
        if entry.description:
            st.caption(entry.description)
    with actions_col:
        buttons = st.columns(5)
        pending = isinstance(entry, Task) and entry.status is TaskStatus.TODO
        if pending:
            buttons[0].button(
                "×",
                key=f"{key}-done",
                help="Terminer",
                on_click=run_action,
                args=(lambda: journal.complete_task(entry.entry_id),
                      "Tâche terminée."),
            )
            buttons[1].button(
                "⊘",
                key=f"{key}-abandon",
                help="Abandonner",
                on_click=run_action,
                args=(lambda: journal.abandon_task(entry.entry_id),
                      "Tâche abandonnée."),
            )
            # Les libellés sont du Markdown : « > » seul serait une citation.
            # Chaque menu contient un formulaire : choisir la date ne
            # relance pas la page, donc le menu reste ouvert.
            with buttons[2].popover("\\>", help="Migrer vers un autre jour"):
                with st.form(f"{key}-migrate-form", border=False):
                    st.date_input(
                        "Nouveau jour",
                        value=entry.log_date + timedelta(days=1),
                        key=f"{key}-migrate-date",
                    )
                    st.form_submit_button(
                        "Migrer",
                        on_click=migrate_to_day,
                        args=(entry.entry_id, f"{key}-migrate-date"),
                    )
            with buttons[3].popover("\\<", help="Planifier dans un mois"):
                with st.form(f"{key}-schedule-form", border=False):
                    st.date_input(
                        "Mois visé",
                        value=journal.today + timedelta(days=31),
                        key=f"{key}-schedule-date",
                    )
                    st.form_submit_button(
                        "Planifier",
                        on_click=schedule_to_month,
                        args=(entry.entry_id, f"{key}-schedule-date"),
                    )
        buttons[4].button(
            "🗑",
            key=f"{key}-delete",
            help="Supprimer",
            on_click=run_action,
            args=(lambda: journal.delete_entry(entry.entry_id),
                  "Entrée supprimée."),
        )


def render_entries(entries: list[Entry], prefix: str) -> None:
    """Affiche une liste d'entrées, ou un message si elle est vide.

    Args:
        entries: Entrées à afficher.
        prefix: Préfixe des clés des boutons.
    """
    if not entries:
        st.caption("Aucune entrée.")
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
    with st.form(key, clear_on_submit=True):
        type_col, signifier_col = st.columns(2)
        type_col.selectbox("Type", list(ENTRY_TYPES), key=f"{key}-type")
        signifier_col.selectbox(
            "Signifiant", list(SIGNIFIERS), key=f"{key}-signifier"
        )
        st.text_input("Nom", key=f"{key}-name")
        st.text_input("Description (facultative)", key=f"{key}-description")
        date_col, time_col = st.columns(2)
        date_col.date_input("Date", value=default_date, key=f"{key}-date")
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
            on_click=add_entry,
            args=(key, fixed_collection),
        )


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------


def day_view() -> None:
    """Vue du jour : entrées du jour choisi, ajout et migration."""
    journal = get_journal()
    day = st.date_input("Jour", value=journal.today, key="day")
    daily_log = journal.get_daily_log(day)
    st.subheader(day_title(day))
    st.metric("Tâches en attente", len(daily_log.get_pending_tasks()))
    render_entries(daily_log.entries, "day")
    st.button(
        "Migrer les tâches en attente au lendemain",
        key="day-migrate-all",
        disabled=not daily_log.get_pending_tasks(),
        on_click=run_action,
        args=(lambda: journal.migrate_day(day),
              "Tâches migrées au lendemain."),
    )
    with st.expander("Ajouter une entrée"):
        entry_form("day-form", day)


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
    st.subheader(f"{MONTHS[month - 1].capitalize()} {int(year)}")
    st.metric("Tâches en attente", len(monthly_log.get_pending_tasks()))
    daily_logs = monthly_log.get_daily_logs()
    if not daily_logs:
        st.caption("Aucune entrée ce mois-ci.")
    for day, daily_log in daily_logs.items():
        st.markdown(f"**{day_title(day, with_year=False)}**")
        render_entries(daily_log.entries, "month")
    st.button(
        "Migrer les tâches en attente au mois suivant",
        key="month-migrate-all",
        disabled=not monthly_log.get_pending_tasks(),
        on_click=run_action,
        args=(lambda: journal.migrate_month(int(year), month),
              "Tâches migrées au mois suivant."),
    )
    with st.expander("Version texte (rapid logging)"):
        st.code(format_monthly_log(monthly_log), language=None)


def collections_view() -> None:
    """Vue des collections : création, contenu et ajout d'entrées."""
    journal = get_journal()
    with st.expander("Nouvelle collection"):
        with st.form("collection-form", clear_on_submit=True):
            st.text_input("Nom", key="new-collection-name")
            st.text_input("Description", key="new-collection-description")
            st.form_submit_button("Créer", on_click=create_collection)
    if not journal.collections:
        st.caption("Aucune collection pour le moment.")
        return
    name = st.selectbox(
        "Collection", sorted(journal.collections), key="collection"
    )
    collection = journal.collections[name]
    st.subheader(collection.name)
    if collection.description:
        st.caption(collection.description)
    render_entries(journal.get_collection_entries(name), "collection")
    with st.expander("Ajouter une entrée à cette collection"):
        entry_form("collection-entry-form", journal.today, name)
    st.button(
        "Supprimer la collection",
        key="collection-delete",
        on_click=run_action,
        args=(lambda: journal.delete_collection(name),
              f"Collection « {name} » supprimée."),
    )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------


def main() -> None:
    """Construit la page : barre latérale, messages et trois onglets."""
    st.set_page_config(page_title="Bullet Journal", page_icon="📓")
    journal = get_journal()
    with st.sidebar:
        st.title("📓 Bullet Journal")
        st.caption(f"Fichier : {journal_path()}")
        # Une ligne Markdown par symbole : le barré ~~ s'affiche vraiment.
        legend = format_legend().splitlines()
        st.subheader(legend[0])
        st.markdown(
            "  \n".join(escape_markdown(line.strip()) for line in legend[1:])
        )
    st.title(journal.title)
    show_message()
    day_tab, month_tab, collections_tab = st.tabs(
        ["Jour", "Mois", "Collections"]
    )
    with day_tab:
        day_view()
    with month_tab:
        month_view()
    with collections_tab:
        collections_view()


main()
