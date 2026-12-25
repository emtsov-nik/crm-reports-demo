FROM node:22-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY --from=frontend /build/dist frontend/dist
RUN useradd --create-home demo && chown demo /srv
USER demo
CMD ["uvicorn", "app.asgi:app", "--host", "0.0.0.0", "--port", "8030"]
