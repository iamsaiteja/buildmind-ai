from app import app
import io, pytest
from PIL import Image, ImageDraw
from engine import assets

c = app.test_client()
params = dict(area=1200, floors=2, cement=400, steel=65, labor=400, finish=500)


def test_budget():
    a = c.post("/api/estimate", json=params).get_json()
    assert 1000000 < a["total"] < 5000000
    b = c.post("/api/estimate", json=dict(params, area=2400)).get_json()
    assert abs(a["total"] * 2 - b["total"]) <= 1
    assert (
        c.post("/api/estimate", json=dict(params, steel=85)).get_json()["total"]
        >= a["total"]
    )
    for v in (0, -5, False, None, "test", 99999999):
        assert c.post("/api/estimate", json=dict(params, area=v)).status_code == 400


@pytest.mark.parametrize(
    "doc,category",
    [
        ("tax invoice gstin", "Invoice"),
        ("quotation price offer", "Quotation"),
        ("delivery purchase order", "Purchase order"),
        ("agreement between parties", "Agreement"),
        ("unknown text", "Needs review"),
    ],
)
def test_text(doc, category):
    assert c.post("/api/classify", json={"text": doc}).get_json()["label"] == category


def test_crack():
    im = Image.new("RGB", (400, 400), "lightgray")
    draw = ImageDraw.Draw(im)
    draw.line([(180, 70), (150, 105), (183, 154), (140, 207)], fill="black", width=3)
    out = io.BytesIO()
    im.save(out, "PNG")
    out.seek(0)
    result = c.post("/api/vision/cracks", data={"image": (out, "fixture.png")})
    assert result.get_json()["hits"]
    assert (
        c.post(
            "/api/vision/cracks", data={"image": (io.BytesIO(b"bad"), "bad.png")}
        ).status_code
        == 400
    )
    assert c.post("/api/vision/helmets").status_code == 400


def test_model():
    assert assets()["metrics"]["cost_mape_pct"] < 6
    assert c.get("/").status_code == 200
    assert c.get("/api/metrics").status_code == 200
    assert c.get("/health").status_code == 200


def test_insights():
    v = c.post("/api/estimate", json=params).get_json()
    assert v["boq"][0][2] == 504 and v["boq"][1][2] == 5040
    assert (
        abs(v["shap"]["base"] + sum(v["shap"]["effects"].values()) - v["per_sqft"])
        < 0.02
    )
    for _ in range(51):
        c.post("/api/estimate", json=params)
    assert c.get("/api/drift").json["status"] == "Review input shift"
    v = c.post(
        "/api/strength",
        json=dict(
            cement=350,
            slag=0,
            ash=0,
            water=180,
            plasticizer=5,
            coarse=1000,
            fine=770,
            days=28,
        ),
    ).json
    assert 5 < v["prediction"] < 90 and v["metrics"]["mae"] < 8
    assert c.post("/api/strength", json={}).status_code == 400


@pytest.mark.parametrize("ext", ["PNG", "PDF"])
def test_scan(ext):
    import cv2, numpy as np

    im = np.full((350, 920, 3), 255, np.uint8)
    cv2.putText(im, "TAX INVOICE", (50, 180), cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 0, 0), 6)
    b = io.BytesIO()
    Image.fromarray(im).save(b, ext)
    r = c.post("/api/ocr", data={"file": (io.BytesIO(b.getvalue()), "scan." + ext)})
    assert "INVOICE" in r.json["text"]
    if ext == "PNG":
        result = c.post(
            "/api/vision/segment",
            data={"image": (io.BytesIO(b.getvalue()), "wall.png")},
        )
        assert result.json["hits"][0]["test_dice"] > 0.6


def test_roles():
    import os, secrets, psycopg

    if not os.getenv("TEST_DB"):
        pytest.skip("requires isolated test database")
    a, b = app.test_client(), app.test_client()

    def post(client, action, data={}):
        return client.post(
            "/api/team/" + action, json=data, base_url="https://localhost"
        )

    u = dict(
        handle=secrets.token_hex(6), password=secrets.token_hex(14), role="reviewer"
    )
    assert post(a, "list").status_code == 401
    assert post(a, "join", u).status_code == 200
    row = post(a, "save", params).json["rows"][0]
    assert post(a, "review", dict(id=row[0])).status_code == 403
    post(a, "logout")
    assert post(a, "list").status_code == 401
    assert post(a, "login", u).status_code == 200
    v = dict(u, handle=secrets.token_hex(6))
    post(b, "join", v)
    assert post(b, "list").json["rows"] == []
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("UPDATE members SET role='reviewer' WHERE handle=%s", (v["handle"],))
    assert post(b, "list", dict(tenant="ignored")).json["rows"] == []
    assert post(b, "review", dict(id=row[0])).status_code == 404
    assert not post(a, "list").json["rows"][0][2]
    assert post(b, "export").json["rows"] == []
    assert post(a, "export").json["rows"][0] == row[:3]
    assert a.get("/ready").status_code == 200
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute(
            "UPDATE members SET tenant=(SELECT tenant FROM members WHERE handle=%s) WHERE handle=%s",
            (u["handle"], v["handle"]),
        )
    assert post(b, "review", dict(id=row[0])).json["rows"][0][2]
    assert post(a, "list").json["rows"][0][2]


def test_render_database_alias(monkeypatch):
    import psycopg

    calls = []

    def capture(url, **kwargs):
        calls.append(url)
        raise psycopg.OperationalError()

    monkeypatch.setattr(psycopg, "connect", capture)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_YRL", "legacy")
    c.post("/api/team/list", json={})
    monkeypatch.setenv("DATABASE_URL", "standard")
    c.post("/api/team/list", json={})
    assert calls == ["legacy", "standard"]


def test_browser_boundaries():
    assert (
        c.post(
            "/api/team/join", json={}, headers={"Sec-Fetch-Site": "cross-site"}
        ).status_code
        == 403
    )
    assert c.post("/api/team/login", data="test").status_code == 403
    assert c.get("/").headers["X-Frame-Options"] == "DENY"
    assert (
        c.post(
            "/api/ocr", data={"file": (io.BytesIO(b"x" * (5 * 1024**2)), "a.png")}
        ).status_code
        == 413
    )
    assert (
        c.post("/api/ocr", data={"file": (io.BytesIO(b"unknown"), "a.jpg")}).status_code
        == 400
    )
