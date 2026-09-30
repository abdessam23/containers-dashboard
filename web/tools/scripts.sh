#!/bin/bash

pip install django 
django-admin startproject dashboard app
ls 
cd app
python3 manage.py startapp monitor
gunicorn myproject.wsgi:application --bind 0.0.0.0:8000
