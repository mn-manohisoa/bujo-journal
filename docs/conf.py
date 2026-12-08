"""Configuration Sphinx de la documentation du Bullet Journal (bujo).

La documentation de l'API est générée automatiquement à partir des
docstrings Google du paquet ``bujo`` grâce aux extensions ``autodoc`` et
``napoleon``. Génération recommandée, sans aucun avertissement toléré :
``sphinx-build -W -b html docs docs/_build/html``.
"""

from __future__ import annotations

from pathlib import Path
import sys

# Rend le paquet ``bujo`` importable depuis la racine du dépôt.
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from bujo import __version__  # noqa: E402

# -- Informations du projet -------------------------------------------------

project = "Bullet Journal (bujo)"
author = (
    "Manohisoa MBELO NDRIAMANAMPY, Joseph KOUTO-MESSAN, Shems BOUDJEBINA"
)
copyright = f"2026, {author}"
# La version vient du paquet : elle ne peut pas être en retard sur le code.
release = __version__
version = ".".join(release.split(".")[:2])
language = "fr"

# -- Configuration générale -------------------------------------------------

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

exclude_patterns = ["_build", "build"]

# Les `textes` entre accents graves simples s'affichent comme du code,
# sans tentative de lien (évite les avertissements de références ambiguës).
default_role = "literal"

# -- autodoc ----------------------------------------------------------------

autoclass_content = "both"
autodoc_member_order = "bysource"
# Types affichés dans la signature : les listes Args des docstrings restent
# les seules listes de paramètres (pas de doublon classe / __init__).
autodoc_typehints = "signature"
autodoc_default_options = {
    "members": True,
    "show-inheritance": True,
}

# -- napoleon (docstrings Google) -------------------------------------------

napoleon_google_docstring = True
napoleon_numpy_docstring = False
# Les sections ``Attributes`` deviennent des champs ``:ivar:`` : évite les
# doublons avec les propriétés documentées par autodoc.
napoleon_use_ivar = True

# -- Sortie HTML ------------------------------------------------------------

html_theme = "alabaster"
html_title = "Bullet Journal (bujo)"
