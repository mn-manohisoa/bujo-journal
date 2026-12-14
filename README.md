# bujo-journal

Bibliothèque Python de gestion d'un **Bullet Journal** inspirée de la méthode de Ryder Carroll,
accompagnée d'une **interface web Streamlit multi-utilisateurs chiffrée**, d'une
conteneurisation **Docker** et d'un pipeline **CI/CD** automatisé vers **PyPI**.

* **Auteurs :** Manohisoa MBELO NDRIAMANAMPY, Joseph KOUTO-MESSAN, Shems BOUDJEBINA
* **Dépôt GitHub :** <https://github.com/mn-manohisoa/bujo-journal>
* **Package PyPI :** `bujo-journal-ing1` (import Python : `import bujo`)
* **Licence :** MIT (voir le fichier [`LICENSE`](LICENSE))
* **Compatibilité :** Python >= 3.10 (testé sur 3.10, 3.11 et 3.12)

---

## Fonctionnalités

### Cœur de la bibliothèque (`bujo/`)

* **Gestion des entrées (`bujo.models`) :** tâches (`•`), événements (`○`) et notes (`–`) dotés
  d'un identifiant unique (`uuid4`) et de signifiants (`*` priorité, `!` idée).
* **Cycle de vie complet :** états `TODO` (`•`), `DONE` (`×`), `MIGRATED` (`>`),
  `SCHEDULED` (`<`) et `ABANDONED` avec validation stricte des transitions.
* **Vues et organisation (`bujo.journal`) :** *Daily Log*, *Monthly Log*, *Future Log*,
  *Collections* personnalisées et *Index* global.
* **Migrations :** report d'une tâche ou d'une journée entière vers un jour ou un mois ultérieur,
  et planification sur les mois à venir.
* **Rendu texte (`bujo.display`) :** affichage formaté respectant les symboles du
  *rapid logging* et légende complète.
* **Persistance et recherche (`bujo.persistence`, `bujo.journal`) :** sauvegarde et rechargement
  JSON sécurisé (sans `pickle`), export Markdown des logs quotidiens et mensuels, et recherche
  multicritère (`Journal.search()`).
* **Journalisation et exceptions (`bujo.logger`, `bujo.exceptions`) :** hiérarchie d'exceptions
  métier dédiées et double routage des logs vers `logs/debug.log` (trace complète) et
  `logs/error.log` (erreurs `ERROR`/`CRITICAL`).

### Extensions réalisées (Bonus & « Pour aller plus loin »)

* **Interface graphique web (`app/streamlit_app.py`) :** application interactive Streamlit
  proposant la vue du jour (*Daily Log*), la vue du mois (*Monthly Log*), le *Future Log*,
  l'*Index*, les *Collections* et un assistant de revue/migration.
* **Authentification multi-utilisateurs et chiffrement (`bujo.security`) :** gestion des comptes
  utilisateurs (`UserStore` avec hachage `PBKDF2-HMAC-SHA256` + sel aléatoire) et chiffrement
  symétrique des journaux sauvegardés (`Fernet` / `cryptography`).
* **Conteneurisation (`Dockerfile`, `.dockerignore`) :** exécution isolée de l'application web
  Streamlit avec persistance des comptes via volume `/data`, ainsi que des tests et de la démo.
* **Packaging et déploiement continu (`pyproject.toml`, `.github/workflows/cd.yml`) :**
  publication automatisée sur TestPyPI puis PyPI à partir des tags Git `v*`.

---

## Structure du projet

