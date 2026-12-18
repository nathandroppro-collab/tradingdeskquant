import json
import sqlite3
from contextlib import closing
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from decimal import Decimal
from pydantic import BaseModel, Field
from replay import replay
from engine import Study, evaluate, session

app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost","127.0.0.1"])
demo = session()


@app.get("/api/session")
def manifest():
    return demo


@app.post("/api/run")
def run(study: Study):
    return evaluate(study)


def database():
    db = sqlite3.connect("studies.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS studies(id TEXT PRIMARY KEY, payload TEXT)")
    return closing(db)


@app.post("/api/studies")
def save(study: Study):
    uid = uuid4().hex[:12]
    data = dict(id=uid, study=study.model_dump(mode="json"), result=run(study), manifest=demo)
    with database() as db:
        db.execute("INSERT INTO studies VALUES (?,?)",(uid,json.dumps(data)))
        db.commit()
    return data


@app.get("/api/studies")
def history():
    with database() as db:
        return [r[0] for r in db.execute("SELECT id FROM studies ORDER BY rowid DESC")]


@app.get("/api/studies/{uid}")
def load(uid: str):
    with database() as db:
        row = db.execute("SELECT payload FROM studies WHERE id=?",(uid,)).fetchone()
    if not row:
        raise HTTPException(404)
    return json.loads(row[0])


class ReplayInput(BaseModel):
    csv: str = Field(max_length=500000)
    fee: Decimal = Field(ge=0, le=10000, decimal_places=2)


@app.post("/api/replay")
def backtest(data: ReplayInput):
    try:
        return replay(data.csv, data.fee)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


app.mount("/", StaticFiles(directory="web",html=True))
