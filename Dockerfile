FROM python:3.11-slim
WORKDIR /workspace/backend
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY datasets /workspace/datasets
WORKDIR /workspace/backend
ENV PYTHONPATH=/workspace/backend
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
