# Guide d'équipe : projet Python Bullet Journal (bujo)

Équipe : Manohisoa, Joseph, Shems.
Date limite de rendu : **15 décembre 2026 à minuit**.
Référence technique : [`CONTRAT_NOMMAGE.md`](CONTRAT_NOMMAGE.md) (noms,
règles métier, workflow). En cas de doute, il fait foi.

## 1. Le projet en 30 secondes

Un Bullet Journal en Python, en deux parties :

- **la bibliothèque `bujo`**, publiée sur PyPI (`bujo-journal-ing1`) :
  tâches (•), événements (○) et notes (–), cycle de vie des tâches,
  Daily, Monthly et Future Logs, migration, collections, index, recherche,
  sauvegarde JSON, export Markdown, comptes protégés par mot de passe et
  journaux chiffrés ;
- **l'interface web** Streamlit (`app/streamlit_app.py`) : création de
  compte, connexion, vues Jour, Mois et Collections, modification des
  entrées, mode nuit.

Le tout avec tests (couverture supérieure à 90 %), documentation Sphinx,
logs, CI à chaque push et publication automatique sur PyPI à chaque tag.

## 2. Où nous en sommes

| Niveau | Contenu | Statut |
|---|---|---|
| 1 | Tâches : ajouter, terminer, supprimer, lister les tâches en cours. Cycle de vie. Trois types d'entrées. | ✅ Fait |
| 2 | Daily et Monthly Logs, migration jour et mois, signifiants, affichage avec symboles | ✅ Fait |
| 3 | Future Log, index et collections, JSON, export Markdown, recherche, couverture supérieure à 90 % | ✅ Fait |
| Bonus | Package, TestPyPI puis PyPI, pipeline CD sur tags | ✅ Fait : 0.1.0 sur TestPyPI, puis 0.1.1, 1.0.0 et 1.0.1 sur PyPI |
| Plus loin | Docker, chiffrement, interface graphique | ✅ Fait |
| Plus loin | Interface en ligne de commande | Non fait (remplacée par l'interface web) |
| Plus loin | Assistant de migration | En partie : migration groupée du jour (`migrate_day`) et du mois (`migrate_month`), avec un bouton dans l'interface |

Versions publiées : 0.1.0 (TestPyPI), puis `v0.1.1`, `v1.0.0` et `v1.0.1`
(détail dans
[`CHANGELOG.md`](CHANGELOG.md)). Depuis la 1.0.1, `dev` contient en plus la
modification des entrées (bouton crayon) et le nouveau README.

## 3. Qui a fait quoi

### Manohisoa : infrastructure, sauvegarde, sécurité, CI/CD

- Création du dépôt, protections de `main` et `dev`, configuration
  (`requirements.txt`, `environment.yml`, `.flake8`, `.pydocstyle`,
  `.gitignore`, `pyproject.toml`).
- CI GitHub Actions (`ci.yml`) : `flake8`, `pydocstyle`, tests sous
  Python 3.10, 3.11 et 3.12 avec seuil de couverture, construction Sphinx.
- `bujo/logger.py`, `bujo/persistence.py`, `tests/conftest.py` et leurs
  tests.
- `bujo/security.py` (`UserStore`, PBKDF2, Fernet) et
  `AuthenticationError`, avec `tests/test_security.py`.
- `examples/demo.py` et les logs de démonstration.
- Packaging PyPI, `Dockerfile`, pipeline CD (`cd.yml`).

### Joseph : modèles, affichage, interface web, documentation

- `bujo/exceptions.py`, `bujo/models.py`, `bujo/display.py` et leurs tests
  (avec l'aide de Manohisoa sur les tests et l'affichage).
- Documentation Sphinx (`docs/`, dont la page sur l'interface).
- Interface web `app/streamlit_app.py` et `tests/test_gui.py` : connexion,
  création de compte, vues, design, mode nuit.
- Correctifs : identifiants dangereux refusés (traversée de chemin),
  installation du paquet dans `cd.yml` avant le contrôle de version.
- `README.md`, `CHANGELOG.md`, `LICENSE`, `py.typed`, publication des
  versions 1.0.0 et 1.0.1.

### Shems : organisation du journal et migration

- `bujo/journal.py` et `tests/test_journal.py` : `Journal`, vues
  `DailyLog`, `MonthlyLog` et `FutureLog`, migrations, `Collection`,
  `Index`, `search`, sérialisation, journalisation des actions.
- `Journal.update_entry` et le bouton « Modifier » de l'interface.

## 4. Travailler ensemble sur GitHub

- **Un propriétaire par fichier** (voir l'arborescence du contrat). Pour
  modifier le fichier d'un autre, on le prévient et on passe par une Pull
  Request.
- **Partir de `dev` à jour** : `git switch dev`, `git pull`, puis
  `git switch -c feat/mon-sujet`.
- **Avant d'ouvrir une PR**, lancer en local :

  ```bash
  pytest --cov=bujo
  flake8 bujo app tests examples
  pydocstyle bujo app tests examples
  ```

- **Pull Request courte et ciblée** vers `dev`, avec un titre explicite et
  une description de ce qui change. Fusion quand la CI est verte.
- **Changer un nom ou une signature du contrat** : on prévient le groupe et
  on met à jour `CONTRAT_NOMMAGE.md` dans la même PR.
- **Toute évolution visible** est ajoutée à `CHANGELOG.md`, dans la
  section « Non publié ».

### Publier une version

1. Dans une PR vers `dev` : passer `__version__` (`bujo/__init__.py`) au
   nouveau numéro et renommer « Non publié » en `[X.Y.Z] - date` dans le
   CHANGELOG.
2. PR de `dev` vers `main`, fusionnée par commit de fusion.
3. Sur `main` à jour : `git tag -a vX.Y.Z -m "Version X.Y.Z"` puis
   `git push origin vX.Y.Z`.
4. Suivre le workflow CD dans l'onglet Actions, puis vérifier la page PyPI.

## 5. Chronologie

| Dates | Étape | Ce qui a été fait |
|---|---|---|
| 14 nov | **0. Mise en place** | Dépôt, contrat, guide, arborescence. |
| 21 au 27 nov | **1. Fondations** | Exceptions, modèles, persistance, première CI, configuration Sphinx. |
| 1er déc | **2. Assemblage** | Journal, logger, persistance, affichage et démo fusionnés dans `dev`. CI complète. |
| 2 au 5 déc | **3. Bonus** | Packaging, Docker, CD (0.1.0 sur TestPyPI, `v0.1.1` sur PyPI), interface Streamlit, comptes chiffrés. |
| 8 déc | **4. Finitions** | Nouvelle interface (connexion, design, mode nuit), correctif de sécurité, README, CHANGELOG, licence. Publication de `v1.0.0` et `v1.0.1`. |
| 11 au 13 déc | **5. Derniers ajouts** | Modification des entrées, README réécrit avec captures, contrat et guide mis à jour. |
| 13 au 15 déc | **6. Vérification et rendu** | Clone neuf, environnement vierge, tests, documentation, CI verte, logs présents. Envoi du lien. |

## 6. Avant le rendu

- [ ] Fusionner `dev` dans `main` (modification des entrées, README, contrat
  et guide). Publier une `v1.1.0` si on veut ces nouveautés sur PyPI.
- [ ] Clone neuf, `pip install -e ".[dev]"`, puis `pytest --cov=bujo`,
  `flake8`, `pydocstyle` et `sphinx-build -W -b html docs docs/_build/html`.
- [ ] Lancer `python examples/demo.py` et vérifier `logs/debug.log` et
  `logs/error.log`.
- [ ] Lancer l'interface (`streamlit run app/streamlit_app.py`) : créer un
  compte, ajouter, modifier, migrer, se déconnecter et se reconnecter.
- [ ] CI verte sur `main`, envoi du lien du dépôt.

## 7. Règles d'or

1. **Typer et documenter chaque fonction** : type hints et docstring
   (Google). Sans cela, la CI bloque la fusion.
2. **Chacun écrit les tests de son code** en même temps que le code, cas
   d'erreur compris.
3. **Jamais de push sur `main` ni sur `dev`** : branche, Pull Request, CI
   verte.
4. **Identifiant unique** : deux tâches peuvent avoir le même nom, on
   utilise toujours `entry_id`.
5. **Pas de règle métier dans l'interface** : elle passe par la
   bibliothèque.
6. **Jamais de secret dans le dépôt** : les jetons PyPI vivent dans les
   secrets GitHub, les mots de passe ne sont jamais écrits en clair.
7. **Chacun doit pouvoir expliquer tout le code**, y compris celui des deux
   autres.
