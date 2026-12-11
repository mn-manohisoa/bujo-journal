# Contrat de nommage et d'architecture : projet Bullet Journal (bujo)

Équipe : Manohisoa, Joseph, Shems. 

**Règle d'or.** Ne pas modifier les noms de fichiers, classes, attributs, méthodes et exceptions listés ici sans prévenir le groupe et sans mettre à jour ce fichier dans la même Pull Request.


## 1. Arborescence et responsables

```
bujo-journal/
├── .github/workflows/ci.yml     Manohisoa : PEP 8, docstrings, tests, couverture
├── bujo/
│   ├── __init__.py              exports publics (modifié par PR commune)
│   ├── exceptions.py            Joseph
│   ├── models.py                Joseph : Entry, Task, Event, Note, enums
│   ├── display.py               Joseph : rendu texte avec symboles
│   ├── journal.py               Shems : logs, collections, index, Journal
│   ├── persistence.py           Manohisoa : JSON et export Markdown
│   └── logger.py                Manohisoa : debug.log et error.log
├── tests/
│   ├── conftest.py              Manohisoa : fixtures communes (date fixe)
│   ├── test_models.py           Joseph : models.py et exceptions.py
│   ├── test_display.py          Joseph
│   ├── test_journal.py          Shems
│   ├── test_persistence.py      Manohisoa
│   └── test_logger.py           Manohisoa
├── docs/                        Joseph : documentation Sphinx
├── examples/demo.py             Manohisoa : scénario d'utilisation, régénère logs/
├── logs/                        versionné (debug.log, error.log)
│   ├── debug.log              
│   └── error.log         
├── CONTRAT.md, GUIDE_EQUIPE.md
├── README.md                    Manohisoa
├── requirements.txt, environment.yml, .flake8, .pydocstyle, .gitignore   Manohisoa
```

Branches : `feat/models` et `feat/display` (Joseph), `feat/journal` (Shems), `feat/persistence` (Manohisoa).

Choix techniques communs : Python 3.10 ou plus, `flake8` (lignes de 99 caractères maximum), `pydocstyle` (convention Google), `pytest` et `pytest-cov` (échec sous 90 %). La bibliothèque n'a aucune dépendance d'exécution.

## 2. Règles métier (communes à tous)

**Identité.** Chaque entrée a un `entry_id` unique (`str(uuid.uuid4())`). On désigne une entrée par son identifiant, jamais par son nom.

**Validation (dans `models.py`).** Le nom est nettoyé (`strip`). S'il est vide, `EmptyNameError`. Si `log_date` ou `event_date` n'est pas un `date` (un `datetime` est refusé) ou si `event_time` n'est pas un `time`, `InvalidDateError`. Les mêmes contrôles s'appliquent aux modifications de `name`.

**Cycle de vie d'une tâche.**

| État courant | États accessibles |
|---|---|
| `TODO` | `DONE`, `ABANDONED`, `MIGRATED`, `SCHEDULED` |
| `DONE`, `ABANDONED`, `MIGRATED`, `SCHEDULED` | aucun (états finaux) |

Toute autre transition lève `InvalidStateTransitionError`. Appliquer une action de tâche (terminer, abandonner, migrer, planifier) à un événement ou une note lève aussi `InvalidStateTransitionError`.

**Migration.** Migrer ou planifier ne déplace pas la tâche : l'originale passe en `MIGRATED` ou `SCHEDULED` et une **nouvelle tâche** `TODO` est créée (nouvel `entry_id`, mêmes nom, description, signifiant et collection) à la date cible. La méthode du `Journal` retourne cette nouvelle tâche. Les deux tâches sont liées : `migrated_to` sur l'originale, `migrated_from` sur la nouvelle.
- `migrate_task_to_day` : date cible strictement postérieure à `log_date`, sinon `InvalidDateError`.
- `migrate_task_to_month` : le mois cible doit être postérieur au mois de la tâche. La nouvelle tâche est datée du 1er du mois cible.
- `schedule_task_to_future` : le mois cible doit être postérieur au mois courant (horloge du journal). La nouvelle tâche est datée du 1er du mois cible.
- `migrate_day(source, target=None)` : migre toutes les tâches `TODO` du jour (lendemain par défaut). `migrate_month(year, month)` : migre toutes les tâches `TODO` du mois vers le 1er du mois suivant. Ces deux méthodes retournent la liste des nouvelles tâches.

