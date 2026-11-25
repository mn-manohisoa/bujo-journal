"""Configuration de la journalisation de la bibliothèque.

Les modules de la bibliothèque obtiennent leur logger avec
``logging.getLogger(__name__)`` et n'installent aucun gestionnaire :
c'est l'application qui appelle :func:`setup_logger` pour choisir où
écrire les logs.
"""

from __future__ import annotations

import logging
from pathlib import Path

from bujo.exceptions import PersistenceError

#: Nom du fichier qui reçoit tous les messages (niveau DEBUG et supérieur)
DEBUG_LOG_NAME = "debug.log"

#: Nom du fichier qui reçoit les messages d'erreur (niveau ERROR et CRITICAL)
ERROR_LOG_NAME = "error.log"

#: Format commun des deux fichiers. 
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

#: Attribut posé sur nos gestionnaires pour les retrouver et les remplacer. 
_MARKER = "_bujo_handler"


def setup_logger(name: str = "bujo", log_dir: str | Path = "logs") -> logging.Logger:
    """ Configure et retourne le logger de la bibliothèque.
    
    Deux fichiers sont écrits dans ``log_dir`` : ``debug.log`` (tous les
    messages) et ``error.log`` (ERROR et CRITICAL uniquement). La fonction
    peut être appelée plusieurs fois sans dupliquer les lignes : les
    gestionnaires installés lors d'un appel précédent sont remplacés.

    Args:
        name: nom du logger (par défaut ``bujo``)
        log_dir: dossier des fichiers de log (créé s'il n'existe pas).

    Returns:
        Le logger configuré.
    
    Raises:
        PersistenceError: si le dossier ou les fichiers de log sont inaccessibles.
    """

    directory = Path(log_dir)
    try:
        directory.mkdir(parents=True, exist_ok=True)
        debug_handler = logging.FileHandler(directory / DEBUG_LOG_NAME, encoding="utf-8")
        error_handler = logging.FileHandler(directory / ERROR_LOG_NAME, encoding="utf-8")
    except OSError as exc:
        raise PersistenceError(
            f"Impossible de configurer les logs dans {directory} : {exc}"
        ) from exc

    formatter = logging.Formatter(LOG_FORMAT)
    debug_handler.setLevel(logging.DEBUG)
    error_handler.setLevel(logging.ERROR)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    for old in [h for h in logger.handlers if getattr(h, _MARKER, False)]:
        logger.removeHandler(old)
        old.close()
    for handler in (debug_handler, error_handler):
        handler.setFormatter(formatter)
        setattr(handler, _MARKER, True)
        logger.addHandler(handler)
    return logger