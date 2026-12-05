# docker/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instala dependências do sistema necessárias (curl para o healthcheck, gcc para compilar libs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia os arquivos de dependências primeiro (para aproveitar o cache do Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código
COPY . .

# Expõe a porta que o FastAPI vai rodar
EXPOSE 8000

# Comando para iniciar a aplicação (ajuste se o seu main.py estiver em outro caminho)
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]