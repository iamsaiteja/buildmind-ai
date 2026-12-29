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

Open http://localhost:8080 and http://localhost:8080/lab/. On Render select Docker, repository root, Free instance and /health. The proxy listens on PORT. Public tools work without credentials. Team requires PostgreSQL. A sleeping free instance may take time to resume.

For development with Python 3.12, install Tesseract with English and poppler-utils, then run these commands in a clean virtual environment.

```sh
pip install -r requirements.txt -r training.txt pytest
python train.py
python concrete.py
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

## Field tools

- **Cost estimate** generates an area-based draft BOQ. The four extensions add to a partial subtotal. The regression includes other work and is separate. TreeSHAP contributions explain the unit rate, including its baseline. Roundoff can affect the last decimal.
- **Concrete** trains XGBoost on [I-Cheng Yeh, Concrete Compressive Strength, UCI, 1998](https://doi.org/10.24432/C5PK67), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We transform the original XLS and group by the seven mix quantities before splitting, keeping different ages of each formulation together. 835 train, 195 held out. MAE 3.936 MPa against a median baseline of 12.888 MPa. This experiment does not validate Hyderabad costs, mix designs or structural capacity.
- **Documents** runs Tesseract English OCR on an image or the first PDF page rendered by Poppler. Check the extracted text before classifying. Uploads are processed on the server and the app does not save them. Use non-sensitive test material.
- **Site photos** offers a 128×128 dilated CNN mask. Orange pixels indicate candidates. Training used 960 sampled training images, threshold selection used 200 validation images, and pooled Dice was 0.685 on the 112 test images. [Ultralytics crack-seg](https://docs.ultralytics.com/datasets/segment/crack-seg/) provides polygon labels. To reproduce, install CPU PyTorch and onnx in a training environment with the app requirements. Run `python fit_mask.py /path/to/crack.zip` on [this archive](https://github.com/ultralytics/assets/releases/download/v0.0.0/crack-seg.zip). The script checks SHA-256. The ONNX bundle contains trained weights. Coverage is a pixel fraction, never a physical width.
- **Camera** requires permission, consent and HTTPS. The browser sends sampled JPEG frames to the public service, waits five seconds between completed reviews and stops on tab change. The screen warning is advisory and can be delayed or missed. For local CCTV use an authorized capture device or set BUILDMIND_CAMERA privately to a video stream on a trusted machine. After fetching helmet.onnx, run `python cctv.py`. This separate foreground process keeps frames local and emits terminal alerts with a ten-second cooldown. It exits on disconnect. Do not use for enforcement.
- **PPE experiment** uses [Ultralytics Construction-PPE](https://docs.ultralytics.com/datasets/detect/construction-ppe/) and YOLOv8n. See the [training run](https://github.com/iamsaiteja/buildmind-ai/actions/runs/52474588281). Four epochs, 400 training images and 200 validation images. Across classes mAP50 was 0.347. Missing-helmet recall was 0.223, so the candidate remains separate from the original live detector. Run the PPE workflow manually to reproduce. Check upstream Ultralytics and dataset terms before redistribution.

## Operations

Public endpoints include POST /api/strength, POST /api/ocr (multipart file), POST /api/vision/segment and GET /api/drift. The latter reports smoothed five-bin population stability index per cost feature over the last 250 estimates in one process. A 0.25 flag after 50 requests prompts review. Sample defaults, repeated requests and restarts bias this signal. It measures input drift only. Prediction quality needs fresh labels.

Set DATABASE_URL privately to a dedicated PostgreSQL connection to enable Team over HTTPS. Without it all public tools still work. Members save totals explicitly. The app stores handles, password hashes, expiring session digests and totals with review status. Reviewers see all totals and may mark someone else's total reviewed. A trusted database operator grants reviewer access to a verified existing handle via a parameterized UPDATE on members.role. Never put passwords or database URLs in this repo. Use disposable data on free hosting. Before public production use, add persistent abuse protection, backups, organization boundaries and retention controls.

The checks workflow runs against PostgreSQL 16, tests mobile Chrome using simulated media, loads the Docker image into a disposable kind cluster and verifies the Service. For a persistent cluster replace buildmind:ci in k8s.yaml with a registry image pinned by digest, provide the optional buildmind-db Secret with DATABASE_URL and expose the service through TLS. No external cluster is assumed.

The monthly workflow rebuilds the same versioned datasets, checks MAE and MAPE limits and saves candidates for 14 days. It does not learn from uploads or automatically promote artifacts. Docker also rebuilds on source changes. For Azure ML, configure the Azure ML CLI v2, workspace and cpu-cluster and submit `az ml job create -f azure.yml -g GROUP -w WORKSPACE` only after reviewing compute costs. This job trains the concrete model and outputs metrics and weights.

## Continuous learning (real data research candidate)

Open [Real data learning](https://buildmind-ai-saiteja.onrender.com/static/training.html). The initial experimental model is separate from the live eight-input UCI predictor. It uses 188 laboratory records from Biswal, Pasla and Mishra (IIT Bhubaneswar, [Mendeley Data v2](https://doi.org/10.17632/5wkxzmzwnz.2), CC BY 4.0). The source workbook is fetched from the companion research repository at a pinned commit and verified against its SHA-256 in the training manifest; the original publisher download was not accessible from the development environment. Both the dataset source and mirror provenance are recorded in the report. Three exact duplicate records were removed. The candidate uses 13 non-redundant inputs, keeps each mixture recipe in one evaluation partition, and reports mean absolute error on held-out laboratory mixtures. This does not establish real-site accuracy and it is not a structural engineering tool.

The real-training script writes experimental weights and a report to the candidate directory. The [daily workflow](https://github.com/iamsaiteja/buildmind-ai/actions/workflows/real-data.yml) checks approved dataset bytes, retrains if the reviewed manifest or training code changes, and records results in its run summary. The cache may expire, in which case it rebuilds. No new data are invented when the source is static. The website's initial report is versioned with the code; latest runs are shown in GitHub Actions. No automatic deployment of weights. A new source schema, reuse license, and independent validation must be reviewed before approving a new dataset and releasing a candidate. Cost estimates still use synthetic training; [Telangana SSR](https://pred.telangana.gov.in/ssr.php) is only a rate reference. No customer uploads are used for training.

## Hyderabad market intelligence

Open [Market intelligence](https://buildmind-ai-saiteja.onrender.com/static/market.html). Clyft's public price feed is quoted with attribution to [Clyft Hyderabad Construction Material Price Index](https://clyfthome.com/prices/hyderabad-construction-material-price-index) and [catalogue](https://clyfthome.com/prices). The initial verified December 29, 2026 CSV feed lists 530 variants across six categories. December 28 index comparisons cover 127 exact matching core variants, all unchanged; the other 403 have no comparison. Price basis is city-wide catalogue, unit-specific, before GST, with supplier quote required to confirm. No dealer/locality coordinates or price-cause evidence are supplied. The map marks Hyderabad only and reasons are explicitly unknown when not published. Sand, labour, RMC, and individual neighbourhood quotes remain unavailable from this feed.

The direct source request from GitHub Actions returned HTTP 403. The source offers a public browser CSV download and permits attributed quotation. A separate daily data collection task downloads that public CSV when available, validates the dated observations with market_update.py, and publishes only validated data (not code) to the market-data branch; if access is denied or data are stale, it retains the last verified snapshot. GitHub Actions verifies the published report and freshness daily. The pipeline rejects incompatible, incomplete, duplicate, stale or future source data and retains up to 90 observed dates. The UI reads that branch and falls back to the verified bundled snapshot, visibly marked stale if the source date is not today. The customer basket calculates quantity times exact listed unit price without sending PII. Research forecasts require 30 consecutive daily observations for the same variant and must beat a last-price baseline on walk-forward validation. No forecast is represented as the current market rate. No customer uploads or private data are used, no model auto-promotion, and no paid service is provisioned.

### Client BOQ Price Comparison
Open `/static/boq.html` from the workspace or market dashboard. Download the CSV template (Excel-compatible), enter values and save as CSV or a standard XLSX workbook. The browser reads literal cells in the first worksheet; no customer spreadsheet is sent to the server, stored or trained on. Use exact product, variant and unit, quantity and quoted_rate columns. The app compares against the dated Hyderabad catalogue only with exact specification matches. Unpriced rows are excluded, and quote differences appear only after confirming common tax/delivery/unit basis. This is procurement comparison, not engineering quantity takeoff, a guaranteed saving or a final supplier quotation.

### House concept studio
Open `/static/house.html` to enter rectangular plot dimensions, planning clearances, bedrooms and floors. A rule-based geometry model produces a rotatable exterior, open-roof room visualization, measured gross grid floor plan and transparent planning quantities. Edit living/service depths, finish and assumptions. Text helper recognizes dimensions, floors and BHK; reference images remain local and require known dimensions; no automatic image measurement. Material estimates are gross area or face-area allowances, not structural quantities, and only selected dated exact catalogue variants are priced. AAC face size must be confirmed. Overall rate is a separate user-entered scenario. Export CSV contains the assumptions and results. Obtain professional drawings for any construction, approvals or procurement. No paid model/API required.

### Live style editing
The house studio's local text-command parser applies supported color, gable/flat roof, tall/wide/square window and visual opening-count, entrance door and room palette changes after typing. Tap a rendered part or choose a named component, try suggestions and set your own supplier quote per unit. A geometry/visual-count allowance produces separate part costs, not a final bill or additional construction-cost total. Print/Save PDF uses the browser's print dialog. This is rule-based interaction, not a general-purpose trained text-to-architecture AI. No private image or text is sent to an external model.
