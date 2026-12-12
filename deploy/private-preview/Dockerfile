# Linux host-network private preview only. No port is published by this image.
FROM python:3.12-slim
WORKDIR /app
COPY src/rcs /app/src/rcs
COPY scripts/run_rcs_private_preview.py /app/scripts/run_rcs_private_preview.py
RUN useradd --system --uid 10001 --create-home rcs
USER rcs
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python","scripts/run_rcs_private_preview.py"]
