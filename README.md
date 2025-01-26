# Oriane-AI-Server

## Getting started

Make sure to have installed python 3.11 in your machine.

https://www.python.org/downloads/release/python-3110/

### Run it with the virtual enviroment (Recommended)

- For MacOS and Linux:
```bash
which python3
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py # 1. For development, 
              # OR
python main.py # 2. For production
```

- For Windows:
```bash
.venv\Scripts\Activate.ps1
```

### Run it for development run hot-reloading with uvicorn:
```bash
uvicorn app:app --host 0.0.0.0 --port 8080 --reload
```

### Run it with you local python3 (Not recommended)
```bash
python3 install -r requirements.txt
python3 main.py
```


> Server should be running on: [localhost](http://localhost:8080/)
> API Swagger: http://localhost:8080/docs

## Run it with Docker

1. Install and/or run Docker Desktop:

https://docs.docker.com/desktop/

2. Once Docker is running, execute the following command:

```bash
docker build -t dev/oriane-ai-server .
```

Once is built, run the container by:

```bash
docker run -p 8080:8080 dev/oriane-ai-server
```

In your browser navigate to: http://localhost:8080/docs

## Contribute

