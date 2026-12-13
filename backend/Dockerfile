FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app/src

RUN pip install --no-cache-dir pdm

COPY pyproject.toml pdm.lock ./

RUN pdm install --prod --no-lock --no-editable --no-self

COPY . .

CMD ["pdm", "run", "python", "-m", "user_backend"]
