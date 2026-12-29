# BuildMind AI

[Open BuildMind AI](https://buildmind-ai-saiteja.onrender.com/) · [Model lab](https://buildmind-ai-saiteja.onrender.com/lab/) · [API metrics](https://buildmind-ai-saiteja.onrender.com/api/metrics)

A standalone construction portfolio project by Saiteja. Explore a planning estimate, classify a document excerpt, flag linear surface marks, and review hardhat detections. The Flask app serves a mobile interface and JSON API. The Streamlit model lab runs under /lab/. No Gemini or paid API key is needed.

## Try it

1. Keep the example rates and use 1,200 sq ft across two floors. The model estimates about ₹22.07 lakh. Double the total area to see the estimate double, then download the CSV.
2. Open Documents, select Use sample, and classify the tax invoice. Paste an English quotation or purchase order to compare. Low model scores return Needs review.
3. Under Site photos, upload a JPG, PNG or WebP below 5 MiB and 16 megapixels. Use a clear wall close-up for surface marks. For hardhats use an authorized photo without identifying information.
4. In Model lab, adjust steel and cement rates and compare error across floor counts.

## Run

Build and run from the repository root with Docker. The build downloads packages and a checksum-verified 104 MB ONNX model.

```sh
docker build -t buildmind .
docker run --rm -p 127.0.0.1:8080:8080 buildmind
```

Open http://localhost:8080 and http://localhost:8080/lab/. On Render select Docker, repository root, Free instance and /health. The proxy listens on PORT. No external database, credentials or volumes are required. A sleeping free instance may take time to resume.

For development with Python 3.12, run these commands in a clean virtual environment.

```sh
pip install -r requirements.txt -r training.txt pytest
python train.py
python fetch_model.py
python -m pytest -q
flask --app app run
```

For standalone dashboard development use `streamlit run dashboard.py`. To inspect MLflow experiment history, point an MLflow server at the mlruns folder or set MLFLOW_TRACKING_URI before training. The deployed image contains summary metrics, not the experiment store. GitHub Actions builds the container and exercises all panels in mobile Chrome under a 512 MiB container limit.

## API

| Method and path | Input | Result |
| --- | --- | --- |
| GET /health | None | Model run and weight availability |
| POST /api/estimate | JSON as below | INR total, unit cost and illustrative shares |
| POST /api/classify | JSON with a text field | Suggested class, score, matched words |
| POST /api/vision/cracks | Multipart image field | Annotated JPEG data URL and mark regions |
| POST /api/vision/helmets | Multipart image field | Annotated JPEG, boxes and detection scores |
| GET /api/metrics | None | Model run, test results and group errors |

```json
{"area":1200,"floors":2,"cement":400,"steel":65,"labor":400,"finish":500}
```

## Model scope

- XGBoost estimates a unit rate with monotone constraints. Its 5,000 training rows and 1,000 test rows come from the same synthetic scenario generator. The approximate 2.97% mean absolute percentage error describes these fixtures only. Costs exclude land, finance, tax and permits. The cost shares normalize the generator assumptions and are not model explanations. Use local quotations for decisions.
- Fairlearn MetricFrame compares error by floor count. A small gap does not establish demographic fairness or external validity.
- Multinomial Naive Bayes uses binary word indicators. The eight short evaluation phrases overlap in vocabulary with synthetic training data. Scores are uncalibrated. Inference drops generic material names. No OCR or legal review is provided.
- OpenCV black-hat filtering and contour rules highlight narrow dark features. Lines can be joints, shadows or surface marks. This method cannot assess structural condition.
- Hardhat review uses [Hexmon's Vyra YOLOv8m PPE model](https://huggingface.co/Hexmon/vyra-yolo-ppe-detection) under the model card's [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. The ONNX weights remain unchanged. Only hardhat and no-hardhat classes are displayed. Scores are model confidence values. This deployment does not establish real-site accuracy.
- Review every image with a qualified person. An empty result does not establish safety. Never rely on the app for engineering certification or enforcement.

No database is used for submissions. Requests are processed by the server, and uploaded content is not intentionally retained by the app. Avoid private data. Hosting infrastructure may keep request metadata. Use access controls and rate limiting before any production use.
