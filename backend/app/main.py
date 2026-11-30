import shutil, tempfile, uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .ingest import ingest_pdf
from .quiz import generate_question, grade

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])
SESSIONS: dict[str, dict] = {}
POINTS = {"richtig": 1, "teilweise": 0.5, "falsch": 0}

class StartReq(BaseModel):
    document_id: str
    total: int = 5

class AnswerReq(BaseModel):
    answer: str

@app.post("/documents")
def upload(file: UploadFile):
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
    return {"document_id": ingest_pdf(Path(tmp.name), file.filename)}

def _next(s):
    q, chunk = generate_question(s["doc_id"], [h["question"] for h in s["history"]])
    s["current"] = (q, chunk)
    return {"question": q.question, "nr": len(s["history"]) + 1, "total": s["total"]}

@app.post("/quiz")
def start(req: StartReq):
    sid = uuid.uuid4().hex
    SESSIONS[sid] = {"doc_id": req.document_id, "total": req.total, "history": []}
    return {"session_id": sid, **_next(SESSIONS[sid])}

@app.post("/quiz/{sid}/answer")
def answer(sid: str, req: AnswerReq):
    s = SESSIONS.get(sid)
    if not s:
        raise HTTPException(404, "Session nicht gefunden")
    q, chunk = s["current"]
    g, sources = grade(s["doc_id"], q, chunk, req.answer)
    s["history"].append({"question": q.question, "answer": req.answer, "verdict": g.verdict})
    resp = {"grading": g.model_dump(), "sources": [{"file": f, "page": p} for f, p in sources]}
    if len(s["history"]) >= s["total"]:
        resp["summary"] = {"score": sum(POINTS[h["verdict"]] for h in s["history"]),
                           "total": s["total"]}
    else:
        resp["next"] = _next(s)
    return resp