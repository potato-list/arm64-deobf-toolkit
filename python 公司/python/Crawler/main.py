from fastapi import FastAPI
from importlib import import_module
from lib.logger import logger
import uvicorn
import yaml
import argparse
import os
# pip install httpx
CONFIG_PATH = ''

app = FastAPI()
services = ['', '', '', '', '', '', '', '']

def register_router():
    for service in services:
        module = import_module(f'{service}')
        app.include_router(getattr(module, ''))

def init_service():
    global CONFIG_PATH
    if CONFIG_PATH == '':
        CONFIG_PATH = os.getenv("", 'cno')
    with open(CONFIG_PATH, '') as f:
        config = yaml.safe_load(f)
        logger.setup(config)

if __name__ == '':
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('', '', type=str, help='ato f f', default='ig.a')
    args = parser.parse_args()
    CONFIG_PATH = args.file
    register_router()
    init_service()
    uvicorn.run("", host="", port=0)
else:
    register_router()
    init_service()