**Source de vérité.** Le `Journal` est le seul propriétaire des entrées (`Journal.entries`, dictionnaire `entry_id -> Entry`). `DailyLog`, `MonthlyLog` et `FutureLog` sont des **vues** construites à la demande par le `Journal` : on ne les modifie pas directement. Le rattachement à une collection est porté par `Entry.collection` (nom ou `None`) : une entrée appartient à au plus une collection. Le `Journal` est donc le seul à modifier les données, ce qui évite doublons et désynchronisation.

**Événements.** Un événement vit dans le log de sa date : son `log_date` est égal à son `event_date`. Un événement dans un mois futur apparaît dans le `FutureLog`.

**Future Log.** Vue regroupant, par mois, les entrées dont le `log_date` est dans un mois postérieur au mois courant.

**Recherche.** Filtres combinables (ET logique). `query` cherche dans le nom et la description, sans tenir compte de la casse. `status` ne s'applique qu'aux tâches. Résultats triés par `log_date` puis `created_at`.

**Symboles.** `TODO` `•`, `DONE` `×`, `MIGRATED` `>`, `SCHEDULED` `<`, `ABANDONED` `•` avec nom barré (`~~nom~~`) à l'affichage, événement `○`, note `–`, priorité `*`, idée `!`. La propriété `symbol` des modèles ne retourne que le symbole. Le barré est appliqué par `display.py`.

## 3. `bujo/exceptions.py` (Joseph)

```
BujoError(Exception)
├── EmptyNameError             nom vide ou composé d'espaces
├── InvalidDateError           date, heure ou période invalide
├── EntryNotFoundError         identifiant introuvable
├── InvalidStateTransitionError   changement d'état interdit (y compris migrer une note)
├── CollectionError            collection inconnue ou déjà existante
└── PersistenceError           lecture ou écriture de fichier impossible, ou données invalides
```

## 4. `bujo/models.py` (Joseph)

Énumérations (`Enum`) :
- `EntryType` : `TASK = "task"`, `EVENT = "event"`, `NOTE = "note"`
- `TaskStatus` : `TODO = "todo"`, `DONE = "done"`, `MIGRATED = "migrated"`, `SCHEDULED = "scheduled"`, `ABANDONED = "abandoned"`
- `Signifier` : `NONE = ""`, `PRIORITY = "*"`, `IDEA = "!"`

`Entry(ABC)`
- Constructeur : `Entry(name: str, description: str = "", log_date: date | None = None, signifier: Signifier = Signifier.NONE, collection: str | None = None, entry_id: str | None = None, created_at: datetime | None = None)`. Les deux derniers paramètres servent au rechargement JSON. `log_date` vaut aujourd'hui par défaut.
- Attributs : `entry_id: str`, `name: str`, `description: str`, `log_date: date`, `created_at: datetime`, `signifier: Signifier`, `collection: str | None`.
- Propriétés abstraites : `entry_type -> EntryType`, `symbol -> str`.
- Sérialisation : `to_dict() -> dict[str, Any]`, `from_dict(data) -> Entry` (classmethod qui aiguille sur la clé `"type"`). Les dates sont écrites au format ISO 8601. Données invalides : `PersistenceError`.
- Égalité et hachage fondés sur `entry_id`.

`Task(Entry)`
- Attributs en plus : `status: TaskStatus` (défaut `TODO`), `migrated_to: str | None`, `migrated_from: str | None`.
- Méthodes : `complete() -> None`, `abandon() -> None`, `mark_migrated() -> None`, `mark_scheduled() -> None`. Chacune vérifie la table de la section 2. Propriété utile : `is_pending -> bool` (vrai si `TODO`).

`Event(Entry)`
- Constructeur : `Event(name, event_date: date, description="", event_time: time | None = None, signifier=..., collection=None, entry_id=None, created_at=None)`. `log_date` est fixé à `event_date`.
- Attributs en plus : `event_date: date`, `event_time: time | None`.

