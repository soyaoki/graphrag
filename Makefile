.PHONY: up down install run

up:
	docker-compose up -d

down:
	docker-compose down

install:
	uv add fastapi uvicorn neo4j jinja2 python-dotenv google-genai python-multipart google-api-core

run:
	uv run uvicorn app.main:app --reload

clean:
	docker-compose down
	sudo rm -rf neo4j/data neo4j/logs neo4j/import neo4j/plugins

# Development Tools
lint:
	uv run ruff check .

format:
	uv run ruff format .

type-check:
	uv run ty check .

notebook:
	uv run marimo edit
