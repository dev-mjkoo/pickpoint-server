.PHONY: dev install freeze env

env:
	cp -n .env.example .env || true

install:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

freeze:
	. .venv/bin/activate && pip freeze > requirements.txt

dev:
	. .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
