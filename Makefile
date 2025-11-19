.PHONY: help build up down logs clean install

help:
	@echo "BizGenie AI Chatbot - Available Commands"
	@echo "========================================"
	@echo "make build    - Build Docker containers"
	@echo "make up       - Start the application"
	@echo "make down     - Stop the application"
	@echo "make logs     - View application logs"
	@echo "make clean    - Clean up containers and volumes"
	@echo "make install  - Setup .env file from example"

install:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env file. Please edit it and add your ANTHROPIC_API_KEY"; \
	else \
		echo ".env file already exists"; \
	fi

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Application started!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

down:
	docker-compose down

logs:
	docker-compose logs -f

clean:
	docker-compose down -v
	rm -rf backend/logs/* backend/uploads/* backend/chroma_db/*
	@echo "Cleaned up containers, volumes, and data"

restart:
	make down
	make up
