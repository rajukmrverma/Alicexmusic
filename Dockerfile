FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

# ffmpeg: audio stream ke liye. build-essential: tgcrypto ko compile karne ke liye (gcc chahiye).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
