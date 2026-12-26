from typing import Annotated
from unittest.mock import MagicMock

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db, get_session_factory


def test_get_db_yields_session_and_closes_it():
    mock_session = MagicMock()
    mock_session_factory = MagicMock(return_value=mock_session)

    dependency = get_db(mock_session_factory)

    yielded_session = next(dependency)

    assert yielded_session is mock_session

    try:
        next(dependency)
    except StopIteration:
        pass

    mock_session.close.assert_called_once()


def test_get_db_closes_session_when_exception_occurs():
    mock_session = MagicMock()
    mock_session_factory = MagicMock(return_value=mock_session)

    dependency = get_db(mock_session_factory)

    yielded_session = next(dependency)

    assert yielded_session is mock_session

    try:
        dependency.throw(RuntimeError("Database operation failed"))
    except RuntimeError:
        pass

    mock_session.close.assert_called_once()


def test_get_session_factory_returns_factory_from_app_state():
    mock_session_factory = MagicMock()

    mock_request = MagicMock()
    mock_request.app.state.session_factory = mock_session_factory

    result = get_session_factory(mock_request)

    assert result is mock_session_factory

def test_fastapi_injects_and_closes_database_session():
    mock_session = MagicMock(spec=Session)
    mock_session_factory = MagicMock(return_value=mock_session)

    test_app = FastAPI()
    test_app.state.session_factory = mock_session_factory

    @test_app.get("/test-db")
    def test_endpoint(
        db: Annotated[Session, Depends(get_db)],
    ):
        return {"session_created": db is mock_session}

    with TestClient(test_app) as client:
        response = client.get("/test-db")

    assert response.status_code == 200
    assert response.json() == {"session_created": True}
    mock_session_factory.assert_called_once()
    mock_session.close.assert_called_once()