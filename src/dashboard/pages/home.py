import json, os, sys
import dash
from dash import html, dcc, callback, Input, Output, State, dash_table, ctx
import plotly.express as px
import plotly.graph_objects as go
import geopandas as gpd
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.dashboard.nl_cypher import ask

dash.register_page(__name__, path="/", name="Map", order=0)

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_GPKG = os.getenv("GPKG_PATH") or os.path.join(_PROJECT_ROOT, "data", "processed", "greengrid_full.gpkg")
_gdf  = gpd.read_file(_GPKG, layer="municipalities").to_crs(4326).reset_index(drop=True)
_GJ   = json.loads(_gdf.to_json())
_DF   = pd.DataFrame(_gdf.drop(columns="geometry"))

_BESTUURLIJK = os.path.join(_PROJECT_ROOT, "data", "raw", "BestuurlijkeGebieden_2025.gpkg")
_prov_gdf = gpd.read_file(_BESTUURLIJK, layer="provinciegebied").to_crs(4326)

def _build_prov_border_trace(prov_gdf):
    lats, lons = [], []
    for geom in prov_gdf.geometry:
        polys = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        for poly in polys:
            ring = list(poly.exterior.coords)
            lons.extend(c[0] for c in ring)
            lats.extend(c[1] for c in ring)
            lons.append(None)
            lats.append(None)
    return go.Scattermapbox(
        lat=lats, lon=lons, mode="lines",
        line=dict(width=2.5, color="black"),
        hoverinfo="skip", showlegend=False,
    )

_PROV_BORDER_TRACE = _build_prov_border_trace(_prov_gdf)

SCORE_OPTIONS = [
    {"label": "Hybrid score",        "value": "hybrid_score"},
    {"label": "Wind score",          "value": "wind_score"},
    {"label": "Solar score",         "value": "solar_score"},
    {"label": "Grid distance (km)",  "value": "grid_distance_km"},
    {"label": "Available land (ha)", "value": "available_land_ha"},
]
C_COLORS = {"none": "#2ecc71", "low": "#f1c40f", "medium": "#e67e22", "high": "#e74c3c"}
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Helvetica Neue', Arial, sans-serif"
DRAWER_COLLAPSED = "48px"
DRAWER_EXPANDED  = "380px"

def _make_map(dff, color_col="hybrid_score", show_borders=False):
    reverse = color_col == "grid_distance_km"
    hover = {
        "hybrid_score":":.3f","wind_score":":.3f","solar_score":":.3f",
        "conflict_level":True,"grid_distance_km":":.2f","available_land_ha":":,.0f",
        "pop_density_km2":":,.0f",
    }
    if "provincie_naam" in dff.columns:
        hover["provincie_naam"] = True
    fig = px.choropleth_mapbox(
        dff, geojson=_GJ, locations=dff.index, color=color_col,
        color_continuous_scale="RdYlGn_r" if reverse else "RdYlGn",
        range_color=[0, dff[color_col].max()] if reverse else [0, 1],
        mapbox_style="open-street-map", zoom=6.4,
        center={"lat": 52.3, "lon": 5.3}, opacity=0.72,
        hover_name="gemeente_naam",
        hover_data=hover,
        labels={color_col: color_col.replace("_"," ").title()},
    )
    if show_borders:
        fig.add_trace(_PROV_BORDER_TRACE)
    fig.update_layout(margin=dict(l=0,r=0,t=0,b=0),
        coloraxis_colorbar=dict(thickness=12,len=0.55,x=0.99,tickfont=dict(size=11,family=FONT)),
        paper_bgcolor="rgba(0,0,0,0)")
    return fig

LBL = {"fontSize":"10px","fontWeight":"600","letterSpacing":"0.08em","color":"#86868b",
       "textTransform":"uppercase","marginBottom":"6px","display":"block","fontFamily":FONT}
HR  = html.Hr(style={"border":"none","borderTop":"1px solid #f0f0f0","margin":"14px 0"})

