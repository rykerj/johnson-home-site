FROM python:3.12-slim

WORKDIR /app

COPY private/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY private/ ./

EXPOSE 8091

CMD ["sh", "-c", "gunicorn app:app --bind 0.0.0.0:${PORT:-8091}"]
