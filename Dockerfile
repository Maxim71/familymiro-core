FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt || pip install --no-cache-dir django waitress pypdf pypdfium2
COPY . .
EXPOSE 8080
CMD ["waitress-serve", "--listen=0.0.0.0:8080", "--threads=8", "core.wsgi:application"]
