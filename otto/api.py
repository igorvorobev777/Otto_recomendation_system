from contextlib import asynccontextmanager

import mlflow
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app):
    version = mlflow.MlflowClient().get_model_version_by_alias("otto", "champion")
    app.state.version = int(version.version)
    app.state.model = mlflow.pyfunc.load_model(f"models:/otto/{version.version}")
    yield


app = FastAPI(lifespan=lifespan)


class Request(BaseModel):
    session: int = Field(ge=0)


@app.post("/process")
async def process(body: Request):
    items = app.state.model.predict(pd.DataFrame({"session": [body.session]}))
    return {"version": app.state.version, "items": items[0]}
