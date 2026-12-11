# Bullet Journal (`bujo`)

[![CI](https://github.com/mn-manohisoa/bujo-journal/actions/workflows/ci.yml/badge.svg)](https://github.com/mn-manohisoa/bujo-journal/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/bujo-journal-ing1)](https://pypi.org/project/bujo-journal-ing1/)
[![Python](https://img.shields.io/pypi/pyversions/bujo-journal-ing1)](https://pypi.org/project/bujo-journal-ing1/)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-blue)](https://github.com/mn-manohisoa/bujo-journal/blob/main/LICENSE)

Bibliothèque Python pour tenir un **Bullet Journal** selon la méthode du
*rapid logging* de Ryder Carroll, avec une interface graphique Streamlit,
des comptes utilisateurs et des journaux chiffrés.

Projet ING1 réalisé par Manohisoa MBELO NDRIAMANAMPY, Joseph KOUTO-MESSAN
et Shems BOUDJEBINA.

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Exemple d'utilisation de l'API](#exemple-dutilisation-de-lapi)
- [Interface graphique](#interface-graphique)
- [Démonstration et fichiers de log](#démonstration-et-fichiers-de-log)
- [Docker](#docker)
- [Tests et qualité](#tests-et-qualité)
- [Documentation](#documentation)
- [Publier une nouvelle version](#publier-une-nouvelle-version)
- [Structure du dépôt](#structure-du-dépôt)
- [Licence](#licence)

## Fonctionnalités

**Rapid logging.** Trois types d'entrées, chacune avec son symbole :

| Symbole | Signification |
|:---:|---|
| `•` | tâche à faire |
| `×` | tâche terminée |
| `>` | tâche migrée (vers un autre jour ou un autre mois) |
| `<` | tâche planifiée dans le Future Log |
| ~~barré~~ | tâche abandonnée |
| `○` | événement |
| `–` | note |
| `*` / `!` | signifiants : priorité / idée |

**Organisation du journal.**

- Daily Log, Monthly Log, Future Log, collections et index.
- Migration d'une tâche ou de toutes les tâches en attente d'un jour ou
  d'un mois. La tâche d'origine et sa copie restent liées.
- Recherche par texte, type, état, signifiant et période.
- Affichage texte avec les symboles.

**Sauvegarde et sécurité.**

- Sauvegarde et rechargement en JSON, sans `pickle`.
- Export Markdown d'un jour ou d'un mois.
- Comptes multi-utilisateurs. Les mots de passe sont hachés avec
  PBKDF2-HMAC-SHA256 (600 000 itérations et un sel aléatoire).
- Journaux chiffrés avec Fernet (AES + HMAC). La clé est dérivée du mot de
  passe.

**Autour de la bibliothèque.**

- Interface graphique Streamlit : connexion, création de compte, vues
  jour, mois et collections.
- Journalisation dans `logs/debug.log` et `logs/error.log`.
- Exceptions métier qui héritent toutes de `BujoError`.

## Installation

Prérequis : **Python 3.10 ou plus**.

### Depuis PyPI

```bash
pip install bujo-journal-ing1          # bibliothèque seule
pip install "bujo-journal-ing1[gui]"   # avec l'interface Streamlit
```

Le paquet s'importe sous le nom `bujo` :

```python
import bujo
print(bujo.__version__)
```

### Depuis les sources

```bash
git clone https://github.com/mn-manohisoa/bujo-journal.git
cd bujo-journal
python -m venv .venv
source .venv/bin/activate              # Windows : .venv\Scripts\activate
pip install -e ".[dev]"                # bibliothèque + outils de développement
```

Avec `pip install -r requirements.txt`, on installe seulement les outils
(tests, qualité, documentation, Streamlit). Le code est alors utilisé
directement depuis le dossier du dépôt.

### Avec conda

```bash
conda env create -f environment.yml
conda activate bujo
```

## Exemple d'utilisation de l'API

```python
from datetime import time, timedelta

from bujo import (
    Journal,
    Signifier,
    format_daily_log,
    load_journal_from_json,
    save_journal_to_json,
)

journal = Journal("Mon journal")
today = journal.today

# Rapid logging : tâches, événements et notes
rapport = journal.add_task("Rendre le rapport", signifier=Signifier.PRIORITY)
courses = journal.add_task("Faire les courses", "Lait, pain, œufs")
journal.add_event("Soutenance", today, event_time=time(9, 30))
journal.add_note("Essayer un thème sombre", signifier=Signifier.IDEA)

# Cycle de vie des tâches
journal.complete_task(rapport.entry_id)
journal.migrate_task_to_day(courses.entry_id, today + timedelta(days=1))

print(format_daily_log(journal.get_daily_log(today)))

# Collections et recherche
journal.create_collection("Lectures", "Livres à lire")
journal.add_task("Lire Dune", collection="Lectures")
print([e.name for e in journal.search(query="dune")])

# Sauvegarde JSON puis rechargement
save_journal_to_json(journal, "journal.json")
copie = load_journal_from_json("journal.json")
print(len(copie.entries), "entrées rechargées")
```

Sortie :

```text
Mardi 8 décembre 2026
  * × Rendre le rapport
  > Faire les courses
  ○ 09:30 Soutenance
  ! – Essayer un thème sombre
Tâches en attente : 0
['Lire Dune']
6 entrées rechargées
```

### Comptes et journaux chiffrés

```python
from bujo import AuthenticationError, UserStore

store = UserStore("./donnees")
journal = store.register_user("alice", "MotDePasseFort!")
journal.add_task("Préparer la soutenance")
store.save_user_journal("alice", "MotDePasseFort!", journal)

journal = store.authenticate("alice", "MotDePasseFort!")   # déchiffre le journal
try:
    store.authenticate("alice", "mauvais")
except AuthenticationError as exc:
    print(exc)  # Identifiant ou mot de passe incorrect.
```

Règles pour les comptes :

- l'identifiant fait de 1 à 32 caractères, parmi les lettres sans accent,
  les chiffres, `_` et `-` ;
- le mot de passe fait au moins 8 caractères.

Le dossier contient `users.json` (sels et empreintes, jamais les mots de
passe) et un fichier `<utilisateur>.bujo.enc` par compte.

Toutes les erreurs métier héritent de `BujoError` :

```python
from bujo import BujoError, Task

try:
    Task("   ")
except BujoError as exc:
    print(f"Erreur : {exc}")
```

## Interface graphique

```bash
pip install "bujo-journal-ing1[gui]"    # ou : pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Le navigateur s'ouvre sur <http://localhost:8501>.

1. **Créer un compte** (identifiant, mot de passe, nom du journal), ou
   **se connecter**.
2. **Vue Jour** : ajouter des tâches, des événements et des notes, puis
   terminer, abandonner, migrer, planifier, modifier (crayon) ou supprimer
   une entrée. Le bouton « Migrer au lendemain » déplace toutes les tâches
   en attente.
3. **Vue Mois** : les entrées du mois, regroupées par jour, et la migration
   au mois suivant.
4. **Vue Collections** : créer des collections thématiques et y ranger des
   entrées.

Chaque vue a une « Version texte » qui affiche le journal avec les symboles
du rapid logging. Le journal est enregistré et chiffré après chaque action.
Le mot de passe reste seulement en mémoire, le temps de la session.

Les comptes sont stockés par défaut dans `~/.bujo`. Pour utiliser un autre
dossier, définir la variable d'environnement `BUJO_DATA_DIR` :

```bash
BUJO_DATA_DIR=./donnees streamlit run app/streamlit_app.py
```

Sous Windows (PowerShell) :

```powershell
$env:BUJO_DATA_DIR = ".\donnees"
streamlit run app/streamlit_app.py
```

L'interrupteur **Mode nuit** (page de connexion et volet latéral) passe
l'interface en thème sombre pour toute la session. Le thème clair
(couleur principale, statistiques désactivées) se règle dans
`.streamlit/config.toml`.

## Démonstration et fichiers de log

```bash
python examples/demo.py
```

Le script déroule un scénario complet :

- création d'entrées ;
- migrations ;
- erreurs volontaires ;
- sauvegarde JSON et détection d'un fichier corrompu.

Il affiche le journal et écrit les traces dans `logs/debug.log` (tout le
détail) et `logs/error.log` (erreurs seulement).

## Docker

```bash
docker build -t bujo .
docker run --rm -p 8501:8501 -v bujo-data:/data bujo
```

L'interface est alors accessible sur <http://localhost:8501>. Les comptes et
les journaux chiffrés sont stockés dans le volume `bujo-data`, monté sur
`/data`.

L'image contient aussi les tests et la démo :

```bash
docker run --rm bujo pytest
docker run --rm bujo python examples/demo.py
```

## Tests et qualité

```bash
pytest --cov=bujo --cov-report=term-missing   # échoue sous 90 % de couverture
flake8 bujo app tests examples                # PEP 8
pydocstyle bujo app tests examples            # docstrings (convention Google)
```

La CI GitHub Actions (`.github/workflows/ci.yml`) lance ces trois
contrôles à chaque push et à chaque Pull Request. Les tests tournent sous
Python 3.10, 3.11 et 3.12, et la CI construit aussi la documentation.

## Documentation

La documentation Sphinx (installation, utilisation, référence de l'API) se
génère depuis les docstrings :

```bash
sphinx-build -W -b html docs docs/_build/html
```

Le résultat s'ouvre dans `docs/_build/html/index.html`. Avec l'option `-W`,
tout avertissement fait échouer la génération.

## Publier une nouvelle version

Le projet suit le [versionnage sémantique](https://semver.org/lang/fr/)
`MAJEUR.MINEUR.CORRECTIF`. La version est définie à un seul endroit :
`__version__` dans `bujo/__init__.py`. Le paquet et la documentation la
lisent tous les deux.

1. Sur une branche, mettre à jour `__version__` et `CHANGELOG.md`, puis
   fusionner dans `dev` par Pull Request.
2. Ouvrir une Pull Request de `dev` vers `main` et la fusionner quand la CI
   est verte.
3. Créer le tag sur `main` et l'envoyer :

   ```bash
   git checkout main && git pull
   git tag -a v1.0.0 -m "Version 1.0.0"
   git push origin v1.0.0
   ```

Le tag déclenche le workflow `.github/workflows/cd.yml`, qui enchaîne quatre
étapes :

1. lancer les tests ;
2. vérifier que le tag correspond à `__version__`, puis construire le
   paquet (sdist et wheel) et le contrôler avec `twine` ;
3. publier sur **TestPyPI** ;
4. publier sur **PyPI**.

Le suivi se fait dans l'onglet **Actions** du dépôt.

Les jetons `TEST_PYPI_API_TOKEN` et `PYPI_API_TOKEN` sont stockés dans les
secrets GitHub du dépôt (*Settings > Secrets and variables > Actions*). Ils
ne doivent jamais apparaître dans le code.

PyPI refuse de republier une version existante. Si une publication échoue
après l'envoi, il faut passer à la version suivante (par exemple `1.0.1`).

Publication manuelle, en secours :

```bash
python -m build
twine check dist/*
twine upload --repository testpypi dist/*
twine upload dist/*
```

## Structure du dépôt

```text
bujo-journal/
├── bujo/                 # le paquet
│   ├── models.py         # Entry, Task, Event, Note, états et signifiants
│   ├── journal.py        # Journal, Daily/Monthly/Future Log, collections, index
│   ├── display.py        # affichage texte (symboles du rapid logging)
│   ├── persistence.py    # JSON et export Markdown
│   ├── security.py       # comptes, hachage et chiffrement
│   ├── logger.py         # fichiers de log
│   └── exceptions.py     # BujoError et exceptions métier
├── app/streamlit_app.py  # interface graphique
├── examples/demo.py      # scénario de démonstration
├── tests/                # tests pytest
├── docs/                 # documentation Sphinx
├── logs/                 # logs produits par la démonstration
├── .github/workflows/    # CI (ci.yml) et publication (cd.yml)
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── environment.yml
```

Les noms des classes et des fonctions sont fixés dans
[`CONTRAT_NOMMAGE.md`][contrat]. L'organisation du travail en équipe est
décrite dans [`GUIDE_EQUIPE.md`][guide].

## Licence

Distribué sous licence MIT : voir [LICENSE][licence].

[contrat]: https://github.com/mn-manohisoa/bujo-journal/blob/main/CONTRAT_NOMMAGE.md
[guide]: https://github.com/mn-manohisoa/bujo-journal/blob/main/GUIDE_EQUIPE.md
[licence]: https://github.com/mn-manohisoa/bujo-journal/blob/main/LICENSE