# Guide d'équipe : projet Python Bullet Journal (bujo)

Équipe : Manohisoa MBELO NDRIAMANAMPY, Joseph KOUTO-MESSAN, Shems BOUDJEBINA.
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
(détail dans [`CHANGELOG.md`](CHANGELOG.md)). Depuis la 1.0.1, `dev` contient
en plus la modification des entrées (bouton crayon) et le nouveau README.

## 3. Règles d'or de l'équipe

1. **Respecter le contrat technique** : toute classe, signature, exception
   ou format de log doit être strictement conforme à [`CONTRAT_NOMMAGE.md`](CONTRAT_NOMMAGE.md).
2. **Typer et documenter chaque fonction** : type hints et docstring
   (Google). Sans cela, la CI bloque la fusion.
3. **Chacun écrit les tests de son code** en même temps que le code, cas
   d'erreur compris, en maintenant une couverture supérieure à 90 %.
4. **Jamais de push direct sur `main` ni sur `dev`** : chaque évolution passe
   par une branche dédiée (`feat/...`, `docs/...`, `fix/...`), une Pull
   Request relue et une CI au vert.
5. **Conserver l'historique d'équipe** : toujours fusionner les Pull Requests
   avec **Create a merge commit** (jamais *squash* ni *rebase*) afin de
   préserver la traçabilité des commits de chaque membre.
6. **Identifiant unique** : deux tâches peuvent avoir le même nom, on
   utilise toujours `entry_id`.
7. **Pas de règle métier dans l'interface** : elle passe par la
   bibliothèque.
8. **Protéger les secrets et données locales** : les jetons PyPI vivent
   uniquement dans les *Secrets* GitHub, les mots de passe ne sont jamais
   écrits en clair, et le dossier `data/` est ignoré dans `.gitignore` et
   `.dockerignore`.

## 4. Qui a fait quoi

### Documents de cadrage communs (mis en place par toute l'équipe)

- `CONTRAT_NOMMAGE.md` : architecture, signatures, conventions PEP 8 et règles métier.
- `GUIDE_EQUIPE.md` : organisation Git, workflow, règles d'or et suivi de l'avancement.
- `bujo/__init__.py` : point d'entrée public du package et source unique de vérité pour `__version__`.

### Manohisoa MBELO NDRIAMANAMPY : infrastructure, sauvegarde, sécurité, CI/CD, documentation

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
- Documentation `README.md`.

### Joseph KOUTO-MESSAN : modèles, affichage, interface web, documentation

- `bujo/exceptions.py`, `bujo/models.py`, `bujo/display.py` et leurs tests
  (avec l'aide de Manohisoa sur les tests et l'affichage).
