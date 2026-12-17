# RCS private academic preview on Azure Container Apps (linux/amd64).
FROM python:3.12-slim-bookworm
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 ca-certificates && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --create-home rcs
COPY requirements-rcs-postgres-linux.txt /app/
RUN python -m pip install --no-cache-dir --no-deps --require-hashes -r requirements-rcs-postgres-linux.txt
COPY src/rcs /app/src/rcs
COPY scripts/run_rcs_render_preview.py /app/scripts/run_rcs_render_preview.py
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000
EXPOSE 10000
CMD ["python", "scripts/run_rcs_render_preview.py"]
