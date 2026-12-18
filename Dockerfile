# 1A's /v1 API, hosted PRIVATE on Fly.io (loan-precheck Week 17, its ADR-017): reachable only as bank-policy-qa.flycast from
# apps in the same Fly organisation; no public IP. The API has no login of its own, and /v1/answer calls paid models.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt      # includes en_core_web_lg (~425 MB) for name masking
COPY . .

# Logs (audit.jsonl and the answer audit) go to the volume, so they survive restarts and deploys.
RUN useradd --system --uid 10001 --user-group app && ln -s /data/logs /app/logs
# No start without ONEA_SERVICE_TOKEN. Masking model loaded before the port opens (cold-start fix, 18 Dec 2026).
ENV AUDIT_LOG=/data/logs/audit.jsonl ONEA_REQUIRE_TOKEN=1 ONEA_PRELOAD_MASKING=1
EXPOSE 8000
# The volume is mounted owned by root: make the log folder for the app user, then drop root (setpriv, util-linux).
CMD ["sh", "-c", "mkdir -p /data/logs && chown -R app:app /data && exec setpriv --reuid=app --regid=app --init-groups uvicorn app.api:app --host 0.0.0.0 --port 8000"]