`Note(Entry)` : aucun attribut en plus.

Éléments utilitaires publics de `models.py` : `validate_name`, `validate_date`, `validate_time`, `ALLOWED_TRANSITIONS`, `TASK_SYMBOLS`, `EVENT_SYMBOL`, `NOTE_SYMBOL`, `WEEKDAYS`, `MONTHS` (noms de jours et de mois en français, partagés par `display.py` et `persistence.py`).

## 5. `bujo/journal.py` (Shems)

Vues (créées par le `Journal`, lecture seule) :
- `DailyLog(log_date: date, entries: list[Entry])` : méthodes `get_pending_tasks()`, `get_entries_by_type(entry_type)`.
- `MonthlyLog(year: int, month: int, entries: list[Entry])` : méthodes `get_all_entries()`, `get_pending_tasks()`, `get_daily_logs() -> dict[date, DailyLog]`.
- `FutureLog(months: dict[tuple[int, int], list[Entry]])` : méthodes `get_entries_for_month(year, month)` et `get_months()`.

Données de référence :
- `Collection(name: str, description: str = "")` : attributs `name`, `description`. `name` non vide (`EmptyNameError`).
- `Index()` : attribut `references: dict[str, str]` ; méthodes `register(label, location)`, `unregister(label)`, `list_all() -> list[tuple[str, str]]`. Le `Journal` y enregistre automatiquement chaque collection créée.

`Journal(title: str = "Mon Bullet Journal", clock: Callable[[], date] = date.today)`. Le paramètre `clock` permet de figer « aujourd'hui » dans les tests.
- Attributs : `title`, `entries: dict[str, Entry]`, `collections: dict[str, Collection]`, `index: Index`.

| Domaine | Méthodes |
|---|---|
| Ajout | `add_task(name, description="", log_date=None, signifier=Signifier.NONE, collection=None) -> Task` ; `add_event(name, event_date, description="", event_time=None, signifier=Signifier.NONE, collection=None) -> Event` ; `add_note(name, description="", log_date=None, signifier=Signifier.NONE, collection=None) -> Note` |
| Lecture | `get_entry(entry_id) -> Entry` (sinon `EntryNotFoundError`) ; `get_pending_tasks(log_date: date \| None = None) -> list[Task]` ; `find_by_name(name) -> list[Entry]` (facilité secondaire) |
| Cycle de vie | `complete_task(entry_id) -> Task` ; `abandon_task(entry_id) -> Task` |
| Suppression | `delete_entry(entry_id) -> None` |
| Modification | `update_entry(entry_id, name, description="", signifier=Signifier.NONE, event_time=None) -> Entry` : remplace le nom, la description et le signifiant (et l'heure d'un événement) ; tout est vérifié avant la première modification ; l'identifiant, la date, la collection et l'état ne changent pas |
| Migration | `migrate_task_to_day(entry_id, target_date) -> Task` ; `migrate_task_to_month(entry_id, target_year, target_month) -> Task` ; `schedule_task_to_future(entry_id, target_year, target_month) -> Task` ; `migrate_day(source, target=None) -> list[Task]` ; `migrate_month(year, month) -> list[Task]` |
| Vues | `get_daily_log(log_date) -> DailyLog` ; `get_monthly_log(year, month) -> MonthlyLog` ; `get_future_log() -> FutureLog` |
| Collections | `create_collection(name, description="") -> Collection` (nom déjà pris : `CollectionError`) ; `add_to_collection(entry_id, name) -> None` (collection inconnue : `CollectionError`) ; `remove_from_collection(entry_id) -> None` ; `get_collection_entries(name) -> list[Entry]` ; `delete_collection(name) -> None` (les entrées gardent leur existence, `collection` repasse à `None`) |
| Recherche | `search(query: str \| None = None, entry_type: EntryType \| None = None, status: TaskStatus \| None = None, signifier: Signifier \| None = None, start_date: date \| None = None, end_date: date \| None = None) -> list[Entry]` |
| Sérialisation | `to_dict() -> dict[str, Any]` ; `Journal.from_dict(data, clock=date.today) -> Journal` (classmethod) |

