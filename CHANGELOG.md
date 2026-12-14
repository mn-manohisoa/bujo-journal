# Journal des modifications

Toutes les évolutions notables du projet sont consignées ici.

Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et le projet suit le [versionnage sémantique](https://semver.org/lang/fr/).

## [1.1.0] - 2026-12-15

### Ajouté
- Modification d'une entrée existante (`Journal.update_entry` dans `bujo/journal.py`)
  permettant de mettre à jour le nom, la description, le signifiant et l'heure d'un
  événement avec validation préalable.
- Bouton d'édition (icône crayon) dans l'interface web Streamlit (`app/streamlit_app.py`)
  pour modifier directement les entrées depuis les vues Jour, Mois et Collections.
- Versionnement de la documentation HTML compilée par Sphinx (`docs/_build/html/`).

### Modifié
- Réécriture complète de `README.md` (présentation, installation PyPI/Conda/dev,
  interface Streamlit, chiffrement multi-utilisateurs, Docker, documentation et
  procédure de release).
- Mise à jour de `CONTRAT_NOMMAGE.md` et `GUIDE_EQUIPE.md` pour refléter l'état
  final du dépôt et la chronologie de livraison.
- Exclusion explicite du répertoire local `data/` dans `.gitignore` et `.dockerignore`.

## [1.0.1] - 2026-12-08

### Ajouté

- Interface : interrupteur « Mode nuit » sur la page de connexion et
  dans le volet latéral, conservé pendant toute la session.

## [1.0.0] - 2026-12-08

Version de rendu du projet.

### Ajouté

- Comptes multi-utilisateurs et journaux chiffrés (module `bujo.security`) :
  - mots de passe hachés avec PBKDF2-HMAC-SHA256 ;
  - chiffrement Fernet ;
  - gestionnaire `UserStore` ;
  - exception `AuthenticationError`.
- `UserStore.save_user_journal` pour enregistrer le journal chiffré d'un
  utilisateur après avoir vérifié son mot de passe.
- `validate_username` et `MIN_PASSWORD_LENGTH` : l'identifiant ne contient
  que des lettres sans accent, des chiffres, `_` et `-` (32 caractères au
  plus), et le mot de passe compte au moins 8 caractères.
- Interface graphique :
  - page de connexion et de création de compte ;
  - un journal chiffré par utilisateur ;
  - nouveau design (cartes colorées par type d'entrée, badges, indicateurs
    du jour et du mois, thème) ;
  - dossier de données réglable avec `BUJO_DATA_DIR`.
- Documentation : `README.md` complet, `CHANGELOG.md`, licence MIT
  (`LICENSE`), page « Interface graphique ».
- Fichier `py.typed` : le paquet déclare ses annotations de types
  (PEP 561).
- Docker : volume `/data` pour conserver les comptes et les journaux.

### Modifié

- La documentation Sphinx lit sa version dans `bujo.__version__`.
- Streamlit 1.50 ou plus est requis pour l'interface.
- Statut du paquet : *Production/Stable*.

### Corrigé

- Sécurité : un identifiant comme `../dehors` permettait d'écrire le
  fichier chiffré hors du dossier des comptes (traversée de chemin). Ces
  identifiants sont désormais refusés, et un registre `users.json` modifié
  à la main ne peut plus désigner un fichier extérieur.

## [0.1.1] - 2026-12-04

### Ajouté

- Pipeline de publication sur tags `v*` (`cd.yml`), qui enchaîne :
  - les tests ;
  - la vérification du tag face à `__version__` ;
  - la construction du paquet ;
  - la publication sur TestPyPI puis sur PyPI.
- Première interface Streamlit : vues jour, mois et collections.
- `Dockerfile` et `.dockerignore`.
- Première publication sur PyPI.

## [0.1.0] - 2026-12-02

Première version assemblée, publiée sur TestPyPI.

### Ajouté

- Entrées du journal : tâches, événements et notes, avec leurs états, leurs
  signifiants et les exceptions métier.
- Journal :
  - Daily Log, Monthly Log et Future Log ;
  - migrations et planification des tâches ;
  - collections, index et recherche.
- Affichage texte avec les symboles du rapid logging.
- Sauvegarde JSON et export Markdown.
- Fichiers de log (`logs/debug.log`, `logs/error.log`).
- Script de démonstration et documentation Sphinx.
- Intégration continue : flake8, pydocstyle, pytest avec 90 % de
  couverture minimum, construction de la documentation.
- Configuration `pyproject.toml` pour la publication du paquet.

[1.0.1]: https://github.com/mn-manohisoa/bujo-journal/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/mn-manohisoa/bujo-journal/compare/v0.1.1...v1.0.0
[0.1.1]: https://github.com/mn-manohisoa/bujo-journal/releases/tag/v0.1.1
[0.1.0]: https://test.pypi.org/project/bujo-journal-ing1/0.1.0/
