FROM nvcr.io/nvidia/l4t-jetpack:r36.2.0

WORKDIR /workspace

# install python + pip
RUN apt-get update && apt-get install -y \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip3 install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python3", "app.py"]
