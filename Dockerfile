FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

VOLUME ["/app/data"]
ENV DATABASE_URL_SYNC=sqlite:///data/rabbitry.db

CMD ["python", "main.py"]
