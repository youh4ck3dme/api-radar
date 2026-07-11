# backend/app/gunicorn_conf.py

import multiprocessing
import os

# Server socket — port 8000 matches docker-compose and README
bind = ["0.0.0.0:8000"]
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
timeout = 30
keepalive = 2

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Process naming
proc_name = "api-centrum"
