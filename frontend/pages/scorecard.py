"""
Page 4 — Municipality Scorecard
================================
Per-municipality scores for RQ1 (Solar), RQ2 (Wind), RQ3 (Hybrid)
with optional side-by-side comparison and HTML report download.
"""

import os
import math
import datetime
import geopandas as gpd
import pandas as pd
import plotly.graph_objects as go
import dash
from dash import html, dcc, callback, Input, Output, State

dash.register_page(__name__, path="/scorecard", name="📋 Scorecard", order=3)

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
GPKG_PATH = os.getenv("GPKG_PATH", os.path.join(BASE_DIR, "..", "..", "greengrid_full.gpkg"))

gdf = gpd.read_file(GPKG_PATH, layer="municipalities")
df  = pd.DataFrame(gdf.drop(columns="geometry"))

# ── Score computation ─────────────────────────────────────────────────────────
def _minmax(s):
    lo, hi = s.min(), s.max()
    return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.5, index=s.index)

df["_grid_norm"]     = _minmax(df["grid_distance_km"])
df["_land_norm"]     = _minmax(df["available_land_ha"])
df["_conflict_norm"] = _minmax(df["natura2000_overlap_pct"])

# RQ1: solar irradiance 50% · grid proximity 30% · available land 20%
df["rq1_score"] = _minmax(
    df["solar_score"] * 0.50 +
    (1 - df["_grid_norm"]) * 0.30 +
    df["_land_norm"] * 0.20
).round(4)

# RQ2: wind power 60% · Natura 2000 penalty 40%
df["rq2_score"] = _minmax(
    df["wind_score"] * 0.60 +
    (1 - df["_conflict_norm"]) * 0.40
).round(4)

# RQ3: existing hybrid composite score
df["rq3_score"] = _minmax(df["hybrid_score"]).round(4)

MUNICIPALITIES = sorted(df["gemeente_naam"].tolist())

FONT   = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Helvetica Neue', Arial, sans-serif"
BRAND  = "#1a3c2e"
GREEN  = "#27ae60"
YELLOW = "#f39c12"
RED    = "#e74c3c"
ORANGE = "#e67e22"


def _score_color(s):
    return GREEN if s >= 0.65 else YELLOW if s >= 0.35 else RED


def _score_label(s):
    return "High" if s >= 0.65 else "Medium" if s >= 0.35 else "Low"


# ── Gauge chart ───────────────────────────────────────────────────────────────
def _gauge(score, title, color):
    pct = round(score * 100, 1)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=pct,
        number={"suffix": "%", "font": {"size": 30, "family": FONT, "color": "#1d1d1f"}},
        title={"text": title, "font": {"size": 12, "family": FONT, "color": "#86868b"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#e8e8e8",
                     "tickfont": {"size": 9, "color": "#aaa"}},
            "bar": {"color": color, "thickness": 0.28},
            "bgcolor": "white",
            "borderwidth": 0,
            "steps": [
                {"range": [0,  35], "color": "#fff0f0"},
                {"range": [35, 65], "color": "#fffbf0"},
                {"range": [65, 100], "color": "#f0faf3"},
            ],
            "threshold": {"line": {"color": color, "width": 3},
                          "thickness": 0.75, "value": pct},
        },
    ))
    fig.update_layout(height=210, margin=dict(l=16, r=16, t=48, b=4),
                      paper_bgcolor="white", font_family=FONT)
    return fig


