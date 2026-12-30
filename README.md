<h1 align="center">🛡️ Neural Gate v4</h1>
<h3 align="center">Crowd Motion Intelligence • YOLO Tracking • Transparent Instability Analytics</h3>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/YOLOv8-Person%20Tracking-00F0FF?style=for-the-badge" alt="YOLOv8"/>
  <img src="https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV"/>
  <img src="https://img.shields.io/badge/Flask--SocketIO-Live%20Dashboard-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask-SocketIO"/>
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Tests-14%20passing-2EA44F?style=flat-square" alt="Tests"/>
  <img src="https://img.shields.io/badge/Health-%2Fhealth-2EA44F?style=flat-square" alt="Health endpoint"/>
  <img src="https://img.shields.io/badge/Project%20Code-MIT-FFD700?style=flat-square" alt="MIT project code"/>
</p>

---

## 🧠 Executive Overview

**Neural Gate v4** turns a webcam or demo video into a live crowd-motion
instrument. YOLOv8 detects and tracks people; the analytics layer converts
their trajectories into velocity, acceleration, directional coherence,
density concentration, and one transparent **instability score**. When the
score reaches HIGH, the system automatically records the annotated stream.

Detection answers *where people are*. Neural Gate also asks *how the crowd is
moving together*.

| Capability | Implementation |
|---|---|
| Person detection + tracking | YOLOv8 nano, persistent track IDs |
| Motion | Frame-rate-aware velocity in px/s, acceleration in px/s² |
| Collective direction | Flow coherence and directional disorder |
| Concentration | Peak grid-cell density share |
| Decision | One threshold table: STABLE / ELEVATED / HIGH / CRITICAL |
| Response | Automatic incident recording at HIGH and CRITICAL |
| Delivery | One shared stream for all dashboard clients, `/health` endpoint |

---

## 📐 The Instability Score

Every component is normalized to $0$–$1$ and shown in the dashboard payload,
so the score can always be explained:

$$
I = 100\left(0.34\,S + 0.24\,A + 0.24\,D + 0.18\,\rho\right)
$$

- $S$ — speed component, mean tracked velocity capped at 260 px/s
- $A$ — acceleration component, capped at 520 px/s²
- $D$ — directional disorder, $1 - \text{coherence}$
- $\rho$ — density concentration, largest share of people in one grid cell

The score is temporally smoothed so one noisy frame cannot flip the state.
It is an interpretable engineering heuristic for crowd-motion monitoring,
presented with its components rather than as a black box.

| State | Score | System action |
|---|---:|---|
| 🟢 STABLE | $< 30$ | Monitor |
| 🟠 ELEVATED | $30\text{--}54.9$ | Watch closely |
| 🔴 HIGH | $55\text{--}74.9$ | Record incident |
| 🚨 CRITICAL | $\geq 75$ | Record incident |

---

## 🏗 Architecture

```mermaid
flowchart LR
    V["Webcam or demo video"] --> Y["YOLOv8 tracking"]
    Y --> T["Trajectories and heatmap"]
    T --> M["Velocity, acceleration, coherence, density"]
    M --> I["Instability score"]
    I --> S{"State"}
    S -->|"STABLE or ELEVATED"| D["Live dashboard"]
    S -->|"HIGH or CRITICAL"| R["Incident recording"]
    R --> D
    D --> H["Health endpoint"]
```

One background stream feeds every connected browser. Ten viewers cost the
same inference as one viewer.

---

## 📊 Synthetic Benchmark

`experiments/benchmark.py` runs 300 deterministic frames per scenario through
the exact production metric functions (`results/benchmark.csv`):

| Scenario | People | Mean instability | p95 | Mean state |
|---|---:|---:|---:|---|
| Calm aligned | 14 | 10.31 | 12.44 | STABLE |
| Busy aligned | 22 | 25.14 | 29.54 | STABLE |
| Disordered | 22 | 41.89 | 49.05 | ELEVATED |
| Dense surge | 30 | 55.64 | 64.76 | HIGH |

Fast but aligned movement stays calm; disorder and density are what push the
score upward. That separation is the behaviour the metric was designed for.

---

## 🚀 Run It

### Docker (demo video, zero setup)

```bash
docker build -t neural-gate:4 .
docker run --rm -p 5000:5000 neural-gate:4
```

Open <http://localhost:5000>. The image caches the YOLOv8 nano weights at
build time, runs as a non-root user, and exposes a Docker healthcheck against
`/health`.

### Local (webcam)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Configuration

| Variable | Default | Meaning |
|---|---|---|
| `VIDEO_SOURCE` | webcam / demo in Docker | Camera index, file path, or stream URL |
| `MODEL_PATH` | `yolov8n.pt` | YOLO weights; nano model auto-downloads on first run |
| `PORT` | `5000` | Dashboard port |
| `TARGET_FPS` | `15` | Analytics frame rate |
| `CONFIDENCE` | `0.45` | Person detection confidence |
| `CORS_ORIGINS` | `*` | SocketIO origins; restrict in production |
| `RECORDINGS_DIR` | `recordings` | Incident clips destination |

---

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
pytest -q
python experiments/benchmark.py
```

14 tests cover flow coherence, density clustering, bounded score components,
speed monotonicity, empty-scene behaviour, and every threshold boundary.

---

## 📁 Project Structure

```text
Neural-Gate-v4/
├── app.py                  # Flask-SocketIO server, shared stream, /health
├── config.py               # Environment config + single threshold table
├── core/
│   ├── engine.py           # YOLO tracking, trajectories, heatmap
│   └── metrics.py          # Coherence, density, instability score
├── templates/index.html    # Live command dashboard
├── static/demo_video.mp4   # Docker demo stream
├── experiments/benchmark.py
├── results/benchmark.csv
├── tests/test_metrics.py
├── Dockerfile
└── requirements.txt        # Pinned, CPU-friendly PyTorch
```

---

## 🎯 Scope

Neural Gate is a focused real-time crowd-motion analytics system: person
tracking, collective-motion metrics, a transparent instability score, live
visualization, and automatic incident capture, deployable locally or in
Docker with no paid services.

---

## ⚖️ Licensing

Ahmed Zarai's project code in this repository is released under the **MIT
License** (`LICENSE.txt`).

The YOLOv8 model and Ultralytics library are separate works by Ultralytics,
offered under **AGPL-3.0** or a commercial **Enterprise License**. In plain
terms: using Neural Gate as an open-source portfolio/demo project fits the
AGPL route with its obligations; selling a closed-source commercial product
built on Ultralytics YOLO requires an Ultralytics Enterprise License or full
AGPL compliance. Check Ultralytics' current terms before commercial use.

---

### 👤 Author

**Ahmed Zarai** — AI Systems & Computer Vision Engineer

*From detection to collective motion: the crowd, read as one moving system.*
