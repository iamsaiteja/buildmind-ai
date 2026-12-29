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