# ── Radar chart ───────────────────────────────────────────────────────────────
def _radar(entries):
    cats = ["RQ1 Solar", "RQ2 Wind", "RQ3 Hybrid"]
    colors = [BRAND, ORANGE, "#2980b9"]
    fig = go.Figure()
    for i, (name, r1, r2, r3) in enumerate(entries):
        vals = [r1 * 100, r2 * 100, r3 * 100]
        fig.add_trace(go.Scatterpolar(
            r=vals + [vals[0]],
            theta=cats + [cats[0]],
            fill="toself",
            name=name,
            line=dict(color=colors[i % len(colors)], width=2),
            fillcolor=colors[i % len(colors)],
            opacity=0.18,
        ))
        # dots on vertices
        fig.add_trace(go.Scatterpolar(
            r=vals + [vals[0]],
            theta=cats + [cats[0]],
            mode="markers",
            marker=dict(color=colors[i % len(colors)], size=8),
            showlegend=False,
            hovertemplate="%{theta}: %{r:.1f}%<extra></extra>",
        ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], ticksuffix="%",
                            tickfont=dict(size=9, color="#bbb"), gridcolor="#f0f0f0",
                            linecolor="#e8e8e8"),
            angularaxis=dict(tickfont=dict(size=13, family=FONT, color="#444"),
                             linecolor="#e8e8e8", gridcolor="#f5f5f5"),
            bgcolor="white",
        ),
        showlegend=len(entries) > 1,
        legend=dict(font=dict(family=FONT, size=12), orientation="h",
                    yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        paper_bgcolor="white",
        margin=dict(l=50, r=50, t=16, b=40),
        height=300,
        font_family=FONT,
    )
    return fig


# ── Metric pill ───────────────────────────────────────────────────────────────
def _pill(label, value, unit="", color="#1d1d1f"):
    return html.Div([
        html.Div(label, style={
            "fontSize": "9px", "color": "#86868b", "fontWeight": "700",
            "textTransform": "uppercase", "letterSpacing": "0.08em",
            "marginBottom": "3px", "fontFamily": FONT,
        }),
        html.Span(str(value), style={
            "fontSize": "17px", "fontWeight": "700", "color": color, "fontFamily": FONT,
        }),
        html.Span(f" {unit}", style={
            "fontSize": "11px", "color": "#aaa", "fontFamily": FONT,
        }) if unit else None,
    ], style={
        "padding": "10px 14px", "backgroundColor": "#fafafa",
        "borderRadius": "10px", "border": "1px solid #f0f0f0", "flex": "1",
        "minWidth": "90px",
    })


# ── Single municipality panel ─────────────────────────────────────────────────
def _panel(row, accent=BRAND):
    r1, r2, r3 = row["rq1_score"], row["rq2_score"], row["rq3_score"]
    conflict_colors = {"none": GREEN, "low": YELLOW, "medium": ORANGE, "high": RED}

    gauges = html.Div([
        html.Div(dcc.Graph(figure=_gauge(r1, "RQ1 · Solar Potential",  _score_color(r1)),
                           config={"displayModeBar": False}), style={"flex": "1"}),
        html.Div(dcc.Graph(figure=_gauge(r2, "RQ2 · Wind Viability",   _score_color(r2)),
                           config={"displayModeBar": False}), style={"flex": "1"}),
        html.Div(dcc.Graph(figure=_gauge(r3, "RQ3 · Hybrid Zone",      _score_color(r3)),
                           config={"displayModeBar": False}), style={"flex": "1"}),
    ], style={"display": "flex", "gap": "6px"})

    badges = html.Div([
        html.Span(_score_label(s), style={
            "fontSize": "11px", "fontWeight": "700",
            "color": _score_color(s), "backgroundColor": _score_color(s) + "22",
            "padding": "3px 10px", "borderRadius": "20px", "fontFamily": FONT,
        }) for s in [r1, r2, r3]
    ], style={"display": "flex", "gap": "6px", "justifyContent": "space-around",
              "marginTop": "-4px", "marginBottom": "16px"})

    metrics = html.Div([
        _pill("Solar Irradiance",   f"{row['avg_solar_pvout']:.2f}", "kWh/m²/d"),
        _pill("Wind Power",         f"{row['avg_wind_wpd']:.1f}",   "W/m²"),
        _pill("Available Land",     f"{row['available_land_ha']:,.0f}", "ha"),
        _pill("Grid Distance",      f"{row['grid_distance_km']:.1f}", "km"),
        _pill("Natura 2000",        f"{row['natura2000_overlap_pct']:.1f}", "%",
              color=RED if row['natura2000_overlap_pct'] > 40
                    else YELLOW if row['natura2000_overlap_pct'] > 15 else GREEN),
        _pill("Conflict",           row["conflict_level"].capitalize(),
              color=conflict_colors.get(row["conflict_level"], "#1d1d1f")),
    ], style={"display": "flex", "gap": "8px", "flexWrap": "wrap"})

    return html.Div([
        html.Div(row["gemeente_naam"], style={
            "fontSize": "20px", "fontWeight": "800", "color": accent,
            "letterSpacing": "-0.02em", "fontFamily": FONT,
            "marginBottom": "16px", "paddingBottom": "12px",
            "borderBottom": f"2px solid {accent}22",
        }),
        gauges,
        badges,
        metrics,
    ], style={
        "backgroundColor": "white", "borderRadius": "16px", "padding": "24px",
        "boxShadow": "0 2px 16px rgba(0,0,0,0.07)", "border": "1px solid #f0f0f0",
        "flex": "1", "minWidth": "0", "overflow": "hidden",
    })


