FROM mcr.microsoft.com/dotnet/runtime:10.0 AS dotnet-runtime

FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libicu-dev \
    libssl3 \
    ca-certificates \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

COPY --from=dotnet-runtime /usr/share/dotnet /usr/share/dotnet
RUN ln -s /usr/share/dotnet/dotnet /usr/bin/dotnet

ENV DOTNET_ROOT=/usr/share/dotnet \
    DOTNET_CLI_HOME=/tmp/dotnet \
    DOTNET_NOLOGO=true \
    DOTNET_CLI_TELEMETRY_OPTOUT=1

COPY PascalABCNET-Console-net10.zip /tmp/pabc.zip
RUN python -c "import zipfile, os; z=zipfile.ZipFile('/tmp/pabc.zip'); [os.makedirs(os.path.dirname('/opt/pabc/'+n.replace('\\\\','/')), exist_ok=True) or open('/opt/pabc/'+n.replace('\\\\','/'),'wb').write(z.read(n)) for n in z.namelist() if not n.endswith(('/','\\\\'))]" && \
    rm /tmp/pabc.zip

RUN useradd -m student

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/Data_Folder/Solutions_Folder && \
    chown -R student:student /app/Data_Folder/Solutions_Folder && \
    chmod 700 /app/Data_Folder

EXPOSE 5000

CMD ["python", "Sait_Logic_Folder/main.py"]