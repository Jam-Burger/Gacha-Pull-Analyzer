import json
import pandas as pd
import streamlit as st

from src.charts import build_cdf_chart, build_pdf_chart
from src.engine import compute_distribution, run_monte_carlo
from src.models import load_all_configs, load_configs_from_dict


st.set_page_config(page_title="Gacha Pull Analyzer", page_icon="🎲", layout="wide")
st.title("🎲 Gacha Pull Analyzer")

# Sidebar: Config selection & custom JSON upload
st.sidebar.header("Configuration")
uploaded = st.sidebar.file_uploader("Upload Custom JSON Config", type=["json"])

if uploaded is not None:
    configs = load_configs_from_dict(json.load(uploaded))
    st.sidebar.success(f"Loaded custom file: {uploaded.name}")
else:
    configs = load_all_configs("configs")

# 1. Game dropdown (unique games preserving order)
games = list(dict.fromkeys(c.game for c in configs))
selected_game = st.sidebar.selectbox("Select Game", games)

# 2. Banner dropdown (filtered by selected game)
game_banners = [c for c in configs if c.game == selected_game]
banner_names = [c.banner for c in game_banners]
selected_banner = st.sidebar.selectbox("Select Banner", banner_names)

active_config = game_banners[banner_names.index(selected_banner)]

st.sidebar.divider()
st.sidebar.header("Pull Parameters")
target_copies = st.sidebar.slider("Target Copies", 1, active_config.max_copies, 1)
starting_pity = st.sidebar.slider("Current Pity", 0, active_config.hard_pity - 1, 0)
available_pulls = st.sidebar.number_input("Your Saved Pulls (optional)", min_value=0, value=80, step=10)

is_guaranteed = (
    st.sidebar.checkbox("Guaranteed Next 5-Star?", value=False)
    if (active_config.has_5050 and active_config.has_guarantee)
    else (not active_config.has_5050)
)

# Run exact DP engine
result = compute_distribution(
    config=active_config,
    target_copies=target_copies,
    starting_pity=starting_pity,
    is_guaranteed=is_guaranteed,
)

# Top Metrics Row (Math Analysis)
st.subheader("Math Analysis (Exact)")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Average Amount of Pulls", f"{result.mean_pulls:.1f} pulls")
c2.metric("Safe (90%)", f"{result.p90_pulls} pulls")
c3.metric("Very Safe (99%)", f"{result.p99_pulls} pulls")
if active_config.spark_pity:
    worst_label = f"{active_config.spark_pity * target_copies} pulls"
elif active_config.has_5050 and not active_config.has_guarantee:
    worst_label = "∞ (No Guarantee)"
else:
    worst_label = f"{result.worst_case_pulls} pulls"
c4.metric("Theoretical Worst Case", worst_label)



# Saved pulls check
if available_pulls < len(result.cdf):
    chance_now = result.cdf[available_pulls] * 100
else:
    chance_now = 100.0
st.info(
    f"With **{available_pulls} pulls** ({available_pulls * active_config.cost_per_pull:,} "
    f"{active_config.currency_name}), you have a **{chance_now:.2f}%** chance to get "
    f"**{target_copies} copy/copies**."
)

# Charts Row
col_left, col_right = st.columns(2)
with col_left:
    st.plotly_chart(build_pdf_chart(result, "Exact Pull Probability (PDF)"), width="stretch")
with col_right:
    st.plotly_chart(build_cdf_chart(result, "Cumulative Success Chance (CDF)"), width="stretch")

# Breakdown Table
with st.expander("View Percentile Breakdown & JSON Config", expanded=True):
    percentiles = [10, 25, 50, 75, 80, 90, 95, 99]
    rows = []
    for p in percentiles:
        pulls_needed = int(pd.Series(result.cdf).searchsorted(p / 100))
        rows.append(
            {
                "Success Chance": f"{p}%",
                "Pulls Needed": pulls_needed,
                active_config.currency_name: f"{pulls_needed * active_config.cost_per_pull:,}",
            }
        )
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

st.divider()
st.subheader("Monte Carlo Simulation")

mc_col1, mc_col2 = st.columns([3, 1])
with mc_col1:
    trials = st.slider(
        "Number of Simulated Runs",
        min_value=1_000,
        max_value=100_000,
        value=10_000,
        step=1_000,
    )
with mc_col2:
    st.write("")  # vertical alignment spacer
    run_mc = st.button("Run Simulation", type="primary", width="stretch")

if run_mc:
    with st.spinner(f"Simulating {trials:,} runs..."):
        mc = run_monte_carlo(
            config=active_config,
            target_copies=target_copies,
            trials=trials,
            starting_pity=starting_pity,
            is_guaranteed=is_guaranteed,
        )

    pct_hard = (mc.hard_pity_hits / mc.total_rarity_hits * 100) if mc.total_rarity_hits else 0.0

    if mc.has_soft_pity:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Average Amount of Pulls", f"{mc.average_pulls:.1f} pulls")
        m2.metric("Best Case (Simulated)", f"{mc.best_case} pulls")
        m3.metric("Worst Case (Simulated)", f"{mc.worst_case} pulls")
        pct_soft = (mc.soft_pity_hits / mc.total_rarity_hits * 100) if mc.total_rarity_hits else 0.0
        m4.metric(
            "Hit Soft Pity",
            f"{mc.soft_pity_hits:,} / {mc.total_rarity_hits:,}",
            f"{pct_soft:.1f}% of all drops",
        )
        m5.metric(
            "Hit Hard Pity",
            f"{mc.hard_pity_hits:,} / {mc.total_rarity_hits:,}",
            f"{pct_hard:.2f}% of all drops",
        )
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Average Amount of Pulls", f"{mc.average_pulls:.1f} pulls")
        m2.metric("Best Case (Simulated)", f"{mc.best_case} pulls")
        m3.metric("Worst Case (Simulated)", f"{mc.worst_case} pulls")
        m4.metric(
            "Hit Hard Pity",
            f"{mc.hard_pity_hits:,} / {mc.total_rarity_hits:,}",
            f"{pct_hard:.2f}% of all drops",
        )

    st.caption(
        f"Exact math average: **{result.mean_pulls:.1f} pulls** | "
        f"Difference: **{mc.average_pulls - result.mean_pulls:+.2f} pulls**."
    )