sidebar = html.Div([
    html.Span("COLOUR BY", style=LBL),
    dcc.Dropdown(id="map-color-col",options=SCORE_OPTIONS,value="hybrid_score",
                 clearable=False,style={"fontSize":"13px","fontFamily":FONT}),
    HR,
    html.Span("CONFLICT LEVEL", style=LBL),
    dcc.Checklist(id="map-conflict",
        options=[{"label":html.Span(lv,style={"color":"#1d1d1f","fontWeight":"600",
                  "fontSize":"13px","marginLeft":"5px","fontFamily":FONT}),"value":lv}
                 for lv in ["none","low","medium","high"]],
        value=["none","low","medium","high"],
        labelStyle={"display":"flex","alignItems":"center","marginBottom":"5px"}),
    HR,
    html.Span("PROVINCE BORDERS", style=LBL),
    dcc.RadioItems(id="map-province-borders",
        options=[{"label":html.Span("No", style={"fontSize":"13px","marginLeft":"5px","fontFamily":FONT}),"value":"no"},
                 {"label":html.Span("Yes",style={"fontSize":"13px","marginLeft":"5px","fontFamily":FONT}),"value":"yes"}],
        value="no", inline=True,
        labelStyle={"display":"inline-flex","alignItems":"center","marginRight":"14px"}),
    HR,
    html.Span("MIN AVAILABLE LAND (HA)", style=LBL),
    dcc.Slider(id="map-land",min=0,max=40000,step=500,value=0,
               marks={0:"0",10000:"10k",20000:"20k",40000:"40k"},
               tooltip={"placement":"bottom","always_visible":False}),
    HR,
    html.Span("MAX GRID DISTANCE (KM)", style=LBL),
    dcc.Slider(id="map-grid",min=0,max=25,step=0.5,value=25,
               marks={0:"0",5:"5",10:"10",25:"25+"},
               tooltip={"placement":"bottom","always_visible":False}),
    HR,
    html.Span("MAX POP DENSITY (KM2)", style=LBL),
    dcc.Slider(id="map-pop",min=0,max=7000,step=100,value=7000,
               marks={0:"0",2000:"2k",5000:"5k",7000:"7k"},
               tooltip={"placement":"bottom","always_visible":False}),
    HR,
    html.Div(id="map-count-badge"),
], style={"width":"200px","minWidth":"200px","flexShrink":"0","backgroundColor":"white",
           "borderRight":"1px solid #f0f0f0","padding":"20px 16px","overflowY":"auto","fontFamily":FONT})

chat_drawer = html.Div([
    html.Div([
        html.Button(
            [html.Span("+ ", style={"marginRight":"6px","fontSize":"14px","fontWeight":"300"}),
             html.Span("Ask the Knowledge Graph",style={"letterSpacing":"-0.01em"})],
            id="chat-toggle-btn",
            style={"background":"none","border":"none","cursor":"pointer","fontSize":"13px",
                   "fontWeight":"500","color":"#1d1d1f","fontFamily":FONT,"display":"flex",
                   "alignItems":"center","padding":"0"}),
        html.Button("Clear x", id="chat-clear-btn", n_clicks=0,
            style={"background":"none","border":"1px solid #d0d0d5","borderRadius":"20px",
                   "padding":"4px 12px","fontSize":"12px","color":"#86868b","cursor":"pointer",
                   "fontFamily":FONT,"display":"none"}),
    ], id="chat-toggle-bar",
    style={"height":"48px","display":"flex","alignItems":"center","justifyContent":"space-between",
           "padding":"0 18px","borderBottom":"1px solid #f0f0f0","cursor":"pointer"}),
    html.Div([
        html.Div([
            dcc.Input(id="chat-input",type="text",n_submit=0,
                placeholder="e.g. Top 10 wind municipalities with no Natura 2000 conflict",
                style={"flex":"1","border":"none","outline":"none","fontSize":"14px",
                       "color":"#1d1d1f","fontFamily":FONT,"backgroundColor":"transparent"}),
            html.Button("Ask", id="chat-submit", n_clicks=0,
                style={"flexShrink":"0","border":"none","backgroundColor":"#1d1d1f","color":"white",
                       "padding":"7px 16px","borderRadius":"20px","fontSize":"13px",
                       "fontWeight":"500","cursor":"pointer","fontFamily":FONT}),
        ], style={"display":"flex","alignItems":"center","gap":"8px","backgroundColor":"#f5f5f7",
                  "borderRadius":"12px","padding":"10px 14px","margin":"12px 18px 10px"}),
        dcc.Loading(type="circle",color="#1d1d1f",children=[
            html.Div(id="chat-output",
                     style={"padding":"0 18px 12px","overflowY":"auto","maxHeight":"260px"}),
        ]),
    ], id="chat-content", style={"display":"none"}),
], id="chat-drawer", style={"backgroundColor":"white","borderTop":"1px solid #e8e8ed",
   "flexShrink":"0","overflow":"hidden","height":DRAWER_COLLAPSED,"fontFamily":FONT})

layout = html.Div([
    dcc.Store(id="chat-is-open",data=False),
    dcc.Store(id="chat-has-results",data=False),
    html.Div([
        sidebar,
        html.Div([
            dcc.Graph(id="main-map",figure=_make_map(_DF),config={"scrollZoom":True},
                      style={"flex":"1","minHeight":"0"}),
            chat_drawer,
        ], style={"flex":"1","display":"flex","flexDirection":"column","minWidth":"0","height":"100%"}),
    ], style={"display":"flex","height":"calc(100vh - 52px)","overflow":"hidden"}),
], style={"fontFamily":FONT})

