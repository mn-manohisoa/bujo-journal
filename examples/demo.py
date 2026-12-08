"""Démonstration complète : écrit aussi les fichiers du dossier ``logs/``.

Lancer depuis la racine du dépôt : ``python examples/demo.py``.
"""

from __future__ import annotations

import sys
import tempfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bujo import (  # noqa: E402
    BujoError,
    Journal,
    PersistenceError,
    Signifier,
    export_daily_log_to_markdown,
    format_daily_log,
    format_legend,
    format_monthly_log,
    load_journal_from_json,
    save_journal_to_json,
    setup_logger,
)


def main() -> None:
    """Déroule un scénario d'utilisation, erreurs volontaires comprises."""
    setup_logger(log_dir=ROOT / "logs")
    journal = Journal("Journal de démonstration")
    today = journal.today

    courses = journal.add_task("Faire les courses", "Lait, pain, œufs")
    rapport = journal.add_task("Rendre le rapport", signifier=Signifier.PRIORITY)
    journal.add_event("Dentiste", today + timedelta(days=2))
    journal.add_note("Idée : essayer le bullet journal", signifier=Signifier.IDEA)

    journal.complete_task(courses.entry_id)
    journal.migrate_task_to_day(rapport.entry_id, today + timedelta(days=1))

    # Erreurs volontaires : elles sont tracées dans logs/error.log.
    for action in (
        lambda: journal.complete_task(courses.entry_id),
        lambda: journal.get_entry("identifiant-inconnu"),
        lambda: journal.add_task("   "),
    ):
        try:
            action()
        except BujoError as exc:
            print(f"Erreur attendue : {exc}")

    print(format_legend(), end="\n\n")
    print(format_daily_log(journal.get_daily_log(today)), end="\n\n")
    print(format_monthly_log(journal.get_monthly_log(today.year, today.month)))

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "journal.json"
        save_journal_to_json(journal, path)
        copy = load_journal_from_json(path)
        print(f"\nJournal rechargé : {len(copy.entries)} entrée(s).")
        export_daily_log_to_markdown(copy.get_daily_log(today), Path(folder) / "jour.md")
        path.write_text("{ ceci n'est pas du JSON", encoding="utf-8")
        try:
            load_journal_from_json(path)
        except PersistenceError as exc:
            print(f"Fichier corrompu détecté : {exc}")


if __name__ == "__main__":
    main()
