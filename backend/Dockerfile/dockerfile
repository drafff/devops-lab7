FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir pdm

COPY pyproject.toml pdm.lock ./

RUN pdm install --prod --no-lock --no-editable

COPY . .

CMD ["pdm", "run", "python", "-m", "user_backend"]