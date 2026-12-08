#Image officielle Python légère (compatible Python >= 3.10)
FROM python:3.12-slim

# Évite la création de fichiers .pyc et force l'affichage immédiat des logs dans le terminal
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Répertoire de travail dans le conteneur
WORKDIR /workspace

# Installation des dépendances (pour pouvoir exécuter les tests et la démo)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source, des tests et la démo
COPY bujo/ ./bujo/
COPY app/ ./app/
COPY .streamlit/ ./.streamlit/
COPY tests/ ./tests/
COPY examples/ ./examples/
COPY .flake8 .pydocstyle ./

# Création du dossier logs pour la démonstration
RUN mkdir -p logs

# Dossier des comptes et des journaux chiffrés (à monter en volume)
ENV BUJO_DATA_DIR=/data
VOLUME ["/data"]

# Exposition du port par défaut de Streamlit
EXPOSE 8501

# Commande par défaut : lance l'interface graphique Streamlit accessible depuis l'hôte
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]