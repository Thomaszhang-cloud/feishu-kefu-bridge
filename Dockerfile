FROM python:3.11-slim
RUN apt-get update && apt-get install -y wget gnupg tzdata && rm -rf /var/lib/apt/lists/*
RUN pip install playwright && playwright install chromium && playwright install-deps
RUN pip install flask playwright requests pyyaml
WORKDIR /app
COPY app.py .
COPY config.yaml .
ENV FLASK_APP=app.py
ENV PORT=5000
EXPOSE 5000
CMD ["python", "app.py"]