# ── HTML report ───────────────────────────────────────────────────────────────
def _html_report(rows):
    date = datetime.date.today().strftime("%B %d, %Y")

    def _arc_svg(score, label, color):
        pct = score * 100
        r, cx, cy = 55, 70, 70
        rad = math.radians(180 - (pct / 100 * 180))
        x = cx + r * math.cos(rad)
        y = cy - r * math.sin(rad)
        return f"""
        <div style="text-align:center;flex:1;min-width:120px">
          <svg width="140" height="90" viewBox="0 0 140 90">
            <path d="M 15 70 A 55 55 0 0 1 125 70"
                  fill="none" stroke="#f0f0f0" stroke-width="12" stroke-linecap="round"/>
            <path d="M 15 70 A 55 55 0 0 1 {x:.1f} {y:.1f}"
                  fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round"/>
            <text x="70" y="65" text-anchor="middle"
                  font-size="20" font-weight="700" fill="#1d1d1f" font-family="Arial">{pct:.0f}%</text>
          </svg>
          <div style="font-size:11px;color:#86868b;font-weight:600;
                      text-transform:uppercase;letter-spacing:.06em">{label}</div>
        </div>"""

    def _muni_block(row, accent):
        r1, r2, r3 = row["rq1_score"], row["rq2_score"], row["rq3_score"]
        conflict_colors = {"none": GREEN, "low": YELLOW, "medium": ORANGE, "high": RED}
        c_color = conflict_colors.get(row["conflict_level"], "#555")
        return f"""
        <div style="margin-bottom:28px;padding:28px;border:1px solid #e0e0e0;
                    border-radius:14px;border-top:4px solid {accent};background:white">
          <h2 style="margin:0 0 20px;font-size:22px;color:{accent};font-family:Arial">
            {row['gemeente_naam']}
          </h2>
          <div style="display:flex;gap:8px;margin-bottom:24px;flex-wrap:wrap">
            {_arc_svg(r1,'RQ1 · Solar',_score_color(r1))}
            {_arc_svg(r2,'RQ2 · Wind', _score_color(r2))}
            {_arc_svg(r3,'RQ3 · Hybrid',_score_color(r3))}
          </div>
          <table style="width:100%;border-collapse:collapse;font-family:Arial;font-size:13px">
            <tr style="background:#f5f6f8">
              <th style="padding:9px 14px;text-align:left;color:#666;font-weight:600;border-radius:6px 0 0 6px">Metric</th>
              <th style="padding:9px 14px;text-align:right;color:#666;font-weight:600;border-radius:0 6px 6px 0">Value</th>
            </tr>
            {"".join(f'<tr><td style="padding:8px 14px;border-bottom:1px solid #f5f5f5;color:#333">{k}</td><td style="padding:8px 14px;border-bottom:1px solid #f5f5f5;text-align:right;font-weight:600;color:{vc}">{v}</td></tr>'
                     for k,v,vc in [
                         ("Solar Irradiance",       f"{row['avg_solar_pvout']:.2f} kWh/m²/day", "#333"),
                         ("Wind Power Density",     f"{row['avg_wind_wpd']:.1f} W/m²",          "#333"),
                         ("Available Land",         f"{row['available_land_ha']:,.0f} ha",       "#333"),
                         ("Grid Distance",          f"{row['grid_distance_km']:.1f} km",         "#333"),
                         ("Natura 2000 Overlap",    f"{row['natura2000_overlap_pct']:.1f}%",
                          RED if row['natura2000_overlap_pct']>40 else YELLOW if row['natura2000_overlap_pct']>15 else GREEN),
                         ("Conflict Level",         row['conflict_level'].capitalize(),           c_color),
                     ])}
          </table>
        </div>"""

    colors = [BRAND, ORANGE]
    sections = "".join(_muni_block(r, colors[i % 2]) for i, r in enumerate(rows))
    title = " vs. ".join(r["gemeente_naam"] for r in rows)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>GreenGrid Report — {title}</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:Arial,sans-serif;background:#f4f6f5;color:#1d1d1f}}
  .wrap{{max-width:820px;margin:0 auto;padding:40px 24px}}
  @media print{{body{{background:white}}.wrap{{padding:0}}button{{display:none}}}}
