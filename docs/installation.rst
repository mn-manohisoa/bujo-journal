Installation
============

Prérequis : Python 3.10 ou plus. La seule dépendance d'exécution est
``cryptography`` (chiffrement des journaux). L'interface graphique demande
aussi ``streamlit``. Les outils de développement (tests, qualité,
documentation) sont listés dans ``requirements.txt`` et
``environment.yml``.

Depuis PyPI
-----------

.. code-block:: bash

   pip install bujo-journal-ing1          # bibliothèque seule
   pip install "bujo-journal-ing1[gui]"   # avec l'interface Streamlit

Le paquet s'importe sous le nom ``bujo``.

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
   flake8 bujo app tests examples
   pydocstyle bujo app tests examples

Générer cette documentation
---------------------------

.. code-block:: bash

   sphinx-build -W -b html docs docs/_build/html

L'option ``-W`` transforme tout avertissement en erreur : la documentation
doit se générer sans aucun avertissement. Le résultat s'ouvre dans
``docs/_build/html/index.html``.
