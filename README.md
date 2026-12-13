<h1 align="center">📓 Bullet Journal</h1>

<p align="center">
  Une bibliothèque Python et une application web pour tenir son
  <strong>Bullet Journal</strong>, selon la méthode du <em>rapid logging</em>.
</p>

<p align="center">
  <a href="https://github.com/mn-manohisoa/bujo-journal/actions/workflows/ci.yml"><img src="https://github.com/mn-manohisoa/bujo-journal/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/bujo-journal-ing1/"><img src="https://img.shields.io/pypi/v/bujo-journal-ing1" alt="PyPI"></a>
  <a href="https://pypi.org/project/bujo-journal-ing1/"><img src="https://img.shields.io/pypi/pyversions/bujo-journal-ing1" alt="Python"></a>
  <a href="https://github.com/mn-manohisoa/bujo-journal/blob/main/LICENSE"><img src="https://img.shields.io/badge/licence-MIT-blue" alt="Licence MIT"></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/mn-manohisoa/bujo-journal/main/docs/images/apercu-clair.jpg" alt="Vue du jour, thème clair" width="49%">
  <img src="https://raw.githubusercontent.com/mn-manohisoa/bujo-journal/main/docs/images/apercu-nuit.jpg" alt="Vue du jour, mode nuit" width="49%">
</p>

---

## En bref

- **Rapid logging** : tâches `•`, événements `○` et notes `–`, avec les
  signifiants priorité `*` et idée `!`.
- **Organisation** : Daily Log, Monthly Log, Future Log, collections, index
  et recherche.
- **Cycle de vie des tâches** : terminer, abandonner, migrer vers un autre
  jour ou un autre mois, planifier dans le futur.
- **Sauvegarde** : JSON (sans `pickle`) et export Markdown.
- **Comptes sécurisés** : mots de passe hachés (PBKDF2) et journaux chiffrés
  (Fernet).
- **Interface web** : connexion, vues jour, mois et collections, modification
  des entrées, mode nuit.

## Installation

Python 3.10 ou plus.

```bash
pip install bujo-journal-ing1          # la bibliothèque
pip install "bujo-journal-ing1[gui]"   # avec l'interface web
```

Le paquet s'importe sous le nom `bujo`.

## Démarrage rapide

```python
from datetime import time, timedelta

from bujo import Journal, Signifier, format_daily_log, save_journal_to_json

journal = Journal("Mon journal")
today = journal.today

rapport = journal.add_task("Rendre le rapport", signifier=Signifier.PRIORITY)
courses = journal.add_task("Faire les courses")
journal.add_event("Soutenance", today, event_time=time(9, 30))
journal.add_note("Essayer un thème sombre", signifier=Signifier.IDEA)

journal.complete_task(rapport.entry_id)
journal.migrate_task_to_day(courses.entry_id, today + timedelta(days=1))

print(format_daily_log(journal.get_daily_log(today)))
save_journal_to_json(journal, "journal.json")
```

```text
Dimanche 13 décembre 2026
  * × Rendre le rapport
  > Faire les courses
  ○ 09:30 Soutenance
  ! – Essayer un thème sombre
Tâches en attente : 0
```

Toutes les erreurs métier héritent de `BujoError`. La référence complète de
l'API est dans la [documentation](#documentation).

## Interface web

```bash
streamlit run app/streamlit_app.py
```

L'application s'ouvre sur <http://localhost:8501>. Créez un compte, puis
tenez votre journal depuis les onglets **Jour**, **Mois** et
**Collections**.

- Chaque journal est chiffré avec le mot de passe de son propriétaire. Un
  mot de passe oublié ne peut pas être récupéré.
- Les données sont rangées dans `~/.bujo`. Pour changer de dossier, définir
  la variable d'environnement `BUJO_DATA_DIR`.

Avec Docker :

```bash
docker build -t bujo .
docker run --rm -p 8501:8501 -v bujo-data:/data bujo
```

## Les symboles

| Symbole | Sens | | Symbole | Sens |
|:---:|---|---|:---:|---|
| `•` | tâche à faire | | `○` | événement |
| `×` | tâche terminée | | `–` | note |
| `>` | tâche migrée | | `*` | priorité |
| `<` | tâche planifiée | | `!` | idée |
| ~~barré~~ | tâche abandonnée | | | |

## Développement

```bash
git clone https://github.com/mn-manohisoa/bujo-journal.git
cd bujo-journal
pip install -e ".[dev]"
```

| Commande | Rôle |
|---|---|
| `pytest --cov=bujo` | tests, couverture minimale 90 % |
| `flake8 bujo app tests examples` | style PEP 8 |
| `pydocstyle bujo app tests examples` | docstrings (convention Google) |
| `python examples/demo.py` | démonstration, écrit les logs dans `logs/` |

La CI GitHub Actions lance ces contrôles à chaque push, sous Python 3.10,
3.11 et 3.12.

### Documentation

```bash
sphinx-build -W -b html docs docs/_build/html
```

La documentation (installation, utilisation, interface et référence de
l'API) s'ouvre ensuite dans `docs/_build/html/index.html`.

### Publier une version

1. Mettre à jour `__version__` dans `bujo/__init__.py` et le
   [CHANGELOG](https://github.com/mn-manohisoa/bujo-journal/blob/main/CHANGELOG.md).
2. Fusionner `dev` dans `main` par Pull Request.
3. Pousser un tag sur `main` :

   ```bash
   git tag -a v1.2.3 -m "Version 1.2.3"
   git push origin v1.2.3
   ```

Le tag déclenche la publication sur TestPyPI puis sur PyPI, après les tests
et après avoir vérifié que le tag correspond à `__version__`. PyPI refuse de
republier une version existante.

### Organisation du code

```text
bujo/
├── models.py       entrées, états des tâches, signifiants
├── journal.py      Journal, logs, collections, index, recherche
├── display.py      affichage texte avec les symboles
├── persistence.py  JSON et export Markdown
├── security.py     comptes, hachage, chiffrement
├── logger.py       fichiers de log
└── exceptions.py   BujoError et exceptions métier
app/                interface Streamlit
tests/              tests pytest
docs/               documentation Sphinx
examples/           script de démonstration
```

## Équipe

Projet ING1, réalisé par :

- **Manohisoa MBELO NDRIAMANAMPY** : sauvegarde, logs, sécurité, Docker,
  CI/CD et publication ;
- **Joseph KOUTO-MESSAN** : modèles, affichage, interface web et
  documentation ;
- **Shems BOUDJEBINA** : journal, migrations, collections, recherche et
  modification des entrées.

## Licence

[MIT](https://github.com/mn-manohisoa/bujo-journal/blob/main/LICENSE)
