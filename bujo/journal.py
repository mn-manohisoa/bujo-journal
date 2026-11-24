"""Organisation du journal : logs, collections, index et classe :class:`Journal`.

Principe de conception : le :class:`Journal` est le **seul propriétaire** des
entrées (dictionnaire ``entry_id -> Entry``). :class:`DailyLog`,
:class:`MonthlyLog` et :class:`FutureLog` sont des vues construites à la
demande, et le rattachement à une collection est porté par
``Entry.collection``. Il n'existe donc qu'une seule copie de chaque donnée,
ce qui évite les doublons et les désynchronisations.
"""
