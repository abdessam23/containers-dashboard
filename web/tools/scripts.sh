#!/bin/bash

source venv/bin/activate
cd venv
pip install django 
django-admin startproject dashboard app
ls 
cd app
python3 manage.py startapp monitor
python3 manage.py runserver 0.0.0.0:8000
