FROM docker.io/python:3.14

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir -r requirements.txt

RUN ls -la

CMD ["python", "-u", "ingestion-worker.py"]



