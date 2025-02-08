# Ubuntu instalation

sudo apt update
sudo apt install -y libgl1 libglib2.0-0
sudo apt install -y libsm6 libxext6 libxrender-dev

git fetch --all
git checkout dev
git pull origin dev

python3 -m venv venv
source venv/bin/activate

pip install --no-cache-dir --upgrade pip
pip install --no-cache-dir -r requirements.txt

pip list | grep "fastapi\|uvicorn"

cp .env.sample .env

uvicorn main:app --host 0.0.0.0 --port 8000
