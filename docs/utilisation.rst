Utilisation
===========

Cette page présente les objets de base du journal. Le scénario complet
(journal, migrations, sauvegarde) est disponible dans
``examples/demo.py``.

Créer des entrées
-----------------

.. code-block:: python

   from datetime import date, time

   from bujo.models import Event, Note, Signifier, Task

   task = Task("Rendre le projet", log_date=date(2026, 12, 14),
               signifier=Signifier.PRIORITY)
   event = Event("Soutenance", date(2026, 12, 15), event_time=time(9, 30))
   note = Note("Penser à relire le contrat")

   print(task.symbol, task.name)    # • Rendre le projet
   print(event.symbol, event.name)  # ○ Soutenance

Chaque entrée reçoit un identifiant unique ``entry_id`` : deux tâches
peuvent porter le même nom, on les désigne toujours par leur identifiant.

Faire évoluer une tâche
-----------------------

Une tâche part de l'état ``TODO``. Les états ``DONE``, ``ABANDONED``,
``MIGRATED`` et ``SCHEDULED`` sont finaux : toute nouvelle action lève
:class:`~bujo.exceptions.InvalidStateTransitionError`.

.. code-block:: python

   from bujo.exceptions import InvalidStateTransitionError

   task.complete()
   print(task.symbol, task.is_pending)  # × False

   try:
       task.abandon()
   except InvalidStateTransitionError as exc:
       print(exc)  # Transition interdite : done -> abandoned.

La migration d'une tâche (création de la nouvelle tâche à la date cible et
liens ``migrated_to`` / ``migrated_from``) est réalisée par le ``Journal``.

Sérialiser une entrée
---------------------

.. code-block:: python

   from bujo.models import Entry

   data = event.to_dict()       # dictionnaire compatible JSON
   copy = Entry.from_dict(data) # reconstruit un Event grâce à la clé "type"
   assert copy == event         # égalité fondée sur entry_id

Intercepter les erreurs
-----------------------

Toutes les erreurs métier héritent de :class:`~bujo.exceptions.BujoError` :

.. code-block:: python

   from bujo.exceptions import BujoError

   try:
       Task("   ")
   except BujoError as exc:
       print(f"Erreur : {exc}")
