# Contractor Search

AI-powered tool for finding and analyzing business contractors.

## Stack
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL/SQLite, LLM (OpenAI/Anthropic)
- **Frontend**: React, Vite, TailwindCSS
- **Search**: Multi-agent orchestration with web scraping

## Getting Started

### Local Development (Backend)
1. cd backend
2. pip install -r requirements.txt
3. uvicorn app.main:app --reload

### Local Development (Frontend)
1. cd frontend
2. npm install
3. npm run dev

### Docker
```bash
docker-compose up --build
```

## Structure
- `/backend`: FastAPI application
- `/frontend`: React application using Vite