</style>
</head>
<body>
<div class="wrap">
  <div style="background:{BRAND};color:white;padding:32px 36px;border-radius:16px;margin-bottom:28px">
    <div style="font-size:11px;opacity:.6;letter-spacing:.12em;text-transform:uppercase;margin-bottom:8px">
      GreenGrid Consulting · Advisory Report
    </div>
    <div style="font-size:28px;font-weight:800;letter-spacing:-.02em;margin-bottom:6px">{title}</div>
    <div style="font-size:13px;opacity:.65">Renewable Energy Siting Assessment · Netherlands · {date}</div>
  </div>

  <div style="background:white;padding:18px 22px;border-radius:12px;border:1px solid #e0e0e0;
              margin-bottom:24px;font-size:12px;line-height:1.7;color:#666">
    <strong style="color:#1d1d1f">Scoring methodology —</strong>
    <b>RQ1 Solar</b>: solar irradiance (50%) + grid proximity (30%) + available land (20%).
    <b>RQ2 Wind</b>: wind power density (60%) + Natura 2000 penalty (40%).
    <b>RQ3 Hybrid</b>: combined wind + solar + conflict composite.
    All scores normalised 0–100% relative to all 342 Dutch municipalities.
  </div>

  {sections}

  <div style="text-align:center;font-size:11px;color:#bbb;margin-top:24px;
              padding-top:16px;border-top:1px solid #e8e8e8">
    Generated by GreenGrid NL &nbsp;·&nbsp;
    Data: Global Solar Atlas · Global Wind Atlas · Natura 2000 · CBS &nbsp;·&nbsp; {date}
  </div>
