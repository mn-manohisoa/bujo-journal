# Guide d'équipe : projet Python Bullet Journal (bujo)

Équipe : Manohisoa, Joseph, Shems.
Date limite de rendu : **15 décembre 2026 à minuit**.
Référence technique : `CONTRAT.md` (noms, règles métier). En cas de doute, il fait foi.

## 1. Le projet en 30 secondes

Nous créons le moteur Python d'un Bullet Journal : une bibliothèque de classes et de fonctions réutilisables, sans interface graphique. Elle doit permettre de :

- créer trois types d'entrées : tâches (•), événements (○), notes (–) ;
- faire évoluer l'état d'une tâche : à faire (•), terminée (×), migrée (>), planifiée (<), abandonnée (barrée) ;
- ranger les entrées par jour, par mois, dans le futur ou dans des collections ;
- migrer les tâches non terminées (geste central de la méthode) ;
- sauvegarder et recharger le journal en JSON, avec tests, documentation, logs et vérifications automatiques sur GitHub.

## 2. Ce que nous visons

| Niveau | Contenu | Statut |
|---|---|---|
| 1 | Tâches : ajouter, terminer, supprimer, lister les tâches en cours. Cycle de vie. Trois types d'entrées. | **Obligatoire** |
| 2 | Daily et Monthly Logs, migration jour et mois, signifiants, affichage avec symboles | **Obligatoire** |
| 3 | Future Log, index et collections, JSON, export Markdown, recherche, couverture de tests supérieure à 90 % | Visé, à faire si le temps le permet |
| Bonus | Package, TestPyPI puis PyPI, pipeline CD sur tags | Optionnel |
| Plus loin | Interface en ligne de commande, Docker, assistant de migration, chiffrement | Optionnel |

On termine un niveau (code, tests, documentation) avant de commencer le suivant. Un niveau propre et complet vaut mieux qu'un niveau supérieur inachevé.

## 3. Répartition

Trois blocs indépendants : chacun travaille dans ses propres fichiers, sur sa propre branche, puis on assemble par Pull Requests. Comme personne ne touche aux fichiers des autres, les conflits de fusion sont rares.

### Manohisoa : infrastructure, sauvegarde, logs, CI/CD (branche `feat/persistence`)

Fichiers : `bujo/persistence.py`, `bujo/logger.py`, `tests/conftest.py`, `tests/test_persistence.py`, `tests/test_logger.py`, `examples/demo.py`, `.github/workflows/ci.yml`, `README.md`, `requirements.txt`, `environment.yml`, `pyproject.toml`, `.flake8`, `.pydocstyle`, `.gitignore`.

- [ ] Créer le dépôt GitHub avec l'arborescence du contrat, `.gitignore` (sans ignorer `logs/`), `requirements.txt`, `environment.yml`, `.flake8`, `.pydocstyle`, `pyproject.toml`, `CONTRAT.md`, `GUIDE_EQUIPE.md`.
- [ ] Protéger `main` sur GitHub (CI obligatoire, une relecture) et inviter Joseph et Shems.
- [ ] Écrire `tests/conftest.py` : date du jour fixe et fixture `journal`.
- [ ] CI GitHub Actions (`ci.yml`), à chaque push : `flake8`, `pydocstyle`, `pytest --cov=bujo` avec seuil de 90 %, construction Sphinx.
- [ ] `bujo/logger.py` : `setup_logger`, fichiers `logs/debug.log` et `logs/error.log`. Tests dans `tests/test_logger.py`.
- [ ] `bujo/persistence.py` : `save_journal_to_json`, `load_journal_from_json` (sans `pickle`), `export_daily_log_to_markdown`, `export_monthly_log_to_markdown`. Tests dans `tests/test_persistence.py`, fichiers invalides compris.
- [ ] `examples/demo.py` : scénario d'utilisation qui produit les fichiers de `logs/`.
- [ ] `README.md` : installation, exécution, utilisation, exemple d'API.
- [ ] Livraison : logs de démonstration présents dans `logs/`, tag de version.
- [ ] Optionnel : package, TestPyPI puis PyPI, workflow CD sur tags (jeton dans les secrets GitHub), interface en ligne de commande, Dockerfile.

### Joseph : objets et règles métier, affichage, documentation (branches `feat/models` et `feat/display`)

Fichiers : `bujo/exceptions.py`, `bujo/models.py`, `bujo/display.py`, `tests/test_models.py`, `tests/test_display.py`, `docs/`.

