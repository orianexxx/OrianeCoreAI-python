#!/bin/sh

apk add --no-cache \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1

pip install --no-cache-dir -r requirements.txt
