from accounts import accounts
from tools_api import api, budget
from flask import Flask, render_template, request, jsonify
from engine import estimate, classify, assets
import vision

app = Flask(__name__)
app.register_blueprint(api)
app.register_blueprint(accounts)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; form-action 'self'"
    )
    response.headers["Permissions-Policy"] = (
        "camera=(self), microphone=(), geolocation=()"
    )
    return response


@app.errorhandler(ValueError)
def invalid(e):
    return jsonify(error=str(e)), 400


@app.errorhandler(413)
def large(e):
    return jsonify(error="Keep the request below 5 MiB."), 413


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return dict(
        release="field3",
        status="ok",
        model_run=assets()["run"],
        helmet_weights=vision.WEIGHTS.exists(),
    )


@app.get("/api/metrics")
def metrics():
    return {key: assets()[key] for key in ("metrics", "groups", "run")}


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Send a JSON object.")
    return data


@app.post("/api/estimate")
def cost():
    return budget(payload())


@app.post("/api/classify")
def document():
    return classify(payload().get("text"))


@app.post("/api/vision/<task>")
def inspect_image(task):
    if task not in ("cracks", "helmets", "segment"):
        return jsonify(error="Unknown image task"), 404
    if "image" not in request.files:
        raise ValueError("Select an image.")
    try:
        return vision.analyze(request.files["image"].read(), task)
    except BlockingIOError:
        return jsonify(error="Photo analysis busy. Try again shortly."), 503
    except ValueError:
        raise
    except Exception:
        app.logger.warning("Image analysis failed for %s", task)
        return jsonify(error="Image model unavailable. Try again later."), 503
