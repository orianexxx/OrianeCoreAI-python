# Oriane-AI-Server

## Getting started

Make sure to have intalled python 3.11 in your local enviropment.

https://www.python.org/downloads/release/python-3110/

```bash
python3 install -r requirements.txt
python3 main.py
```

Server is running on localhost:8000

API Swagger: http://localhost:8000/docs

## Run it with Docker

Install and/or run Docker Desktop:

https://docs.docker.com/desktop/

Once Docker is running, execute the following command:

```bash
docker build -t dev/oriane-ai-server .
```

Once is built, run the container by:

```bash
docker run -p 8000:8000 dev/oriane-ai-server
```

In your browser navigate to: http://localhost:8000/docs

