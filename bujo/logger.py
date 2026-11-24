"""Configuration de la journalisation de la bibliothèque.

Les modules de la bibliothèque obtiennent leur logger avec
``logging.getLogger(__name__)`` et n'installent aucun gestionnaire :
c'est l'application qui appelle :func:`setup_logger` pour choisir où
écrire les logs.
"""
