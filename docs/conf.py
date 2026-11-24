"""Configuration de la documentation Sphinx."""

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

project = "bujo"
author = "Manohisoa MBELO NDRIAMANAMPY, Joseph KOUTO-MESSAN, Shems BOUDJEBINA"
language = "fr"
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]
autodoc_member_order = "bysource"
autodoc_typehints = "description"
napoleon_google_docstring = True
exclude_patterns = ["build"]
html_theme = "alabaster"