</div>
</body>
</html>"""


# ── Layout ────────────────────────────────────────────────────────────────────
def layout(**kwargs):
    return html.Div([

        # ── Top bar ───────────────────────────────────────────────────────────
        html.Div([
            html.Div([
                html.Span("Municipality Scorecard", style={
                    "fontWeight": "700", "fontSize": "15px",
                    "color": "#1d1d1f", "fontFamily": FONT, "letterSpacing": "-0.02em",
                }),
                html.Span(" · Renewable Energy Siting Assessment", style={
                    "fontSize": "13px", "color": "#86868b", "fontFamily": FONT,
                }),
            ]),
            html.Button(
                "↓  Download Report",
                id="sc-download-btn", n_clicks=0,
                style={
                    "backgroundColor": BRAND, "color": "white", "border": "none",
                    "borderRadius": "20px", "padding": "9px 22px", "fontSize": "13px",
                    "fontWeight": "600", "cursor": "pointer", "fontFamily": FONT,
                    "letterSpacing": "-0.01em",
                },
            ),
            dcc.Download(id="sc-download"),
        ], style={
            "display": "flex", "justifyContent": "space-between", "alignItems": "center",
            "padding": "14px 28px", "backgroundColor": "white",
            "borderBottom": "1px solid #f0f0f0", "flexShrink": "0",
        }),

        # ── Selector row ──────────────────────────────────────────────────────
        html.Div([
            html.Div([
                html.Div("PRIMARY MUNICIPALITY", style={
                    "fontSize": "9px", "fontWeight": "700", "color": BRAND,
                    "letterSpacing": "0.12em", "marginBottom": "6px", "fontFamily": FONT,
                }),
                dcc.Dropdown(
                    id="sc-muni-1",
                    options=[{"label": m, "value": m} for m in MUNICIPALITIES],
                    placeholder="Search and select a municipality…",
                    clearable=True,
                    style={"fontSize": "14px", "fontFamily": FONT},
                ),
            ], style={"flex": "1"}),

            html.Div("vs", style={
                "fontSize": "20px", "fontWeight": "800", "color": "#ddd",
                "alignSelf": "flex-end", "paddingBottom": "7px",
                "fontFamily": FONT, "flexShrink": "0",
            }),

            html.Div([
                html.Div("COMPARE WITH  (optional)", style={
                    "fontSize": "9px", "fontWeight": "700", "color": ORANGE,
                    "letterSpacing": "0.12em", "marginBottom": "6px", "fontFamily": FONT,
                }),
                dcc.Dropdown(
                    id="sc-muni-2",
                    options=[{"label": m, "value": m} for m in MUNICIPALITIES],
                    placeholder="Add a second municipality…",
                    clearable=True,
                    style={"fontSize": "14px", "fontFamily": FONT},
                ),
            ], style={"flex": "1"}),
        ], style={
            "display": "flex", "gap": "20px", "alignItems": "flex-end",
            "padding": "18px 28px", "backgroundColor": "white",
            "borderBottom": "1px solid #f0f0f0", "flexShrink": "0",
        }),

        # ── Main content ──────────────────────────────────────────────────────
        html.Div([
            dcc.Loading(type="dot", color=BRAND, children=[
                html.Div(id="sc-content", style={"padding": "24px 28px"}),
            ]),
        ], style={"flex": "1", "overflowY": "auto", "minHeight": "0"}),

    ], style={
        "display": "flex", "flexDirection": "column",
        "height": "calc(100vh - 52px)",
        "fontFamily": FONT, "backgroundColor": "#f4f6f5",
    })


# ── Callbacks ─────────────────────────────────────────────────────────────────
@callback(
    Output("sc-content", "children"),
    Input("sc-muni-1", "value"),
    Input("sc-muni-2", "value"),
)
def update_scorecard(muni1, muni2):
    if not muni1:
        return html.Div([
            html.Div("🌿", style={"fontSize": "52px", "marginBottom": "16px"}),
            html.Div("Select a municipality above to view its scorecard",
                     style={"fontSize": "15px", "color": "#aaa", "fontFamily": FONT}),
        ], style={
            "display": "flex", "flexDirection": "column",
            "alignItems": "center", "justifyContent": "center",
            "height": "55%", "gap": "4px",
        })

    row1 = df[df["gemeente_naam"] == muni1].iloc[0]
    radar_entries = [(muni1, row1["rq1_score"], row1["rq2_score"], row1["rq3_score"])]
    panels = [_panel(row1, BRAND)]

    if muni2 and muni2 != muni1:
        row2 = df[df["gemeente_naam"] == muni2].iloc[0]
        radar_entries.append((muni2, row2["rq1_score"], row2["rq2_score"], row2["rq3_score"]))
        panels.append(_panel(row2, ORANGE))

    radar_card = html.Div([
        html.Div("Score Overview", style={
            "fontSize": "11px", "fontWeight": "700", "color": "#86868b",
            "textTransform": "uppercase", "letterSpacing": "0.08em",
            "marginBottom": "4px", "fontFamily": FONT,
        }),
        dcc.Graph(figure=_radar(radar_entries),
                  config={"displayModeBar": False},
                  style={"height": "300px"}),
    ], style={
        "backgroundColor": "white", "borderRadius": "16px",
        "padding": "20px 24px 8px", "marginBottom": "20px",
        "boxShadow": "0 2px 16px rgba(0,0,0,0.06)", "border": "1px solid #f0f0f0",
    })

    return html.Div([
        radar_card,
        html.Div(panels, style={"display": "flex", "flexDirection": "column", "gap": "20px"}),
    ])


@callback(
    Output("sc-download", "data"),
    Input("sc-download-btn", "n_clicks"),
    State("sc-muni-1", "value"),
    State("sc-muni-2", "value"),
    prevent_initial_call=True,
)
def download_report(_, muni1, muni2):
    if not muni1:
        return None
    rows = [df[df["gemeente_naam"] == muni1].iloc[0].to_dict()]
    if muni2 and muni2 != muni1:
        rows.append(df[df["gemeente_naam"] == muni2].iloc[0].to_dict())
    filename = "_vs_".join(r["gemeente_naam"].replace(" ", "_") for r in rows)
    return dcc.send_string(_html_report(rows), f"GreenGrid_{filename}.html")
