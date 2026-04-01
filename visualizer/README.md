# Visualizer Web App

`visualizer/` is a full-stack interactive UI for the ShudLang compiler with graphical parse tree visualization.

## Features

✨ **Interactive Components**
- Example program selector (with pre-loaded examples)
- Live code editor
- Compile and inspect all phases with one click
- **Parse Tree Graph Visualization** - interactive, zoomable, pannable DAG
- Phase controls for 6 compiler phases

📊 **Persistent Output**
- Program output always visible in right sidebar
- Easy reference while exploring different phases

🎨 **Beautiful UI**
- Responsive design (desktop, tablet, mobile)
- Smooth animations and gradients
- Dark editor, light visualization panels

## Tech Stack

- **Frontend**: React 18 + Vite + React Flow
- **Backend**: FastAPI + Python
- **Graph Viz**: React Flow with interactive pan/zoom

## Run Backend

```bash
cd visualizer/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

Backend will serve on `http://127.0.0.1:8000`

## Run Frontend

```bash
cd visualizer/frontend
npm install
npm run dev
```

Frontend will open on `http://127.0.0.1:5173`

### Custom Backend URL

If your backend is on a different host:

```bash
VITE_API_BASE=http://your-host:8000 npm run dev
```

## Build for Production

```bash
cd visualizer/frontend
npm run build
# dist/ folder contains optimized assets
```

## Usage

1. Select an example program from the dropdown, or write your own code
2. Click **Compile + Visualize**
3. Use phase buttons to inspect different stages:
   - **Lexical**: Token stream with line/column info
   - **Parse Tree**: Interactive graph with node types and inferred types
   - **Semantic**: Symbol table and type promotion logs
   - **IR (TAC)**: Three-address code
   - **Optimized IR**: After constant folding
   - **Codegen + Run**: Pseudo-assembly and program output
4. Watch the **Program Output** panel on the right for runtime results
5. Interact with the parse tree graph:
   - Drag to pan
   - Scroll to zoom
   - Mini-map in corner for navigation

