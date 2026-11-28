FROM python:3.10-slim

# Устанавливаем .NET Runtime напрямую из встроенного репозитория Debian (без внешних ссылок)
RUN apt-get update && apt-get install -y --no-install-recommends \
    dotnet-runtime-8.0 \
    wget \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV DOTNET_NOLOGO=true \
    DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    DOTNET_GCHeapHardLimit=0x10000000

# Скачиваем и распаковываем консольный компилятор PascalABC.NET
RUN mkdir -p /opt/pabc && \
    wget -q https://pascalabc.net -O /tmp/pabc.zip && \
    unzip -q /tmp/pabc.zip -d /opt/pabc && \
    rm /tmp/pabc.zip

# Создаём базовый runtimeconfig.json для запуска .exe через dotnet
RUN echo '{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}' > /opt/pabc/pabc.runtimeconfig.json

RUN useradd -m student

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/Data_Folder/Solutions_Folder && \
    chown -R student:student /app/Data_Folder/Solutions_Folder && \
    chmod 700 /app/Data_Folder

EXPOSE 5000

CMD ["python", "Sait_Logic_Folder/main.py"]