@callback(
    Output("main-map","figure"), Output("map-count-badge","children"), Output("filters-store","data"),
    Input("map-color-col","value"), Input("map-conflict","value"), Input("map-land","value"),
    Input("map-grid","value"), Input("map-pop","value"), Input("map-province-borders","value"),
)
def update_map(color_col,conflicts,min_land,max_grid,max_pop,prov_borders):
    dff = _DF[_DF["conflict_level"].isin(conflicts) &
              (_DF["available_land_ha"]>=min_land) &
              (_DF["grid_distance_km"]<=max_grid) &
              (_DF["pop_density_km2"]<=max_pop)]
    badge = html.Div([
        html.Span(f"{len(dff)}",style={"fontSize":"28px","fontWeight":"700","color":"#1d1d1f",
                                        "letterSpacing":"-0.03em","fontFamily":FONT}),
        html.Span(" / 342",style={"fontSize":"13px","color":"#86868b","fontFamily":FONT}),
        html.Br(),
        html.Span("municipalities",style={"fontSize":"11px","color":"#86868b","fontFamily":FONT}),
    ], style={"marginTop":"8px"})
    store={"conflict_levels":conflicts,"min_land_ha":min_land,"max_grid_km":max_grid,"max_pop_density":max_pop}
    return _make_map(dff, color_col, show_borders=prov_borders=="yes"), badge, store

@callback(
    Output("chat-is-open","data"),
    Input("chat-toggle-bar","n_clicks"), Input("chat-clear-btn","n_clicks"),
    State("chat-is-open","data"), prevent_initial_call=True,
)
def toggle_drawer(t,c,is_open):
    return False if ctx.triggered_id=="chat-clear-btn" else not is_open

@callback(
    Output("chat-drawer","style"), Output("chat-content","style"),
    Input("chat-is-open","data"),
)
def update_drawer(is_open):
    base={"backgroundColor":"white","borderTop":"1px solid #e8e8ed","flexShrink":"0",
          "overflow":"hidden","fontFamily":FONT}
    base["height"] = DRAWER_EXPANDED if is_open else DRAWER_COLLAPSED
    return base, {"display":"block"} if is_open else {"display":"none"}

@callback(
    Output("chat-output","children"), Output("chat-has-results","data"),
    Input("chat-submit","n_clicks"), Input("chat-input","n_submit"),
    Input("chat-clear-btn","n_clicks"),
    State("chat-input","value"), prevent_initial_call=True,
)
def run_chat(nc,ns,clear,question):
    if ctx.triggered_id=="chat-clear-btn": return None, False
    if not question or not question.strip(): return None, False
    result = ask(question.strip())
    if result["error"]:
        return html.Div([
            html.Span("Query failed: ",style={"fontSize":"13px","fontWeight":"500","color":"#ff3b30","fontFamily":FONT}),
            html.Code(result["error"],style={"fontSize":"11px","color":"#ff3b30"}),
        ]), True
    if not result["rows"]:
        return html.Div("No results.",style={"fontSize":"13px","color":"#86868b","fontFamily":FONT}), True
    tbl = dash_table.DataTable(
        columns=[{"name":c.replace("_"," "),"id":c} for c in result["columns"]],
        data=[dict(zip(result["columns"],row)) for row in result["rows"]],
        page_size=5, sort_action="native",
        style_table={"overflowX":"auto","borderRadius":"10px","border":"1px solid #e8e8ed"},
        style_header={"backgroundColor":"#f5f5f7","color":"#1d1d1f","fontWeight":"600",
                      "fontSize":"11px","textTransform":"uppercase","letterSpacing":"0.06em",
                      "padding":"8px 12px","border":"none","fontFamily":FONT},
        style_cell={"fontSize":"12px","padding":"7px 12px","border":"none",
                    "borderBottom":"1px solid #f5f5f7","fontFamily":FONT,"color":"#1d1d1f"},
        style_data_conditional=[{"if":{"row_index":"odd"},"backgroundColor":"#fafafa"}],
    )
    cypher_block = html.Details([
        html.Summary("View Cypher",style={"fontSize":"11px","color":"#86868b","cursor":"pointer","marginTop":"8px","fontFamily":FONT}),
        html.Pre(result["cypher"],style={"backgroundColor":"#f5f5f7","padding":"10px 14px",
            "borderRadius":"8px","fontSize":"11px","overflowX":"auto","marginTop":"6px",
            "color":"#1d1d1f","fontFamily":"'SF Mono','Fira Code',monospace","border":"1px solid #e8e8ed"}),
    ]) if result["cypher"] else html.Div()
    return html.Div([
        html.Span(f"{len(result['rows'])} results",style={"fontSize":"12px","color":"#86868b","fontFamily":FONT,"display":"block","marginBottom":"8px"}),
        tbl, cypher_block,
    ]), True

@callback(
    Output("chat-clear-btn","style"), Input("chat-has-results","data"),
)
def toggle_clear(has):
    base={"background":"none","border":"1px solid #d0d0d5","borderRadius":"20px","padding":"4px 12px",
          "fontSize":"12px","color":"#86868b","cursor":"pointer","fontFamily":FONT}
    base["display"]="inline-block" if has else "none"
    return base

@callback(
    Output("chat-is-open","data",allow_duplicate=True),
    Input("chat-submit","n_clicks"), Input("chat-input","n_submit"),
    prevent_initial_call=True,
)
def open_on_query(nc,ns): return True