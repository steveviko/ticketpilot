from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session, sessionmaker


def get_session_factory(request: Request) -> sessionmaker[Session]:
    return request.app.state.session_factory


def get_db(
    session_factory: Annotated[
        sessionmaker[Session],
        Depends(get_session_factory),
    ],
) -> Generator[Session, None, None]:
    db = session_factory()

    try:
        yield db
    finally:
        db.close()


def get_current_agent() -> None:
    raise HTTPException(
        status_code=401,
        detail="Agent authentication required",
    )