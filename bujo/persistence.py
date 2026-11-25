"""Sauvegarde et rechargement du journal en JSON, et export en Markdown.

Sécurité : le format est du JSON pur (jamais ``pickle``, qui peut exécuter
du code au chargement). Les données lues sont validées, la taille du fichier
est limitée, et l'écriture est atomique : un fichier temporaire est écrit
puis renommé, pour ne jamais laisser un journal à moitié écrit.
""" 
