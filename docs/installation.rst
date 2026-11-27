Installation
============

Prérequis : Python 3.10 ou plus. La bibliothèque n'a aucune dépendance
d'exécution ; les outils de développement (tests, qualité, documentation)
sont listés dans ``requirements.txt`` et ``environment.yml``.

Récupérer le projet
-------------------

.. code-block:: bash

   git clone https://github.com/mn-manohisoa/bujo-journal.git
   cd bujo-journal

Créer l'environnement
---------------------

Avec ``pip`` :

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate        # Windows : .venv\Scripts\activate
   pip install -r requirements.txt

Avec ``conda`` :

.. code-block:: bash

   conda env create -f environment.yml

Vérifier l'installation
-----------------------

.. code-block:: bash

   pytest
   flake8 bujo tests examples
   pydocstyle bujo

Générer cette documentation
---------------------------

.. code-block:: bash

   sphinx-build -W -b html docs docs/_build/html

L'option ``-W`` transforme tout avertissement en erreur : la documentation
doit se générer sans aucun avertissement. Le résultat s'ouvre dans
``docs/_build/html/index.html``.
