FROM python:3.11-slim

# Variables d'environnement Poetry
ENV POETRY_VERSION=1.8.2 \
    POETRY_HOME=/opt/poetry \
    POETRY_VENV=/opt/poetry-venv \
    POETRY_CACHE_DIR=/opt/.cache \
    # Ne pas créer de venv supplémentaire dans le conteneur
    POETRY_VIRTUALENVS_CREATE=false \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Installer Poetry dans un venv isolé (bonne pratique)
RUN python3 -m venv $POETRY_VENV \
    && $POETRY_VENV/bin/pip install --upgrade pip \
    && $POETRY_VENV/bin/pip install poetry==${POETRY_VERSION}

# Ajouter Poetry au PATH
ENV PATH="${POETRY_VENV}/bin:${PATH}"

# Copier uniquement les fichiers de dépendances en premier
# (optimise le cache Docker : si les dépendances n'ont pas changé, pas de réinstall)
COPY pyproject.toml poetry.lock* ./

# Installer uniquement les dépendances de production (pas les dev)
RUN poetry install --only main --no-root

# Copier le reste du code
COPY . .

RUN mkdir -p run_logs

EXPOSE 8000

CMD ["uvicorn", "dashboard.app:app", "--host", "0.0.0.0", "--port", "8000"]