- [ ] **En premier (jalon 1)** : publier un squelette de `exceptions.py` et `models.py` (classes et signatures conformes au contrat, corps provisoires) pour débloquer Shems et Manohisoa.
- [ ] `bujo/exceptions.py` : `BujoError` et ses 6 exceptions (`EmptyNameError`, `InvalidDateError`, `EntryNotFoundError`, `InvalidStateTransitionError`, `CollectionError`, `PersistenceError`).
- [ ] `bujo/models.py` : enums, fonctions de validation, `Entry` (`to_dict`, `from_dict`), `Task` (table `ALLOWED_TRANSITIONS`, `complete`, `abandon`, `mark_migrated`, `mark_scheduled`), `Event`, `Note`.
- [ ] `tests/test_models.py` : chaque création, chaque transition autorisée et interdite, chaque erreur de validation, aller-retour `to_dict` / `from_dict`.
- [ ] `bujo/display.py` : `format_entry`, `format_daily_log`, `format_monthly_log`, `format_collection`, `format_legend`. Tests dans `tests/test_display.py`.
- [ ] Documentation Sphinx dans `docs/` (génération sans avertissement).
- [ ] Optionnel : chiffrement de la sauvegarde.

### Shems : organisation du journal et migration (branche `feat/journal`)

Fichiers : `bujo/journal.py`, `tests/test_journal.py`.

- [ ] Niveau 1 : `Journal`, `add_task`, `add_event`, `add_note`, `get_entry`, `complete_task`, `abandon_task`, `delete_entry`, `get_pending_tasks`.
- [ ] Niveau 2 : vues `DailyLog` et `MonthlyLog`, `migrate_task_to_day`, `migrate_task_to_month`, `migrate_day`, `migrate_month`, signifiants.
- [ ] Niveau 3 : `FutureLog` et `schedule_task_to_future`, `Collection`, `Index`, méthodes de collection, `search`, `to_dict` et `from_dict` du journal.
- [ ] `tests/test_journal.py` : ajout, suppression, cycle de vie, migration (dates invalides et notes comprises), vues, recherche, collections.
- [ ] Journalisation de chaque action et de chaque échec métier.
- [ ] Optionnel : assistant de migration de fin de mois.

## 4. GitHub : travailler ensemble sans conflits

- **Un propriétaire par fichier.** Les fichiers partagés (`bujo/__init__.py`, `CONTRAT.md`, `README.md`) ne changent que par une Pull Request dédiée, annoncée au groupe.
- **Une branche par sujet** : `feat/models`, `feat/display`, `feat/journal`, `feat/persistence`, puis `fix/...`, `test/...`, `docs/...`.
- **Avant d'ouvrir une PR** : `git pull --rebase origin main`, lancer `pytest`, `flake8` et `pydocstyle` en local.
- **Pull Request courte et ciblée**, avec un titre explicite et une description de ce qui change. Une relecture par un autre membre (Manohisoa relit Joseph, Joseph relit Shems, Shems relit Manohisoa), puis fusion quand la CI est verte.
- **Ordre de fusion** : `exceptions.py` et `models.py` d'abord (squelette puis version complète), puis `journal.py` et `persistence.py`, puis `display.py`. Les autres rebasent sur `main` après chaque fusion.
- **Commits** courts et préfixés : `feat:`, `fix:`, `test:`, `docs:`, `chore:`.
- **Changer un nom ou une signature du contrat** : on prévient le groupe et on met à jour `CONTRAT.md` dans la même PR.
- **Tags** : `v0.1.0` pour la première version stable assemblée, puis `v1.0.0` pour le rendu.

## 5. Feuille de route

| Dates | Étape | Contenu |
|---|---|---|
| 14 au 17 nov | **0. Mise en place** | Lecture des ressources sur le Bullet Journal, accord sur le vocabulaire et sur `CONTRAT.md`. Manohisoa crée le dépôt, la CI de base et les protections. Chacun crée sa branche. |
| 18 au 27 nov | **1. Niveau 1** | Joseph livre le squelette (dès le 18 ou 19) puis les modèles complets et testés. Shems et Manohisoa avancent en parallèle sur le contrat. Fusion de `models.py` en premier. |
| 28 nov au 6 déc | **2. Niveau 2** | Daily et Monthly Logs, migration, signifiants, affichage, logs. Premier assemblage sur `main` par Pull Requests, vérifié avec `examples/demo.py`. |
| 7 au 12 déc | **3. Niveau 3 et finitions** | Selon le temps : Future Log, collections, index, JSON, Markdown, recherche, couverture supérieure à 90 %, Sphinx. Bonus PyPI en dernier. **Gel du code le 12 déc.** |
| 13 au 15 déc | **4. Vérification et rendu** | Clone neuf du dépôt, environnement vierge, tests, documentation, CI verte, logs présents. Envoi du lien (visée : le 14 au soir). |

Si une étape prend du retard, on réduit le contenu du niveau suivant, jamais la qualité du niveau en cours.

## 6. Règles d'or

1. **Typer et documenter chaque fonction** : type hints et docstring (Google). Sans cela, la CI bloque la fusion.
2. **Chacun écrit les tests de son code** en même temps que le code, cas d'erreur compris.
3. **Jamais de commit sur `main`** : branche, Pull Request, relecture par un autre membre, CI verte.
4. **Identifiant unique** : deux tâches peuvent avoir le même nom, on utilise toujours `entry_id`.
5. **Ne pas casser le contrat** : voir section 4.
6. **Chacun doit pouvoir expliquer tout le code**, y compris celui des deux autres.
