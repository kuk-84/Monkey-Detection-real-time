FROM nvcr.io/nvidia/l4t-jetpack:r36.2.0

WORKDIR /workspace

RUN apt-get update && apt-get install -y \
    python3-pip \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir ultralytics --no-deps && \
    pip3 install --no-cache-dir opencv-python numpy

COPY . .

CMD ["python3", "app.py"]
