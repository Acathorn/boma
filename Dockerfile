# One image for every Boma container (services, ctl, demo agent, probe).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    BOMA_HOME=/app

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Mount points exist in the image with the right owner, so new named volumes inherit it.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin boma \
 && mkdir -p /data /snapshots /lab/sheets /lab/whatsapp /lab/gmail /lab/approvals /lab/agent \
 && chown -R 10001:10001 /data /snapshots /lab

COPY src ./src
COPY config ./config
COPY scenarios ./scenarios
COPY scripts ./scripts
COPY snapshot.yaml .

USER 10001
HEALTHCHECK --interval=5s --timeout=3s --retries=10 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('BOMA_PORT','8080'), timeout=2)" || exit 1
ENTRYPOINT ["python", "-m", "boma"]
