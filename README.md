# OrianeCoreAI-python

For fast prototyping and testing.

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


## Deploy Docker to AWS

Push to AWS Elastic Container Registry (ECR):

1. Create an ECS task definition:
```bash
aws ecs register-task-definition --cli-input-json file://task-definition.json
```

2. Create an ECS service:
```bash
aws ecs create-service --cluster <your-cluster-name> --service-name oriane-ai-service --task-definition oriane-ai-task --desired-count 1
```

3. Check the service status:
```bash
aws ecs describe-services --cluster <your-cluster-name> --services oriane-ai-service
```

## Deploy to AWS EC2

### Step 1: Prerequisites

1. AWS Account: Ensure you have an AWS account.

2. AWS CLI: Install and configure the AWS CLI on your local machine.

  2.1. Install: https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html

  2.2. Configure: Run aws configure and provide your AWS credentials.

3. SSH Key Pair: Create an SSH key pair for accessing your EC2 instance.

  3.1. Create a key pair:
```bash
aws ec2 create-key-pair --key-name OrianeAIKey --query 'KeyMaterial' --output text > OrianeAIKey.pem
```
  3.2. Set permissions for the key file:
```bash
chmod 400 OrianeAIKey.pem
```

### Step 2: Connect to the EC2 instance

```bash
ssh -i OrianeAIKey.pem ubuntu@<public-ip>
```