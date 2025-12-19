# ===============================
# BASE IMAGE
# ===============================
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# ===============================
# SYSTEM DEPENDENCIES
# ===============================
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ===============================
# INSTALL PYTHON DEPENDENCIES
# ===============================
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ===============================
# COPY APPLICATION CODE
# ===============================

COPY src/ /app/src

EXPOSE 8000

ENTRYPOINT ["python", "-m", "src.main"]
