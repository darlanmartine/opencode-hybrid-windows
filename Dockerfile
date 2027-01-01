FROM python:3.12-slim

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir psutil pypdf reportlab matplotlib

EXPOSE 4000 4050 4060

CMD ["python", "proxy_hibrido.py"]