- Documentation Sphinx (`docs/`, dont la page sur l'interface).
- Interface web `app/streamlit_app.py` et `tests/test_gui.py` : connexion,
  création de compte, vues, design, mode nuit.
- Correctifs : identifiants dangereux refusés (traversée de chemin),
  installation du paquet dans `cd.yml` avant le contrôle de version.
- `CHANGELOG.md`, `LICENSE`, `py.typed`, publication des
  versions 1.0.0 et 1.0.1.

### Shems BOUDJEBINA : organisation du journal et migration

- `bujo/journal.py` et `tests/test_journal.py` : `Journal`, vues
  `DailyLog`, `MonthlyLog` et `FutureLog`, migrations, `Collection`,
  `Index`, `search`, sérialisation, journalisation des actions.
- `Journal.update_entry` et le bouton « Modifier » de l'interface.

## 5. Travailler ensemble sur GitHub

### Branches et cycle de travail

```bash
# 1. Créer une branche à jour depuis dev
git checkout dev
git pull origin dev
git checkout -b feat/ma-fonctionnalite

# 2. Vérifier le style, les docstrings et les tests avant de commiter
flake8 bujo app tests examples
pydocstyle bujo app tests examples
pytest --cov=bujo

# 3. Commiter en français selon Conventional Commits
git add <fichiers>
git commit -m "feat(module): description claire à l'impératif"
git push -u origin feat/ma-fonctionnalite

  ```

### Préfixes de commits autorisés

| Préfixe | Usage | Exemple |
|:---|:---|:---|
| `feat:` | Nouvelle fonctionnalité | `feat(security): ajoute le chiffrement Fernet` |
| `fix:` | Correction d'un bug | `fix(journal): corrige la migration mensuelle` |
| `test:` | Ajout ou mise à jour de tests | `test(models): couvre les transitions invalides` |
| `docs:` | Documentation (`README`, Sphinx, guides) | `docs: complète le readme et la doc html` |
| `build:` | Packaging, dépendances, Docker, version | `build: ajoute pyproject.toml et Dockerfile` |
| `ci:` | Workflows GitHub Actions (`ci.yml`, `cd.yml`) | `ci: ajoute le pipeline cd de publication pypi` |
| `refactor:` | Refactorisation sans changement fonctionnel | `refactor(display): simplifie le formatage` |

### Règles sur les dossiers générés

- **`data/` (ignoré dans `.gitignore` et `.dockerignore`)** : répertoire local créé par l'application Streamlit pour stocker les comptes et journaux chiffrés. Ne jamais le commiter.
- **`logs/` (versionné volontairement)** : contient `logs/debug.log` et `logs/error.log`, générés par `python -m examples.demo`.
- **`docs/_build/html/` (versionné volontairement)** : contient la documentation HTML compilée par Sphinx avec la commande suivante :

  ```bash
  sphinx-build -b html docs docs/_build/html
  ```

### Publier une version

1. **Dans une PR vers `dev`** :
   - Mettre à jour `__version__` dans `bujo/__init__.py`.
   - Remplacer « Non publié » par `[X.Y.Z] - date` dans le `CHANGELOG.md`.

2. **Fusionner `dev` vers `main`** :
   - Créer une PR de `dev` vers `main`.
   - Fusionner avec un commit de fusion.

3. **Créer et pousser le tag** :

   Sur la branche `main` à jour :

   ```bash
   git tag -a vX.Y.Z -m "Version X.Y.Z"
   git push origin vX.Y.Z
   ```

4. **Vérifier la publication** :
   - Suivre le workflow CD dans l'onglet **Actions** de GitHub.
   - Vérifier que la version est disponible sur PyPI.

## 6. Chronologie

| Dates | Étape | Ce qui a été fait |
|:---|:---|:---|
| 14 nov | **0. Mise en place** | Dépôt, contrat, guide, arborescence. |
| 21 au 27 nov | **1. Fondations** | Exceptions, modèles, persistance, première CI, configuration Sphinx. |
| 1er déc | **2. Assemblage** | Journal, logger, persistance, affichage et démo fusionnés dans `dev`. CI complète. |
| 2 au 5 déc | **3. Bonus** | Packaging, Docker, CD (0.1.0 sur TestPyPI, `v0.1.1` sur PyPI), interface Streamlit, comptes chiffrés. |
| 8 déc | **4. Finitions** | Nouvelle interface (connexion, design, mode nuit), correctif de sécurité, README, CHANGELOG, licence. Publication de `v1.0.0` et `v1.0.1`. |
| 11 au 13 déc | **5. Derniers ajouts** | Modification des entrées, README réécrit avec captures, contrat et guide mis à jour. |
| 13 au 15 déc | **6. Vérification et rendu** | Clone neuf, environnement vierge, tests, documentation, CI verte, logs présents. Envoi du lien. |

## 7. Avant le rendu

- [ ] Fusionner `dev` dans `main` (modification des entrées, README, contrat et guide). Publier une `v1.1.0` si on souhaite rendre ces nouveautés disponibles sur PyPI.
- [ ] Effectuer un clone neuf, installer les dépendances et lancer les vérifications :

  ```bash
  pip install -e ".[dev]"
  pytest --cov=bujo
  flake8
  pydocstyle
  sphinx-build -W -b html docs docs/_build/html
  ```

- [ ] Lancer la démonstration et vérifier la présence des fichiers de logs :

  ```bash
  python -m examples.demo
  ```

  Vérifier :
  - `logs/debug.log`
  - `logs/error.log`

- [ ] Lancer l'interface Streamlit et vérifier les fonctionnalités :

  ```bash
  streamlit run app/streamlit_app.py
  ```

  Vérifier les opérations suivantes :
  - [ ] Créer un compte.
  - [ ] Ajouter une entrée.
  - [ ] Modifier une entrée.
  - [ ] Effectuer une migration.
  - [ ] Se déconnecter.
  - [ ] Se reconnecter.

- [ ] Vérifier que la CI est verte sur `main`.
- [ ] Envoyer le lien du dépôt.