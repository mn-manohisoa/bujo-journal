"""Exceptions personnalisées de la bibliothèque bujo.

Toutes les erreurs « métier » héritent de :class:`BujoError`, ce qui permet
à une application de les intercepter d'un seul coup avec ``except BujoError``.
"""


class BujoError(Exception):
    """Exception de base pour toutes les erreurs de la bibliothèque bujo."""


class EmptyNameError(BujoError):
    """Levée lorsqu'un nom est vide ou uniquement composé d'espaces."""


class InvalidDateError(BujoError):
    """Levée lorsqu'une date, une heure ou une période est invalide."""


class EntryNotFoundError(BujoError):
    """Levée lorsqu'un identifiant d'entrée est introuvable."""


class InvalidStateTransitionError(BujoError):
    """Levée lors d'un changement d'état interdit sur une entrée."""


class CollectionError(BujoError):
    """Levée lorsqu'une collection est inconnue ou déjà existante."""


class PersistenceError(BujoError):
    """Levée lors d'une erreur d'accès ou de format des données."""
