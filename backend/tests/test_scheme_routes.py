"""Scheme routes must all be reachable, and the detail route must accept every identifier we link with."""
import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.routing import Match

from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from scripts.dump_routes import find_shadowed, list_routes

S = "/api/v1/schemes"


def handler(method, path):
    scope = {"type": "http", "method": method, "path": path, "root_path": "", "headers": []}
    return next((r.name for r in app.routes if r.matches(scope)[0] == Match.FULL), None)


@pytest.mark.parametrize("method,path,name", [
    ("GET", f"{S}/mmlby", "get_scheme"),
    ("GET", f"{S}/mmlby/full", "scheme_full"),
    ("GET", f"{S}/mmlby/apply-kit", "apply_kit"),
    ("POST", f"{S}/mmlby/readiness", "readiness"),
    ("POST", f"{S}/understand", "understand"),
    ("POST", f"{S}/smart-search", "smart_search_schemes"),
    ("POST", f"{S}/refine", "refine_search"),
])
def test_request_reaches_its_own_handler(method, path, name):
    assert handler(method, path) == name


def test_no_route_is_shadowed():
    assert find_shadowed(list_routes(app)) == []


def test_shadow_check_detects_a_hidden_route():
    demo = FastAPI(openapi_url=None)
    demo.get("/schemes/{x}")(lambda x: x)
    demo.get("/schemes/extra")(lambda: 1)
    assert find_shadowed(list_routes(demo)) == [("GET", "/schemes/extra", "/schemes/{x}")]


@pytest.fixture()
def api(db_session):
    """No `with`: skips the startup hook, so the ML models are not loaded for a route test."""
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def scheme(db_session):
    s = Scheme(scheme_code="mmlby", name="Majhi Ladki Bahin", is_published=True,
               translations={"hi": {"name": "माझी लाडकी बहिन"}})
    db_session.add(s)
    db_session.commit()
    return s


@pytest.mark.parametrize("lang,name", [
    ("en", "Majhi Ladki Bahin"), ("hi", "माझी लाडकी बहिन"), ("hi-IN", "माझी लाडकी बहिन"),
    ("hi_IN", "माझी लाडकी बहिन"), ("xx", "Majhi Ladki Bahin"),
])
def test_detail_accepts_language_variants(api, scheme, lang, name):
    r = api.get(f"{S}/mmlby", params={"lang": lang})
    assert r.status_code == 200
    assert r.json()["name"] == name


def test_detail_accepts_code_in_any_case_and_uuid(api, scheme):
    for ident in ("mmlby", "MMLBY", str(scheme.id)):
        r = api.get(f"{S}/{ident}", params={"lang": "hi-IN"})
        assert r.status_code == 200
        assert r.json()["scheme_code"] == "mmlby"


def test_detail_unknown_scheme_is_404(api, scheme):
    assert api.get(f"{S}/nope").status_code == 404
    assert api.get(f"{S}/{uuid.uuid4()}").status_code == 404


def test_detail_hides_unpublished_scheme(api, scheme, db_session):
    scheme.is_published = False
    db_session.commit()
    assert api.get(f"{S}/mmlby").status_code == 404
