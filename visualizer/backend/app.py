from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from compiler_service import compile_pipeline

app = FastAPI(title="ShudLang Visualizer API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


EXAMPLES = {
    "promotion-basic": """sthapayati a = 5
sthapayati b = 2.5
sthapayati sum = a + b
prakashaya sum
""",
    "conditional-flow": """sthapayati x = 8
sthapayati y = 3.5
sthapayati z = x * y

yadi (z > 20) {
  prakashaya \"z is large\"
  prakashaya z
} anyatha {
  prakashaya \"z is small\"
}
""",
    "expression-heavy": """sthapayati p = 10
sthapayati q = 4
sthapayati r = (p + q) / 2
sthapayati s = r * 1.25
prakashaya \"Average:\"
prakashaya r
prakashaya \"Scaled:\"
prakashaya s
""",
}


class CompileRequest(BaseModel):
    source: str = Field(min_length=1)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/examples")
def list_examples() -> dict:
    return {"examples": EXAMPLES}


@app.post("/api/compile")
def compile_source(req: CompileRequest) -> dict:
    try:
        return {"ok": True, "pipeline": compile_pipeline(req.source)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
