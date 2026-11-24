<<<<<<< HEAD
"""Sauvegarde et rechargement du journal en JSON, et export en Markdown.

Sécurité : le format est du JSON pur (jamais ``pickle``, qui peut exécuter
du code au chargement). Les données lues sont validées, la taille du fichier
est limitée, et l'écriture est atomique : un fichier temporaire est écrit
puis renommé, pour ne jamais laisser un journal à moitié écrit.
"""

from __future__ import annotations

from asyncio import Event
import json
import os
import tempfile
import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any 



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


||||||| parent of 4edb1c4 (docs: ajout des docstrings de module sur les fichiers Python)
=======
"""Sauvegarde et rechargement du journal en JSON, et export en Markdown.

Sécurité : le format est du JSON pur (jamais ``pickle``, qui peut exécuter
du code au chargement). Les données lues sont validées, la taille du fichier
est limitée, et l'écriture est atomique : un fichier temporaire est écrit
puis renommé, pour ne jamais laisser un journal à moitié écrit.
"""
>>>>>>> 4edb1c4 (docs: ajout des docstrings de module sur les fichiers Python)
