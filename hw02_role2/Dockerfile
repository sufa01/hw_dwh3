FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir psycopg2-binary==2.9.9 confluent-kafka==2.6.1 PyYAML==6.0.2
COPY . .
