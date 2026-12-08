"""Exceptions personnalisées de la bibliothèque bujo.

Toutes les erreurs « métier » héritent de :class:`BujoError`, ce qui permet
à une application de les intercepter d'un seul coup avec ``except BujoError``.

Example:
    Interception de toute erreur métier lors de la création d'une tâche::

        from bujo.exceptions import BujoError
        from bujo.models import Task

        try:
            task = Task("   ")
        except BujoError as exc:
            print(f"Erreur : {exc}")
"""


class BujoError(Exception):
    """Exception de base pour toutes les erreurs de la bibliothèque bujo.

    Elle n'est jamais levée directement : on lève toujours l'une de ses
    sous-classes, plus précise. Elle sert uniquement à intercepter
    l'ensemble des erreurs métier en un seul ``except``.
    """


class EmptyNameError(BujoError):
    """Levée lorsqu'un nom est vide ou uniquement composé d'espaces.

    Levée aussi lorsque le nom fourni n'est pas une chaîne de caractères,
    notamment par ``validate_name`` et le setter ``Entry.name``.
    """


class InvalidDateError(BujoError):
    """Levée lorsqu'une date, une heure ou une période est invalide.

    Couvre les cas suivants : une valeur qui n'est pas un ``date`` strict
    (un ``datetime`` est refusé), une heure qui n'est pas un ``time``, un
    horodatage qui n'est pas un ``datetime``, ou une date cible de
    migration qui ne respecte pas les règles du contrat.
    """


class EntryNotFoundError(BujoError):
    """Levée lorsqu'un identifiant d'entrée est introuvable.

    Destinée au gestionnaire du journal, lors d'une recherche, d'une
    modification ou d'une suppression par ``entry_id``.
    """


class InvalidStateTransitionError(BujoError):
    """Levée lors d'un changement d'état interdit sur une entrée.

    Une tâche ne peut évoluer que depuis l'état ``TODO`` : toute action
    (``complete``, ``abandon``, ``mark_migrated``, ``mark_scheduled``) sur
    une tâche déjà terminée, abandonnée, migrée ou planifiée lève cette
    erreur. Ces mêmes actions appliquées à un événement ou à une note la
    lèvent aussi.
    """


class CollectionError(BujoError):
    """Levée lorsqu'une collection est inconnue ou déjà existante.

    Destinée au gestionnaire du journal, lors de la création, de la
    consultation ou de la suppression d'une collection.
    """


class PersistenceError(BujoError):
    """Levée lors d'une erreur d'accès ou de format des données.

    Couvre les échecs de lecture ou d'écriture du fichier JSON, les
    dictionnaires corrompus, incomplets ou aux valeurs invalides passés à
    ``from_dict`` (nom vide compris), les types d'entrée inconnus et les
    identifiants invalides.
    """


class AuthenticationError(BujoError):
    """Levée lorsque l'identifiant, le mot de passe ou le déchiffrement échoue.

    Couvre les cas suivants : un identifiant utilisateur inexistant ou déjà
    enregistré, un mot de passe vide ou incorrect, une tentative d'ouverture
    d'un fichier chiffré appartenant à un autre utilisateur, ou un jeton de
    chiffrement altéré.
    """
