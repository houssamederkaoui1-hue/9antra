import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from .core import Workbench, synthetic

class Generate(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    count:int=Field(default=250,ge=1,le=10000)
    seed:int=2026

def create_app(data_dir=None):
    app=FastAPI(title="9antra",docs_url=None,redoc_url=None)
    w=Workbench(Path(data_dir or os.environ.get("NINEANTRA_DATA","data")))
    @app.exception_handler(ValueError)
    async def invalid(_,exc):
        return JSONResponse(status_code=400,content={"detail":str(exc)})
    @app.get("/api/status")
    def status(): return w.summary()
    @app.post("/api/generate")
    def generate(params:Generate): return w.load(synthetic(params.count,params.seed))
    @app.post("/api/migrate")
    def migrate(): return w.migrate()
    @app.get("/api/export")
    def export(): return JSONResponse(w.export(),headers={"Content-Disposition":"attachment; filename=legacy.json"})
    @app.post("/api/import")
    def load(body:dict): return w.load(body)
    @app.get("/api/policies")
    def policies(q:str="",limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
        return w.list_policies(q,limit,offset)
    @app.get("/api/policies/{ref}")
    def detail(ref:str,as_of:str|None=None):
        try: return w.detail(ref,as_of)
        except KeyError: raise HTTPException(404,"Policy not found")
    app.mount("/",StaticFiles(directory=Path(__file__).resolve().parent.parent/"web",html=True),name="web")
    return app
