# Visualizer Web App

`visualizer/` is a full-stack interactive UI for the ShudLang compiler.

## Features

- Example program selector
- Live code editor
- Compile and inspect all phases
- Dedicated phase controls:
  - Lexical
  - Parse Tree (text + interactive tree)
  - Semantic (symbols + promotion logs)
  - IR (TAC)
  - Optimized IR
  - Final Code + Program Output
- Beautiful responsive UI built with React + Vite

## Stack

- Frontend: React (Vite)
- Backend: FastAPI

## Run Backend

```bash
cd visualizer/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

## Run Frontend

```bash
cd visualizer/frontend
npm install
npm run dev
```

Frontend default API target is `http://127.0.0.1:8000`.
You can override with:

```bash
VITE_API_BASE=http://127.0.0.1:8000 npm run dev
```
