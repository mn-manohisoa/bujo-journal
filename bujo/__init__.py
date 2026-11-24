"""bujo : bibliothèque Python de gestion d'un Bullet Journal.

Exemple rapide ::

    from bujo import Journal, format_daily_log

    journal = Journal()
    task = journal.add_task("Faire les courses", "Lait, pain, œufs")
    journal.complete_task(task.entry_id)
    print(format_daily_log(journal.get_daily_log(journal.today)))

Organisation du package :

* :mod:`bujo.models` : entrées (classe abstraite, tâches, événements, notes) ;
* :mod:`bujo.journal` : logs, collections, index et classe Journal ;
* :mod:`bujo.display` : affichage texte avec les symboles du rapid logging ;
* :mod:`bujo.persistence` : sauvegarde JSON et export Markdown ;
* :mod:`bujo.logger` : fichiers de log ;
* :mod:`bujo.exceptions` : exceptions personnalisées.
"""
