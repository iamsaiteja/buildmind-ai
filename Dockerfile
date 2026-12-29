FROM python:3.12-slim AS models
WORKDIR /work
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/*
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY training.txt .
RUN pip install --no-cache-dir -r training.txt
COPY fetch_model.py train.py concrete.py engine.py ./
RUN python concrete.py && python train.py && python fetch_model.py

FROM caddy:2-alpine AS proxy
FROM python:3.12-slim
WORKDIR /work
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates tesseract-ocr-eng tesseract-ocr poppler-utils && rm -rf /var/lib/apt/lists/*
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 HOME=/home/buildmind
RUN useradd -m buildmind
COPY --from=proxy /usr/bin/caddy /usr/local/bin/caddy
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=models /work/*.ubj /work/reference.npy /work/strength.json /work/models.json /work/helmet.onnx ./
COPY tools_api.py accounts.py mask.json app.py engine.py vision.py dashboard.py Caddyfile start.sh ./
COPY static static
COPY templates templates
USER buildmind
RUN python -c "import vision; import numpy as np; vision.helmets(np.zeros((200,200,3),dtype=np.uint8))"
EXPOSE 8080
CMD ["bash","start.sh"]
