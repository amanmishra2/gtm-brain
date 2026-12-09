FROM python:3.12-slim

WORKDIR /srv
COPY pyproject.toml .
COPY app app
# Editable, so the service finds context/, playbooks/ and prompts/ next to app/.
RUN pip install --no-cache-dir -e .
COPY context context
COPY playbooks playbooks
COPY prompts prompts

RUN useradd --system --no-create-home brain
USER brain
ENV PORT=8080 PYTHONUNBUFFERED=1
# exec keeps uvicorn as PID 1, so Cloud Run's stop signal reaches it and requests can finish.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