Toute action de l'utilisateur est tracée par `logging` (INFO). Les échecs des actions du `Journal` sont journalisés (ERROR) avant d'être levés.

## 6. `bujo/display.py` (Joseph)

- `format_entry(entry: Entry) -> str` : `[signifiant ]symbole nom`. Événement : `○ 09:30 nom` si une heure existe. Tâche abandonnée : nom entouré de `~~`.
- `format_daily_log(daily_log: DailyLog) -> str` : titre, entrées, nombre de tâches en attente.
- `format_monthly_log(monthly_log: MonthlyLog) -> str` : titre, puis les jours qui ont des entrées.
- `format_collection(collection: Collection, entries: list[Entry]) -> str`.
- `format_legend() -> str` : rappel des symboles.

Des paramètres facultatifs (avec valeur par défaut) peuvent être ajoutés sans prévenir ; les paramètres existants ne changent pas.

`Journal.today` est une propriété (date du jour selon l'horloge). `Journal.find_by_name(name)` ne retourne que les entrées de ce nom (casse ignorée).

## 7. `bujo/persistence.py` et `bujo/logger.py` (Manohisoa)

- `save_journal_to_json(journal: Journal, filepath: str | PathLike) -> None` : UTF-8, indentation 2, écriture atomique (fichier temporaire puis remplacement), dossiers parents créés. Erreur système : `PersistenceError`.
- `load_journal_from_json(filepath: str | PathLike, clock=date.today) -> Journal` : taille maximale 10 Mo (`MAX_FILE_SIZE`), `PersistenceError` si fichier absent, JSON invalide, version inconnue, clé manquante ou type incorrect. Jamais de `pickle`.
- `export_daily_log_to_markdown(daily_log: DailyLog, filepath) -> str` et `export_monthly_log_to_markdown(monthly_log: MonthlyLog, filepath) -> str` : écrivent le fichier et retournent le texte Markdown.
- `setup_logger(name: str = "bujo", log_dir: str | Path = "logs") -> logging.Logger` : crée `debug.log` (tous niveaux) et `error.log` (ERROR et CRITICAL), format `date | niveau | module | message`. Appels répétés sans doublon de lignes.
- Les autres modules ne configurent jamais le logging : ils font `logger = logging.getLogger(__name__)`.

Format JSON :

```json
{
  "version": 1,
  "title": "Mon Bullet Journal",
  "entries": [
    {"type": "task", "entry_id": "...", "name": "...", "description": "",
     "log_date": "2026-12-01", "created_at": "2026-12-01T08:30:00",
     "signifier": "*", "collection": null,
     "status": "todo", "migrated_to": null, "migrated_from": null}
  ],
  "collections": [{"name": "Lectures", "description": ""}],
  "index": {"Lectures": "collection"}
}
```

Un événement ajoute `event_date` et `event_time` (`"HH:MM:SS"` ou `null`).

## 8. Conventions de code et de test

- Type hints partout, docstrings Google sur modules, classes, fonctions et méthodes. PEP 8 vérifié par `flake8`.
- Identifiants de code en anglais, docstrings et commentaires en français.
- Chaque responsable écrit les tests de ses modules, cas d'erreur compris (nom vide, date invalide, transition interdite, entrée introuvable, fichier corrompu).
- Les tests ne dépendent jamais de la date du jour : ils utilisent `Journal(clock=...)` avec la fixture de `conftest.py`.
- Couverture supérieure à 90 %, imposée par la CI.

## 9. Workflow Git

- Jamais de commit direct sur `main`. Une branche par sujet, une Pull Request par fonctionnalité.
- Commits courts et explicites, préfixés (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
- Une relecture par un autre membre avant fusion (Manohisoa relit Joseph, Joseph relit Shems, Shems relit Manohisoa). CI verte obligatoire.
- Ordre de fusion : `exceptions.py` et `models.py` en premier, puis `journal.py` et `persistence.py`, puis `display.py`.
- Tags de version `vX.Y.Z` pour les versions stables.

## 10. Définition de « terminé »

Code typé et documenté, tests (cas d'erreur compris) verts, `flake8` et `pydocstyle` propres, couverture au-dessus de 90 %, documentation à jour, Pull Request relue et fusionnée.
