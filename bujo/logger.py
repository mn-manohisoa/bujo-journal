"""Configuration de la journalisation de la bibliothèque.

Les modules de la bibliothèque obtiennent leur logger avec
``logging.getLogger(__name__)`` et n'installent aucun gestionnaire :
c'est l'application qui appelle :func:`setup_logger` pour choisir où
écrire les logs.
"""

from _future_ import annotations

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

