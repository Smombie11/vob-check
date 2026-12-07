FROM node:20-slim AS frontend-build

WORKDIR /app/frontend
ENV NEXT_PUBLIC_API_URL=/api/v1
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs \
    npm \
    tesseract-ocr \
    tesseract-ocr-deu \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./

COPY --from=frontend-build /app/frontend/.next/standalone /app/frontend/standalone
COPY --from=frontend-build /app/frontend/.next/static /app/frontend/standalone/.next/static
COPY --from=frontend-build /app/frontend/public /app/frontend/standalone/public

COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

EXPOSE 8000
CMD ["/app/start.sh"]