```text
bujo-journal/
├── .github/workflows/
│   ├── ci.yml                # Intégration continue (lint, tests Python 3.10-3.12, Sphinx)
│   └── cd.yml                # Déploiement continu (tests, vérification du tag, TestPyPI, PyPI)
├── .streamlit/config.toml    # Thème personnalisé de l'interface web Streamlit
├── app/
│   └── streamlit_app.py      # Application graphique web (vues jour, mois, collections, revue)
├── bujo/
│   ├── __init__.py           # Point d'entrée public et source unique de vérité (__version__)
│   ├── display.py            # Formatage texte avec les symboles du rapid logging
│   ├── exceptions.py         # Hiérarchie d'exceptions personnalisées (BujoError)
│   ├── journal.py            # Logs, Collections, Index, migrations et recherche multicritère
│   ├── logger.py             # Configuration des fichiers logs/debug.log et logs/error.log
│   ├── models.py             # Classe abstraite Entry, Task, Event, Note, enums
│   ├── persistence.py        # Sauvegarde/chargement JSON et export Markdown
│   ├── py.typed              # Marqueur PEP 561 pour le typage statique
│   └── security.py           # Authentification multi-utilisateurs et chiffrement Fernet
├── docs/                     # Sources Sphinx (.rst, conf.py) et build HTML (docs/_build/html/)
├── examples/
│   └── demo.py               # Scénario complet de démonstration et génération des logs
├── logs/
│   ├── debug.log             # Trace détaillée générée par examples/demo.py
│   └── error.log             # Erreurs simulées capturées par examples/demo.py
├── tests/                    # Suite complète de tests unitaires pytest (couverture > 99 %)
├── Dockerfile                # Image Docker prête pour l'interface web, les tests et la démo
├── .dockerignore             # Exclusions lors de la construction de l'image Docker
├── pyproject.toml            # Métadonnées PEP 621 du package PyPI et configuration pytest/coverage
├── requirements.txt          # Dépendances de développement, de test et d'interface graphique
├── environment.yml           # Environnement Conda reproductible
├── CONTRAT_NOMMAGE.md        # Contrat d'architecture et conventions de nommage de l'équipe
├── GUIDE_EQUIPE.md           # Workflow Git, branches, PR et répartition des tâches
├── CHANGELOG.md              # Historique des versions du projet
└── LICENSE                   # Licence MIT du projet
```

---

## Installation

### 1. Depuis PyPI (utilisation de la bibliothèque)

```bash
# Installation de la bibliothèque principale
pip install bujo-journal-ing1

# Installation avec le support de l'interface graphique Streamlit
pip install "bujo-journal-ing1[gui]"
```

### 2. Depuis le dépôt GitHub (développement et tests)

```bash
git clone https://github.com/mn-manohisoa/bujo-journal.git
cd bujo-journal

# Création et activation d'un environnement virtuel
python3 -m venv .venv
source .venv/bin/activate

# Installation en mode éditable avec toutes les dépendances (tests, lint, docs, GUI)
pip install -e ".[dev]"
# ou : pip install -r requirements.txt
```

*(Avec **Conda** : `conda env create -f environment.yml && conda activate bujo`).*

---

## Utilisation

### En Python (bibliothèque)

```python
from datetime import date
import bujo

# Création du journal et ajout d'entrées
journal = bujo.Journal("Mon Bullet Journal")
tache = journal.add_task(
    "Préparer la soutenance ING1",
    description="Vérifier les tests, la documentation et la démo",
    signifier=bujo.Signifier.PRIORITY,
)
journal.add_event("Soutenance finale", event_date=date(2026, 12, 16))
journal.add_note("Tester l'installation depuis PyPI", signifier=bujo.Signifier.IDEA)

# Complétion d'une tâche et affichage du log du jour
journal.complete_task(tache.entry_id)
print(bujo.format_daily_log(journal.get_daily_log(journal.today)))
```

### Interface graphique web (Streamlit)

```bash
streamlit run app/streamlit_app.py
```

L'application démarre sur <http://localhost:8501> et permet :

* de créer un compte utilisateur ou de se connecter (journaux sauvegardés et chiffrés localement
  dans le dossier `data/`, configurable via la variable d'environnement `BUJO_DATA_DIR`) ;
* de gérer les entrées au quotidien (*Daily Log*), au mois (*Monthly Log*), sur le long terme
  (*Future Log*, *Index*), dans des *Collections* dédiées et via l'assistant de migration.

### Scénario de démonstration et génération des logs

```bash
python -m examples.demo
```

Ce script exécute l'ensemble des fonctionnalités (création d'entrées, transitions d'état,
migrations, collections, sauvegarde/rechargement JSON, export Markdown et gestion des erreurs)
et met à jour `logs/debug.log` et `logs/error.log`.

