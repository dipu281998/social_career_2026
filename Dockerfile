FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY --chmod=755 . .
RUN --mount=type=secret,id=pip_ca set -eu; \
    if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi; \
    apt-get update; \
    apt-get install -y --no-install-recommends gcc libc6-dev default-libmysqlclient-dev pkg-config libmariadb3; \
    pip install --no-cache-dir -r requirements.txt; \
    apt-get purge -y --auto-remove gcc libc6-dev default-libmysqlclient-dev pkg-config; \
    apt-get clean; \
    useradd -U -M -s /usr/sbin/nologin career; \
    install -d -o career -g career /app/uploads; \
    SC_SECRET=$(python -c "import secrets;print(secrets.token_urlsafe(64))") MYSQL_PASSWORD=build-only python manage.py collectstatic --noinput
USER career
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--workers=1", "--threads=4", "--access-logfile=-", "config.wsgi:application"]
