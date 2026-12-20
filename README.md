# 🎲 Gacha Pull Analyzer

A configurable, interactive dashboard for analyzing gacha pull probabilities and expected pull counts across multiple games (Wuthering Waves, Genshin Impact, Arknights: Endfield, Silver Palace, Neverness to Everness, and any custom banner via JSON).

Built with **Python**, **Streamlit**, **NumPy**, and **Plotly**.

---

## ✨ Features

- **JSON-Driven & Extensible:** Drop a new `.json` file into `configs/` or upload one directly in the sidebar to test custom banner rules.
- **Exact Math Analysis (Dynamic Programming):** Computes the exact probability distribution (PDF & CDF) without Monte Carlo noise—showing:
  - Average amount of pulls
  - Safe (90%) and Very Safe (99%) pull counts
  - Theoretical worst case (including `spark_pity` caps)
- **Interactive Charts (Plotly):** Hoverable PDF (exact probability per pull) and CDF (cumulative success chance) graphs.
- **Monte Carlo Simulation:** Run 1,000–100,000 simulated pull sessions to compare against the exact math and inspect:
  - Simulated average pulls
  - Best case & worst case
  - Soft pity hit count & percentage
  - Hard pity hit count & percentage
- **Supported Mechanics:**
  - Piecewise soft pity rate tables
  - 50/50 and rate-up guarantees (`has_5050`, `has_guarantee`)
  - Spark / hard featured caps (`spark_pity`, e.g., 100 in Silver Palace, 120 in Arknights: Endfield)
  - Starting pity, guarantee status, target copies, and saved-pull success calculator

---

## 📂 Project Structure

```text
gacha-analyzer/
├── configs/                  # Game & banner JSON configs
│   ├── ake.json              # Arknights: Endfield
│   ├── genshin.json          # Genshin Impact
│   ├── nte.json              # Neverness to Everness
│   ├── silver_palace.json    # Silver Palace
│   └── wuwa.json             # Wuthering Waves
├── src/
│   ├── __init__.py
│   ├── models.py             # Dataclasses & JSON config loader
│   ├── engine.py             # Exact DP solver & Monte Carlo simulator
│   └── charts.py             # Plotly PDF/CDF chart builders
├── app.py                    # Streamlit dashboard UI
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/<YOUR_USERNAME>/gacha-analyzer.git
cd gacha-analyzer
```

### 2. Set up a virtual environment & install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```

The dashboard will open at `http://localhost:8501`.

---

## 🧩 Adding a Custom Game / Banner

Create a `.json` file inside `configs/` following this schema:

```json
{
  "game": "My Gacha Game",
  "currency_name": "Gems",
  "cost_per_pull": 160,
  "banners": {
    "featured_character": {
      "label": "Featured Character (5★)",
      "hard_pity": 80,
      "has_5050": true,
      "has_guarantee": false,
      "spark_pity": 120,
      "rate_up_chance": 0.5,
      "max_copies": 6,
      "soft_pity_rules": [
        { "start": 1, "end": 65, "base_rate": 0.008, "increment": 0.0 },
        { "start": 66, "end": 79, "base_rate": 0.058, "increment": 0.05 },
        { "start": 80, "end": 80, "base_rate": 1.0, "increment": 0.0 }
      ]
    }
  }
}
```

| Field | Description |
| --- | --- |
| `hard_pity` | Pull count where a top-rarity drop is guaranteed |
| `has_5050` | Whether the top-rarity drop has a rate-up coin flip |
| `has_guarantee` | Whether losing a 50/50 guarantees the next drop is featured |
| `spark_pity` | *(Optional)* Hard pull cap that guarantees the featured copy |
| `rate_up_chance` | Probability of winning the featured item (e.g., `0.5` or `0.25`) |
| `soft_pity_rules` | Piecewise ranges defining `base_rate` and per-pull `increment` |

---

## ☁️ Deployment

Deployed via **Streamlit Community Cloud**:
1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and connect the repository.
3. Set **Main file path** to `app.py` and click **Deploy**.