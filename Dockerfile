FROM node:24.11.1-bookworm-slim AS web
WORKDIR /app
COPY package.json package-lock.json ./
COPY apps/web/package.json apps/web/package.json
RUN npm ci
COPY apps/web apps/web
COPY packages/shared packages/shared
COPY docs/flagship/evaluation/review-v1.json docs/flagship/evaluation/review-v1.json
RUN npm run build

FROM python:3.11.11-slim-bookworm
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng ca-certificates && rm -rf /var/lib/apt/lists/*
COPY apps/api/requirements.txt apps/api/requirements.txt
COPY apps/api/requirements-tooling.txt apps/api/requirements-tooling.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: -r apps/api/requirements-tooling.txt && python -m pip install --no-cache-dir -r apps/api/requirements.txt
COPY scripts/phase-5 scripts/phase-5
RUN python scripts/phase-5/install-model.py --destination /app/assets
COPY apps/api/supportloop apps/api/supportloop
COPY fixtures fixtures
COPY scripts/phase-0/corpus.json scripts/phase-0/corpus.json
COPY scripts/phase-0/supabase-prod-ca-2021.crt scripts/phase-0/supabase-prod-ca-2021.crt
COPY --from=web /app/apps/web/dist apps/web/dist
RUN useradd --create-home supportloop
COPY scripts/phase-7/check-linux-runtime.py scripts/phase-7/check-linux-runtime.py
USER supportloop
RUN python scripts/phase-7/check-linux-runtime.py
ENV APP_ENV=production
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn supportloop.main:app --app-dir apps/api --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --ws websockets --ws-max-size 4096 --ws-max-queue 16 --no-proxy-headers --no-access-log"]
