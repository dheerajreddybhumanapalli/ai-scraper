PY=python
MANAGE=$(PY) manage.py

install:
	pip install -r requirements/requirements-dev.txt

migrate:
	$(MANAGE) migrate

run:
	$(MANAGE) runserver 0.0.0.0:8000

worker:
	celery -A config worker -l info

beat:
	celery -A config beat -l info

test:
	pytest -q

lint:
	ruff check .
	black --check .

fmt:
	black .
	ruff check --fix .

seed:
	$(MANAGE) seed_demo

demo:
	$(MANAGE) migrate --settings=config.settings.demo --noinput
	$(MANAGE) seed_demo --settings=config.settings.demo
	@echo "Demo ready. Create an admin user with:"
	@echo "  python manage.py createsuperuser --settings=config.settings.demo"
	@echo "Then run: make demo-run"

demo-run:
	$(MANAGE) runserver 0.0.0.0:8000 --settings=config.settings.demo

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f web worker

.PHONY: install migrate run worker beat test lint fmt seed demo demo-run up down logs
