FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY part1_backend.py part1_io.py part2_ui.py part3_js.py strata_license.py StrataBlindagem_Final.py ./
EXPOSE 8090
CMD ["python", "StrataBlindagem_Final.py"]
