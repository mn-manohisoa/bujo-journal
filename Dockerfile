#Image officielle Python légère (compatible Python >= 3.10)
FROM python:3.12-slim

# Évite la création de fichiers .pyc et force l'affichage immédiat des logs dans le terminal
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Répertoire de travail dans le conteneur
WORKDIR /app

# Installation des dépendances (pour pouvoir exécuter les tests et la démo)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source, des tests et la démo
COPY bujo/ ./bujo/
COPY tests/ ./tests/
COPY examples/ ./examples/
COPY .flake8 .pydocstyle ./

# Création du dossier logs pour la démonstration
RUN mkdir -p logs

# Commande par défaut : exécute la suite de tests puis le script de démonstration
CMD ["sh", "-c", "pytest && python -m examples.demo"]