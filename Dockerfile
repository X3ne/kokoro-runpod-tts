# torch + CUDA from the official PyTorch runtime image.
FROM pytorch/pytorch:2.7.1-cuda12.6-cudnn9-runtime

ENV DEBIAN_FRONTEND=noninteractive
# espeak-ng = Kokoro G2P fallback (required for French); libsndfile1 = soundfile.
RUN apt-get update \
  && apt-get install -y --no-install-recommends espeak-ng libsndfile1 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY download_model.py handler.py ./
RUN python download_model.py

CMD ["python", "-u", "handler.py"]
