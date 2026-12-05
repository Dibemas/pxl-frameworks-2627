# Your service: the base image plus your code and your model. Rebuilds in seconds.
ARG BASE_IMAGE=ghcr.io/dibemas/pxl-lab4-base:2627
FROM ${BASE_IMAGE}

COPY --chown=app:app app/ ./app/
COPY --chown=app:app model/ ./model/
COPY --chown=app:app samples/ ./samples/
COPY --chown=app:app check.py preflight.py ./

EXPOSE 8000 8501
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
