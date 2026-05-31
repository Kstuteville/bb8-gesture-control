FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY robot.py .
COPY adapters/ ./adapters/

CMD ["python", "robot.py"]
