FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 YOLO_AUTOINSTALL=false
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-cloud.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-cloud.txt
COPY nba_assist ./nba_assist
COPY web ./web
EXPOSE 8768
CMD ["python","-m","nba_assist.server","--root","/data","--allowed-root","/workspace","--host","0.0.0.0","--port","8768"]
