# Ubuntu instalation

sudo apt update
sudo apt install -y libgl1 libglib2.0-0
sudo apt install -y libsm6 libxext6 libxrender-dev
sudo apt install nginx -y

sudo nano /etc/nginx/sites-available/fastapi
```
server {
    listen 80;
    server_name dev.oriane.xyz;

    location /admin/ {
        proxy_pass http://127.0.0.1:3000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ai/ {
        rewrite ^/ai/(.*)$ /$1 break;
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

sudo ln -s /etc/nginx/sites-available/fastapi /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d dev.oriane.xyz

git fetch --all
git checkout dev
git pull origin dev

python3 -m venv venv
source venv/bin/activate

pip install --no-cache-dir --upgrade pip
pip install --no-cache-dir -r requirements.txt

pip list | grep "fastapi\|uvicorn"



cp .env.sample .env

uvicorn app:app --host 0.0.0.0 --port 8000

# Run it in the background
tmux new -s fastapi
