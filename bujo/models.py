"""Modèle objet du Bullet Journal : entrées, tâches, événements et notes.

Le module contient :

* les énumérations :class:`EntryType`, :class:`TaskStatus` et :class:`Signifier` ;
* la classe abstraite :class:`Entry`, base commune des trois types d'entrées ;
* les classes dérivées :class:`Task`, :class:`Event` et :class:`Note`.

Toute la validation (nom vide, date invalide, transition d'état interdite)
est faite ici, pour qu'aucune entrée invalide ne puisse exister.
"""