---

## Utilisation avec Docker

Le `Dockerfile` embarque l'application web Streamlit, le cœur `bujo/`, les tests et la démo :

```bash
# 1. Construire l'image Docker
docker build -t bujo-journal:latest .

# 2. Lancer l'interface web sur http://localhost:8501 avec persistance des comptes (/data)
docker run --rm -p 8501:8501 -v "$(pwd)/data:/data" bujo-journal:latest

# 3. Exécuter la suite de tests et le scénario de démonstration dans le conteneur
docker run --rm bujo-journal:latest sh -c "pytest && python -m examples.demo"
```

---

## Qualité du code, tests et documentation

### Vérification du style et exécution des tests

```bash
# Contrôle PEP 8 (lignes <= 99 caractères) et docstrings (convention Google)
flake8 bujo app tests examples
pydocstyle bujo app tests examples

# Exécution des tests unitaires et mesure de la couverture (seuil minimal : 90 %)
pytest --cov=bujo --cov-report=term-missing
```

### Documentation Sphinx et documentation interne

Les pages HTML précompilées sont directement consultables en ouvrant `docs/_build/html/index.html`
dans un navigateur. Pour régénérer la documentation depuis les sources `.rst` :

```bash
sphinx-build -b html docs docs/_build/html
```

Les conventions d'équipe et l'historique du projet sont également disponibles à la racine :

* [`CONTRAT_NOMMAGE.md`](CONTRAT_NOMMAGE.md) : architecture, signatures et conventions PEP 8 ;
* [`GUIDE_EQUIPE.md`](GUIDE_EQUIPE.md) : organisation Git, branches et revue de code ;
* [`CHANGELOG.md`](CHANGELOG.md) : suivi des versions livrées.

---

## Publier une nouvelle version (Pipeline CD)

Le projet suit le **versioning sémantique (SemVer)** au format `MAJEUR.MINEUR.CORRECTIF`
(par exemple `0.1.1`, `1.0.0`) :

* **MAJEUR :** modification incompatible avec les versions précédentes de l'API ;
* **MINEUR :** ajout de nouvelles fonctionnalités rétrocompatibles ;
* **CORRECTIF :** correction de bugs rétrocompatible.

> **Important :** PyPI et TestPyPI interdisent de republier un numéro de version déjà existant.
> Toute nouvelle release nécessite d'incrémenter `__version__` avant de poser un tag.

### Procédure de déploiement automatique

1. **Mettre à jour le numéro de version** dans `bujo/__init__.py` (unique source de vérité lue
   dynamiquement par `pyproject.toml`), par exemple :

   ```python
   __version__ = "1.0.0"
   ```

2. **Commiter et fusionner** la modification sur la branche `main` via une Pull Request relue
   (en vérifiant que le workflow `CI` passe au vert).

3. **Créer et pousser le tag Git** correspondant exactement à `__version__` :

   ```bash
   git checkout main
   git pull origin main
   git tag v1.0.0
   git push origin v1.0.0
   ```

4. **Suivre le pipeline CD** dans l'onglet **Actions** du dépôt GitHub
   (`CD - Publication PyPI`) :
   * exécution complète de la suite de tests `pytest` ;
   * vérification que le tag `vX.Y.Z` correspond exactement à `bujo.__version__` ;
   * construction des archives (`.whl` et `.tar.gz`) et contrôle via `twine check` ;
   * publication automatique sur **TestPyPI** (`TEST_PYPI_API_TOKEN`), puis sur **PyPI**
     (`PYPI_API_TOKEN`).

---

## Équipe et Licence

* **Équipe de développement (ING1) :**
  * Manohisoa MBELO NDRIAMANAMPY
  * Joseph KOUTO-MESSAN
  * Shems BOUDJEBINA
* **Licence :** Ce projet est distribué sous licence **MIT**. Consultez le fichier
  [`LICENSE`](LICENSE) pour plus de détails.