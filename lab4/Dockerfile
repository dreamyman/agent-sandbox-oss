FROM python:3.10-slim
WORKDIR /app
RUN pip install fastapi uvicorn
COPY worker.py .
CMD ["uvicorn", "worker:app", "--host", "0.0.0.0", "--port", "80"]
