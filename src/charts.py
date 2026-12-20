import plotly.graph_objects as go
from src.engine import SimulationResult


def build_pdf_chart(result: SimulationResult, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.pulls,
            y=result.pdf * 100,
            mode="lines",
            fill="tozeroy",
            name="Probability (%)",
            line=dict(color="#6366F1", width=2),
            hovertemplate="Pull %{x}: %{y:.3f}%<extra></extra>",
        )
    )
    fig.add_vline(
        x=result.mean_pulls,
        line_dash="dash",
        line_color="#F59E0B",
        annotation_text=f"Mean: {result.mean_pulls:.1f}",
    )
    fig.update_layout(
        title=title,
        xaxis_title="Number of Pulls",
        yaxis_title="Exact Probability (%)",
        template="plotly_dark",
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


def build_cdf_chart(result: SimulationResult, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.pulls,
            y=result.cdf * 100,
            mode="lines",
            name="Cumulative (%)",
            line=dict(color="#10B981", width=2.5),
            hovertemplate="By Pull %{x}: %{y:.2f}% chance<extra></extra>",
        )
    )
    for label, x_val, color in [
        ("50%", result.median_pulls, "#60A5FA"),
        ("90%", result.p90_pulls, "#F59E0B"),
        ("99%", result.p99_pulls, "#EF4444"),
    ]:
        fig.add_vline(x=x_val, line_dash="dot", line_color=color, annotation_text=f"{label}: {x_val}")

    fig.update_layout(
        title=title,
        xaxis_title="Number of Pulls",
        yaxis_title="Cumulative Success (%)",
        yaxis=dict(range=[0, 102]),
        template="plotly_dark",
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig
