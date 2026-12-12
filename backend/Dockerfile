FROM python:3.12-slim

WORKDIR /app
ENV HF_HOME=/app/.cache/huggingface
COPY pyproject.toml ./
RUN pip install --no-cache-dir ".[voice]"
COPY app ./app
COPY migrations ./migrations
COPY scripts ./scripts

RUN addgroup --system app && adduser --system --ingroup app appuser \
    && mkdir -p /app/.cache/huggingface \
    && chown -R appuser:app /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
