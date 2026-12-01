from pathlib import Path
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session


def get_db(request: Request):
    with request.app.state.session_factory() as db:
        yield db


def get_data_dir(request: Request) -> Path:
    return request.app.state.data_dir


Db = Annotated[Session, Depends(get_db)]
DataDir = Annotated[Path, Depends(get_data_dir)]
