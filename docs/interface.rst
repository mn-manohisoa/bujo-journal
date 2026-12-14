Interface graphique
===================

L'interface Streamlit (``app/streamlit_app.py``) s'appuie uniquement sur
l'API publique de ``bujo`` : elle ne contient aucune règle métier.

Lancer l'interface
------------------

.. code-block:: bash

   pip install "bujo-journal-ing1[gui]"   # ou : pip install -r requirements.txt
   streamlit run app/streamlit_app.py

L'application s'ouvre sur http://localhost:8501.

Comptes utilisateurs
--------------------

La page d'accueil propose deux onglets :

- **Se connecter** : identifiant et mot de passe ;
- **Créer un compte** : identifiant, mot de passe (deux fois) et nom du
  journal.

Règles pour les comptes :

- l'identifiant fait de 1 à 32 caractères, parmi les lettres sans accent,
  les chiffres, ``_`` et ``-`` ;
- le mot de passe fait au moins 8 caractères.

Les comptes sont gérés par :class:`~bujo.security.UserStore`. Chaque
journal est chiffré avec une clé dérivée du mot de passe et enregistré
après chaque action. Le mot de passe reste seulement en mémoire, le temps
de la session, et n'est jamais écrit sur le disque.

Par défaut, les données sont rangées dans ``~/.bujo``. Pour utiliser un
autre dossier, définir la variable d'environnement ``BUJO_DATA_DIR``.

Les vues
--------

- **Jour** : entrées d'une date, ajout de tâches, d'événements et de notes,
  migration de toutes les tâches en attente au lendemain.
- **Mois** : entrées du mois regroupées par jour, migration au mois
  suivant.
- **Collections** : création de collections thématiques et ajout
  d'entrées.

Actions possibles sur chaque tâche en attente :

- la terminer ;
- l'abandonner ;
- la migrer vers une autre date ;
- la planifier dans un mois futur ;
- la supprimer.

Toute entrée (tâche, événement ou note) peut aussi être modifiée avec le
bouton crayon : un formulaire prérempli permet de changer son nom, sa
description, son signifiant et, pour un événement, son heure. Pour changer
une tâche de jour, on utilise la migration.

Les cartes sont colorées selon le type d'entrée. Le volet latéral rappelle
la légende des symboles et propose l'interrupteur **Mode nuit**, aussi
présent sur la page de connexion : il passe l'interface en thème sombre
pour toute la session. Chaque vue propose une « Version texte » produite
par :mod:`bujo.display`.

Avec Docker
-----------

.. code-block:: bash

   docker build -t bujo .
   docker run --rm -p 8501:8501 -v bujo-data:/data bujo

Les comptes et les journaux sont conservés dans le volume ``bujo-data``.
