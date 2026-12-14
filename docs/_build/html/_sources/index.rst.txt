Bullet Journal (bujo)
=====================

``bujo`` est le moteur Python d'un Bullet Journal : une bibliothèque de
classes et de fonctions réutilisables qui permet de tenir un journal selon
la méthode du *rapid logging*. Une interface graphique Streamlit, avec
comptes utilisateurs et journaux chiffrés, est fournie à part dans
``app/streamlit_app.py``.

Fonctionnalités principales :

- trois types d'entrées : tâches (``•``), événements (``○``) et notes
  (``–``) ;
- cycle de vie des tâches : à faire (``•``), terminée (``×``), migrée
  (``>``), planifiée (``<``), abandonnée (nom barré) ;
- rangement des entrées par jour, par mois, dans le futur ou dans des
  collections ;
- migration des tâches non terminées ;
- recherche par texte, type, état, signifiant et période ;
- sauvegarde et rechargement du journal en JSON, export Markdown ;
- comptes multi-utilisateurs : mots de passe hachés (PBKDF2) et journaux
  chiffrés (Fernet) ;
- interface graphique : vues jour, mois et collections.

.. toctree::
   :maxdepth: 2
   :caption: Sommaire

   installation
   utilisation
   interface
   api

Index
-----

* :ref:`genindex`
* :ref:`modindex`
