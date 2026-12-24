"""APEX: yaris cizgisi laboratuvari (Streamlit arayuzu).

Calistirma:  streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from racing_line.atmosphere import track_density, track_elevation
from racing_line.default_lines import racing_line
from racing_line.f1_tracks import is_f1_track
from racing_line.geometry import cumulative_distance
from racing_line.speed import format_lap_time, speed_profile
from racing_line.teams import team_cars, team_vehicle
from racing_line.telemetry import OPENF1_CIRCUITS
from racing_line.track import all_tracks, drs_mask, load_track
from racing_line.vehicle import VEHICLES, Vehicle

st.set_page_config(page_title="APEX · Yarış Çizgisi", page_icon="🏁", layout="wide",
                   initial_sidebar_state="collapsed")

# --------------------------------------------------------------------------- #
# Gorunum
# --------------------------------------------------------------------------- #

BG = "#0B0D12"
CARD = "#12151C"
LINE = "#1F2430"
TEXT = "#E8EAEE"
MUTED = "#7C8496"
GRID = "rgba(255,255,255,0.05)"
GOOD, BAD = "#3DDC97", "#FF6B6B"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {BG}; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none; }}
.block-container {{ padding: 1.6rem 2.2rem 3rem; max-width: 1480px; }}

/* Ust cubuk */
.top {{ display: flex; align-items: baseline; gap: 14px; margin-bottom: 18px; }}
.logo {{ font-weight: 700; font-size: 1.35rem; letter-spacing: 0.22em; color: {TEXT}; }}
.logo b {{ color: var(--accent); }}
.tagline {{ color: {MUTED}; font-size: 0.85rem; }}
.top a {{ margin-left: auto; color: {MUTED}; font-size: 0.82rem; text-decoration: none; }}
.top a:hover {{ color: {TEXT}; }}

/* Kontrol cubugu: etiketler kucuk ve sakin */
.st-key-controls [data-testid="stWidgetLabel"] p {{ font-size: 0.7rem !important; color: {MUTED} !important;
  text-transform: uppercase; letter-spacing: 0.1em; font-weight: 600; }}
div[data-baseweb="select"] > div {{ background: {CARD}; border-color: {LINE}; border-radius: 10px; }}
[data-testid="stPopover"] button, .stButton button {{ background: {CARD}; border: 1px solid {LINE};
  border-radius: 10px; height: 40px; }}
.st-key-controls [data-testid="stWidgetLabel"] {{ min-height: 0; height: 24px; }}
.st-key-controls [data-testid="stButtonGroup"] [role="radiogroup"] button {{ height: 40px; }}
/* Acik anahtar: birincil renk acik gri oldugundan topuz koyu olmali */
[data-testid="stCheckbox"] label[data-selected="true"] > div:first-of-type > div {{ background: {BG}; }}
.st-key-controls [data-testid="stCheckbox"] {{ height: 40px; display: flex; align-items: center; }}
[data-testid="stPopoverBody"] {{ min-width: 560px; }}
.lap .time, .row .v, .spec .v {{ white-space: nowrap; }}
/* Orta genislik (tablet, kucuk pencere): kontroller iki satir, pist ve kart alt alta */
@media (max-width: 1150px) {{
  .stApp [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }}
  .st-key-controls > div > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  .st-key-controls > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{ flex: 1 1 30%; min-width: 210px; }}
  [data-testid="stColumn"]:has(.st-key-mapcard), [data-testid="stColumn"]:has(.lap) {{ flex: 1 1 100%; min-width: 100%; }}
}}
@media (max-width: 760px) {{
  .block-container {{ padding: 1rem 0.9rem 2rem; }}
  .top {{ flex-wrap: wrap; gap: 4px 12px; }}
  .tagline {{ order: 3; width: 100%; }}
  .lap .time {{ font-size: 2.5rem; }}
  [data-testid="stPopoverBody"] {{ min-width: 0; }}
}}
hr.sep {{ border: none; border-top: 1px solid {LINE}; margin: 10px 0 22px; }}

/* Pist karti */
.st-key-mapcard {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 18px; padding: 10px 18px 6px; }}

/* Tur karti */
.lap {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 18px; padding: 22px 22px 8px;
  position: relative; overflow: hidden; }}
.lap:before {{ content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px; background: var(--accent); }}
.lap .track {{ font-size: 0.72rem; color: {MUTED}; text-transform: uppercase; letter-spacing: 0.16em; font-weight: 600; }}
.lap .time {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: 3.1rem; color: #fff;
  line-height: 1.05; margin: 8px 0 4px; letter-spacing: -0.03em; }}
.lap .what {{ color: {MUTED}; font-size: 0.88rem; margin-bottom: 16px; }}
.lap .what b {{ color: {TEXT}; font-weight: 600; }}
.dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 7px;
  background: var(--accent); vertical-align: 1px; }}
.rows {{ border-top: 1px solid {LINE}; }}
.row {{ display: flex; align-items: baseline; padding: 11px 0; border-bottom: 1px solid {LINE}; }}
.row .k {{ color: {MUTED}; font-size: 0.86rem; }}
.row .v {{ margin-left: auto; font-family: 'JetBrains Mono', monospace; color: {TEXT}; font-size: 0.98rem; }}
.row .d {{ width: 76px; text-align: right; font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: {MUTED}; }}
.good {{ color: {GOOD} !important; }} .bad {{ color: {BAD} !important; }}
.specs {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1px; background: {LINE};
  border-radius: 12px; overflow: hidden; margin: 16px 0 14px; }}
.spec {{ background: {CARD}; padding: 10px 12px; }}
.spec .k {{ color: {MUTED}; font-size: 0.72rem; letter-spacing: 0.04em; }}
.spec .v {{ color: {TEXT}; font-family: 'JetBrains Mono', monospace; font-size: 0.92rem; margin-top: 2px; }}
.hint {{ color: {MUTED}; font-size: 0.8rem; line-height: 1.45; }}
.panel-title {{ font-size: 0.7rem; color: {MUTED}; text-transform: uppercase; letter-spacing: 0.12em;
  font-weight: 600; margin: 6px 0 2px; }}

/* Sekmeler */
.stTabs [data-baseweb="tab-list"] {{ gap: 24px; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ height: 44px; padding: 0 2px; background: transparent; font-weight: 600; color: {MUTED}; }}
.stTabs [aria-selected="true"] {{ color: {TEXT}; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: var(--accent); }}
.note {{ color: {MUTED}; font-size: 0.84rem; }}
</style>
""", unsafe_allow_html=True)


def layout(fig: go.Figure, height: int, margin: dict | None = None, **kw) -> go.Figure:
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#AEB4C2", size=12),
        margin=margin or dict(l=8, r=8, t=36, b=8), hoverlabel=dict(bgcolor=CARD, font_color="#fff", bordercolor=LINE),
        legend=dict(orientation="h", y=1.06, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=11)), **kw)
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


def row(label: str, value: str, delta: str = "", tone: str = "") -> str:
    return (f'<div class="row"><span class="k">{label}</span><span class="v">{value}</span>'
            f'<span class="d {tone}">{delta}</span></div>')


def spec(label: str, value: str) -> str:
    return f'<div class="spec"><div class="k">{label}</div><div class="v">{value}</div></div>'


# --------------------------------------------------------------------------- #
# Onbellekli hesaplar
# --------------------------------------------------------------------------- #

@st.cache_data(show_spinner="Pist yükleniyor...")
def get_track(name: str):
    return load_track(name)


@st.cache_data(show_spinner="Yarış çizgisi hesaplanıyor...", max_entries=100)
def get_min_curvature(name: str, width: float, margin: float):
    return racing_line(get_track(name), width, margin)


@st.cache_data(show_spinner=False, max_entries=100)
def get_min_time(name: str, width: float, margin: float, vehicle: Vehicle, knot_spacing: float,
                 use_drs: bool, _progress=None):
    from racing_line.min_time import minimum_time_line

    track = get_track(name)
    return minimum_time_line(track, vehicle, start=get_min_curvature(name, width, margin),
                             vehicle_width=width, safety_margin=margin,
                             knot_spacing=knot_spacing, callback=_progress,
                             drs=drs_mask(track) if use_drs else None)


@st.cache_data(show_spinner="Gerçek tur indiriliyor...", max_entries=100)
def get_real_lap(name: str, year: int, team: str | None):
    from racing_line.compare import map_real_lap
    from racing_line.telemetry import fetch_fastest_lap

    return map_real_lap(fetch_fastest_lap(name, year, team=team), get_track(name))


TEAMS = team_cars()
SEASONS = sorted({r["year"] for r in TEAMS}, reverse=True)
GENERIC = "Genel"


def team_record(year: int, team: str) -> dict:
    return next(r for r in TEAMS if r["year"] == year and r["team"] == team)


def season_order(year: int) -> list[dict]:
    """Sezonun takimlari, ortak pistlerdeki gercek en iyi turlarin ortalamasina gore (hizlidan yavasa)."""
    recs = [r for r in TEAMS if r["year"] == year]
    common = set.intersection(*(set(r["laps"]) for r in recs)) or set(recs[0]["laps"])
    return sorted(recs, key=lambda r: np.mean([r["laps"][t]["real"] for t in common if t in r["laps"]]))


def track_label(n: str) -> str:
    return n[:-5] if is_f1_track(n) else f"{n}  ·  klasik (2019)"


# --------------------------------------------------------------------------- #
# Ust cubuk ve kontroller
# --------------------------------------------------------------------------- #

st.markdown('<div class="top"><span class="logo">APE<b>X</b></span>'
            '<span class="tagline">En hızlı yarış çizgisi · gerçek F1 verisiyle</span>'
            '<a href="https://github.com/EmirhanSaral1903/race" target="_blank">GitHub ↗</a></div>',
            unsafe_allow_html=True)

TRACKS = all_tracks()
controls = st.container(key="controls")
c_track, c_season, c_car, c_line, c_real, c_set = controls.columns([2.1, 0.9, 1.6, 1.6, 1.1, 0.9],
                                                                   vertical_alignment="bottom")
track_name = c_track.selectbox("Pist", TRACKS, index=TRACKS.index("Monza 2025"), format_func=track_label)
base_track = track_name[:-5] if is_f1_track(track_name) else track_name

season_opt = c_season.selectbox("Sezon", SEASONS + [GENERIC] if TEAMS else [GENERIC])
team_rec = None
if season_opt != GENERIC:
    season = int(season_opt)
    team = c_car.selectbox("Takım", [r["team"] for r in season_order(season)])
    team_rec = team_record(season, team)
    preset = team_vehicle(season, team)
    preset_key = f"{season}_{team}"
    accent = team_rec["color"]
else:
    preset_key = c_car.selectbox("Araç", list(VEHICLES), index=list(VEHICLES).index("f1_2025"),
                                 format_func=lambda k: VEHICLES[k].name)
    preset = VEHICLES[preset_key]
    season, team, accent = 2025, None, "#FF2D55"

line_kind = c_line.segmented_control("Çizgi", ["Min eğrilik", "Min zaman"], default="Min eğrilik",
                                     required=True, width="stretch",
                                     help="Min zaman, çizgiyi doğrudan tur süresine göre optimize eder "
                                          "(~0.5–2 dk, sonuç önbelleğe alınır).")

has_drs = drs_mask(get_track(track_name)) is not None
has_real = track_name in OPENF1_CIRCUITS
compare = c_real.toggle("Gerçek tur", value=False, disabled=not has_real,
                        help=("Seçili takımın bu sezondaki en hızlı sıralama turuyla karşılaştır" if team_rec else
                              "2025 sıralamasının en hızlı turuyla karşılaştır") if has_real
                        else "Bu pist için gerçek tur verisi yok")

with c_set.popover("Ayarlar", icon=":material/tune:", width="stretch"):
    g1, g2 = st.columns(2)
    use_drs = g1.toggle("DRS bölgeleri", value=has_drs, disabled=not has_drs,
                        help="2025 sıralama turlarından çıkarılan DRS bölgeleri" if has_drs
                        else "Bu pist için DRS verisi yok")
    use_alt = g2.toggle("Rakım (hava yoğunluğu)", value=True,
                        help=f"Pist ~{track_elevation(track_name):.0f} m: hava yoğunluğu deniz seviyesinin "
                             f"%{track_density(track_name) / 1.225 * 100:.0f}'i. Bastırma ve direnç bununla orantılı.")
    st.markdown('<div class="panel-title">Araç</div>', unsafe_allow_html=True)
    k = preset_key
    a1, a2 = st.columns(2)
    mu = a1.slider("Lastik tutuşu μ", 0.5, 3.2, float(preset.mu), 0.01, key=f"mu_{k}", help="Yağmur için düşürün")
    power = a2.slider("Motor gücü [kW]", 50, 1000, int(round(preset.power / 1e3)), 5, key=f"p_{k}")
    cl_a = a1.slider("Bastırma ClA [m²]", 0.0, 8.0, float(preset.cl_a), 0.01, key=f"cl_{k}")
    cd_a = a2.slider("Sürükleme CdA [m²]", 0.2, 2.5, float(preset.cd_a), 0.01, key=f"cd_{k}")
    mass = a1.slider("Kütle [kg]", 500, 2500, int(preset.mass), 10, key=f"m_{k}")
    drs_factor = a2.slider("DRS direnç çarpanı", 0.3, 1.0, float(preset.drs_factor), 0.01, key=f"drs_{k}",
                           help="1 = DRS yok")
    traction = a1.slider("Çekiş oranı", 0.2, 1.0, float(preset.traction), 0.01, key=f"tr_{k}",
                         help="Hızlanmada kullanılabilen tutuş oranı (yalnızca arka tekerlekler iter)")
    brake_ratio = a2.slider("Fren / yanal tutuş", 0.6, 1.8, float(preset.brake_ratio), 0.01, key=f"br_{k}")
    st.markdown('<div class="panel-title">Pist sınırları ve çözücü</div>', unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    v_width = b1.slider("Araç genişliği [m]", 1.5, 2.5, 2.0, 0.1)
    s_margin = b2.slider("Güvenlik payı [m]", 0.0, 2.0, 0.5, 0.1)
    knot_spacing = b3.slider("Düğüm aralığı [m]", 5, 40, 10, 5, help="Yalnızca min zaman için. 10 m önerilir.")

vehicle = preset.with_(mu=mu, power=power * 1e3, cl_a=cl_a, cd_a=cd_a, mass=float(mass),
                       drs_factor=drs_factor, traction=traction, brake_ratio=brake_ratio)
if use_alt:
    vehicle = vehicle.with_(rho=track_density(track_name))
drs_on = use_drs and has_drs  # Takimlar sekmesi: kaydiricidaki carpandan bagimsiz
use_drs = drs_on and vehicle.drs_factor < 1.0

st.markdown(f"<style>:root {{ --accent: {accent}; }}</style>", unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Hesap
# --------------------------------------------------------------------------- #

track = get_track(track_name)
drs = drs_mask(track) if use_drs else None
s_c = cumulative_distance(track.center)
mc_line = get_min_curvature(track_name, v_width, s_margin)

if line_kind == "Min zaman":
    bar = st.progress(0.0, text="Minimum-zaman optimizasyonu...")

    def progress(i: int, t: float) -> None:
        bar.progress(min(i / 2700, 1.0), text=f"Minimum-zaman optimizasyonu · adım {i} · en iyi {format_lap_time(t)}")

    mt = get_min_time(track_name, v_width, s_margin, vehicle, float(knot_spacing), use_drs, _progress=progress)
    bar.empty()
    line = mt.line
else:
    line = mc_line

center_prof = speed_profile(track.center, vehicle, drs=drs)
mc_prof = speed_profile(mc_line.points, vehicle, drs=drs)
race_prof = speed_profile(line.points, vehicle, drs=drs)

real, real_error = None, None
if compare:
    try:
        real = get_real_lap(track_name, season, team)
    except Exception as e:  # ag hatasi, seans yok vb.
        real_error = ("OpenF1'de bu seansın tur verisi yok." if getattr(e, "code", None) == 404
                      else f"{type(e).__name__}: {e}")

st.markdown('<hr class="sep">', unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Grafikler
# --------------------------------------------------------------------------- #


def closed(a: np.ndarray) -> np.ndarray:
    return np.vstack([a, a[:1]])


def track_map(height: int) -> go.Figure:
    fig = go.Figure()
    left, right = closed(track.left_boundary), closed(track.right_boundary)
    band = np.vstack([left, right[::-1], left[:1]])  # asfalt: sol kenar + ters sag kenar (tek serit)
    fig.add_trace(go.Scatter(x=band[:, 0], y=band[:, 1], fill="toself", fillcolor="#232835",
                             line=dict(width=0), hoverinfo="skip", showlegend=False))
    for b in (left, right):
        fig.add_trace(go.Scatter(x=b[:, 0], y=b[:, 1], mode="lines", line=dict(color="#2A3040", width=1),
                                 hoverinfo="skip", showlegend=False))
    if drs is not None:
        p = np.where(drs[:, None], line.points, np.nan)
        fig.add_trace(go.Scatter(x=p[:, 0], y=p[:, 1], mode="lines", name="DRS",
                                 line=dict(color="rgba(61,220,151,0.28)", width=13), hoverinfo="skip"))
    if line_kind == "Min zaman":
        m = closed(mc_line.points)
        fig.add_trace(go.Scatter(x=m[:, 0], y=m[:, 1], mode="lines", name="Min eğrilik",
                                 line=dict(color="rgba(255,255,255,0.3)", width=1.1, dash="dot"),
                                 hoverinfo="skip"))
    if real is not None:
        fig.add_trace(go.Scatter(x=real.xy[:, 0], y=real.xy[:, 1], mode="markers",
                                 name=f"Gerçek · {real.lap.driver.split()[-1].title()}",
                                 marker=dict(size=3.5, color="#fff", opacity=0.55), hoverinfo="skip"))
    p = line.points
    v = race_prof.v * 3.6
    fig.add_trace(go.Scatter(
        x=p[:, 0], y=p[:, 1], mode="markers", name="Yarış çizgisi", showlegend=False,
        marker=dict(size=4.5, color=v, colorscale="Turbo", cmin=float(v.min()), cmax=float(v.max()),
                    colorbar=dict(title=dict(text="km/h", side="top"), orientation="h", thickness=6,
                                  len=0.35, x=1.0, xanchor="right", y=-0.02, yanchor="top",
                                  outlinewidth=0, tickfont=dict(size=10))),
        customdata=np.column_stack([s_c, v]),
        hovertemplate="%{customdata[0]:.0f} m · %{customdata[1]:.0f} km/h<extra></extra>"))
    fig.add_trace(go.Scatter(x=[p[0, 0]], y=[p[0, 1]], mode="markers", name="Başlangıç", showlegend=False,
                             marker=dict(symbol="square", size=10, color="#fff", line=dict(color=BG, width=2)),
                             hovertemplate="Başlangıç / bitiş<extra></extra>"))
    fig.update_yaxes(scaleanchor="x", scaleratio=1, visible=False)
    fig.update_xaxes(visible=False)
    return layout(fig, height, margin=dict(l=0, r=0, t=30, b=40))


def telemetry_chart() -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.06)
    fig.add_trace(go.Scatter(x=s_c, y=center_prof.v * 3.6, name="Orta çizgi",
                             line=dict(color="#3A4152", width=1)), 1, 1)
    if line_kind == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_prof.v * 3.6, name="Min eğrilik",
                                 line=dict(color="#8A93A6", width=1.2)), 1, 1)
    fig.add_trace(go.Scatter(x=s_c, y=race_prof.v * 3.6, name=line_kind,
                             line=dict(color=accent, width=2.2)), 1, 1)
    if real is not None:
        o = np.argsort(real.s_car)
        fig.add_trace(go.Scatter(x=real.s_car[o], y=real.v_car[o] * 3.6, mode="markers", name="Gerçek",
                                 marker=dict(size=3.5, color="#fff")), 1, 1)
    if drs is not None:
        fig.add_trace(go.Scatter(x=s_c, y=np.where(drs, 0.0, np.nan) + 60, mode="lines", name="DRS açık",
                                 line=dict(color=GOOD, width=5), hoverinfo="skip"), 1, 1)
    fig.add_trace(go.Scatter(x=np.r_[s_c, s_c[::-1]], y=np.r_[track.width_right, -track.width_left[::-1]],
                             fill="toself", fillcolor="rgba(255,255,255,0.04)", line=dict(width=0),
                             name="Pist", hoverinfo="skip", showlegend=False), 2, 1)
    if line_kind == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_line.alpha, name="Min eğrilik", showlegend=False,
                                 line=dict(color="#8A93A6", width=1.2)), 2, 1)
    fig.add_trace(go.Scatter(x=s_c, y=line.alpha, name=line_kind, showlegend=False,
                             line=dict(color=accent, width=2)), 2, 1)
    if real is not None:
        fig.add_trace(go.Scatter(x=real.s_pos, y=real.alpha_pos, mode="markers", name="Gerçek", showlegend=False,
                                 marker=dict(size=3.5, color="#fff")), 2, 1)
    fig.update_yaxes(title_text="hız [km/h]", row=1, col=1)
    fig.update_yaxes(title_text="sağa kayma [m]", row=2, col=1)
    fig.update_xaxes(title_text="mesafe [m]", row=2, col=1)
    return layout(fig, 620, hovermode="x unified")


def teams_section() -> None:
    recs = [r for r in TEAMS if r["year"] == season]
    if not recs:
        st.info("Takım verisi yok.")
        return
    st.markdown(f'<div class="note">{season} sezonunun bütün araçları, {track_label(track_name)} pistinde aynı '
                f'çizgi üzerinde ({line_kind.lower()}). Çubuk: modelde en hızlıya fark. ◆: gerçek sıralamada en '
                'hızlı takıma fark (bu pistte kuru seans varsa).</div>', unsafe_allow_html=True)
    mask = drs_mask(track) if drs_on else None
    rows = []
    for r in recs:
        vh = team_vehicle(season, r["team"]).with_(rho=vehicle.rho)
        t = speed_profile(line.points, vh, drs=mask).lap_time
        rows.append((r, t, r["laps"].get(base_track, {}).get("real")))
    rows.sort(key=lambda x: x[1])
    best = rows[0][1]
    names = [r["team"] for r, _, _ in rows][::-1]
    times = [t for _, t, _ in rows][::-1]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=names, x=[t - best for t in times], orientation="h",
        marker=dict(color=[r["color"] for r, _, _ in rows][::-1], line=dict(width=0)),
        text=[f"{format_lap_time(t)}  +{t - best:.3f}" if t > best else format_lap_time(t) for t in times],
        textposition="outside", cliponaxis=False, name="Model",
        hovertemplate="%{y}: %{text}<extra></extra>"))
    best_real = min((rt for _, _, rt in rows if rt), default=None)
    reals = [(r["team"], rt - best_real) for r, _, rt in rows if rt]
    if reals:
        fig.add_trace(go.Scatter(y=[n for n, _ in reals], x=[g for _, g in reals], mode="markers",
                                 name="Gerçek", marker=dict(symbol="diamond", size=10, color="#fff",
                                                            line=dict(color=BG, width=1))))
    lo = min([0.0] + [g for _, g in reals]) - 0.1
    hi = max([max(times) - best] + [g for _, g in reals])
    fig.update_xaxes(title_text="en hızlıya fark [s]", range=[lo, hi * 1.4 + 0.15])
    st.plotly_chart(layout(fig, 80 + 38 * len(rows), showlegend=bool(reals), bargap=0.35), width="stretch")

    table = []
    for r, t, rt in rows:
        p = r["params"]
        table.append({"Takım": r["team"], "Model": format_lap_time(t),
                      "Gerçek": format_lap_time(rt) if rt else "—",
                      "μ": p["mu"], "ClA": p["cl_a"], "CdA": p["cd_a"], "Güç [kW]": round(p["power"] / 1e3),
                      "DRS": p["drs_factor"], "Çekiş": p["traction"], "Hız hatası [km/h]": r["rmse_kmh"],
                      "Kalibrasyon pistleri": len(r["laps"])})
    st.dataframe(table, width="stretch", hide_index=True)
    st.markdown('<div class="note">Parametreler efektif değerlerdir: bir takımın yüksek gücü, o sezonki '
                'pilotlarının ve kurulumunun etkisini de içerir. Islak seanslar kalibrasyona alınmadı.</div>',
                unsafe_allow_html=True)


def delta_section() -> None:
    from racing_line.delta import corner_table, time_delta

    d = time_delta(track, race_prof, real)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.55, 0.45], vertical_spacing=0.06)
    fig.add_trace(go.Scatter(x=d.u, y=d.v_real * 3.6, name="Gerçek", line=dict(color="#fff", width=1.4)), 1, 1)
    fig.add_trace(go.Scatter(x=d.u, y=d.v_model * 3.6, name="Model", line=dict(color=accent, width=1.8)), 1, 1)
    delta = d.delta
    fig.add_trace(go.Scatter(x=d.u, y=np.minimum(delta, 0), fill="tozeroy", fillcolor="rgba(61,220,151,0.22)",
                             line=dict(width=0), name="model önde", hoverinfo="skip"), 2, 1)
    fig.add_trace(go.Scatter(x=d.u, y=np.maximum(delta, 0), fill="tozeroy", fillcolor="rgba(255,107,107,0.22)",
                             line=dict(width=0), name="gerçek önde", hoverinfo="skip"), 2, 1)
    fig.add_trace(go.Scatter(x=d.u, y=delta, name="model − gerçek", line=dict(color=TEXT, width=1.5)), 2, 1)
    for c in d.corners:
        fig.add_vline(x=c.apex, line=dict(color="rgba(255,255,255,0.1)", width=1, dash="dot"))
        fig.add_annotation(x=c.apex, y=1.02, yref="paper", text=f"V{c.number}", showarrow=False,
                           font=dict(size=10, color=MUTED))
    fig.update_yaxes(title_text="hız [km/h]", row=1, col=1)
    fig.update_yaxes(title_text="zaman farkı [s]", row=2, col=1)
    fig.update_xaxes(title_text="bitiş çizgisinden mesafe [m]", row=2, col=1)
    st.plotly_chart(layout(fig, 540, hovermode="x unified"), width="stretch")
    if d.corners:
        best = max(d.corners, key=lambda c: c.gain)
        worst = min(d.corners, key=lambda c: c.gain)
        st.markdown(
            '<div class="lap" style="padding:14px 20px 4px"><div class="rows" style="border:none">'
            + row(f"Model en çok kazanıyor · V{best.number}",
                  f"{best.v_min_model * 3.6:.0f} / {best.v_min_real * 3.6:.0f} km/h", f"{best.gain:+.2f} s", "good")
            + row(f"Model en çok kaybediyor · V{worst.number}",
                  f"{worst.v_min_model * 3.6:.0f} / {worst.v_min_real * 3.6:.0f} km/h", f"{worst.gain:+.2f} s", "bad")
            + "</div></div>", unsafe_allow_html=True)
        st.write("")
        st.dataframe(corner_table(d), width="stretch", hide_index=True)


def ghost_section() -> None:
    """Hayalet tur: model araci ile rakibi (gercek pilot ya da orta cizgi) ayni anda kosturur."""
    L = track.length
    ds = np.linalg.norm(np.roll(line.points, -1, 0) - line.points, axis=1)
    T_cum = np.concatenate([[0.0], np.cumsum(2 * ds / (race_prof.v + np.roll(race_prof.v, -1)))])
    s_ext = np.append(s_c, L)
    T = T_cum[-1]
    xy_ext = np.vstack([line.points, line.points[:1]])

    def xy_at(s):
        s = np.mod(s, L)
        return np.interp(s, s_ext, xy_ext[:, 0]), np.interp(s, s_ext, xy_ext[:, 1])

    def model_s(t):  # t: tur basindan (rakibin baslangic noktasindan) gecen sure
        return np.interp(np.mod(T0 + t, T), T_cum, s_ext)

    if real is not None and real.t_win is not None:
        name = f"{real.lap.driver.split()[-1].title()} (gerçek)"
        t_end = real.lap.lap_time

        def rival_s(t):
            return np.interp(t, real.t_win, real.s_win)
        s0 = float(np.mod(rival_s(0.0), L))
    else:
        name = "Orta çizgi"
        ds_c = np.linalg.norm(np.roll(track.center, -1, 0) - track.center, axis=1)
        Tc_cum = np.concatenate([[0.0], np.cumsum(2 * ds_c / (center_prof.v + np.roll(center_prof.v, -1)))])
        t_end = Tc_cum[-1]

        def rival_s(t):
            return np.interp(t, Tc_cum, s_ext) + L * (t >= Tc_cum[-1])
        s0 = 0.0
    T0 = float(np.interp(s0, s_ext, T_cum))
    t_max = max(T, t_end)
    times = np.arange(0.0, t_max + 1.0, 1.0)

    def frame_data(t):
        sm = model_s(min(t, T)) if t < T else s0
        sr = float(np.mod(rival_s(min(t, t_end)), L))
        # Zaman farki: modelin rakibin bulundugu noktaya varis suresi - t (negatif: model onde).
        gap = float(np.mod(np.interp(sr, s_ext, T_cum) - T0, T)) - min(t, t_end)
        if t >= t_end:
            gap = T - t_end
        mx, my = xy_at(sm)
        rx, ry = xy_at(sr)
        return [go.Scatter(x=[rx], y=[ry]), go.Scatter(x=[mx], y=[my])], gap

    left, right = closed(track.left_boundary), closed(track.right_boundary)
    band = np.vstack([left, right[::-1], left[:1]])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=band[:, 0], y=band[:, 1], fill="toself", fillcolor="#232835",
                             line=dict(width=0), hoverinfo="skip", showlegend=False))
    lp = closed(line.points)
    fig.add_trace(go.Scatter(x=lp[:, 0], y=lp[:, 1], mode="lines", line=dict(color="#3A4152", width=1.5),
                             hoverinfo="skip", showlegend=False))
    (r0, m0), gap0 = frame_data(0.0)
    fig.add_trace(go.Scatter(x=r0.x, y=r0.y, mode="markers", name=name,
                             marker=dict(size=16, color="#fff", line=dict(color=BG, width=2))))
    fig.add_trace(go.Scatter(x=m0.x, y=m0.y, mode="markers", name=f"Model · {format_lap_time(T)}",
                             marker=dict(size=16, color=accent, line=dict(color=BG, width=2))))
    # Sure ve fark yazisi da bir iz (metin): yeniden cizim gerektirmeden kare kare guncellenir.
    # Kendi (0-1 aralikli, ustte duran) eksenlerinde: her pist ve ekranda sol ust kosede kalir.

    def label(t, gap):
        if t == 0:
            return "0.0 s · başlatmak için ▶"
        return f"{t:.1f} s · model {'önde' if gap < 0 else 'geride'} {abs(gap):.2f} s"
    fig.add_trace(go.Scatter(x=[0], y=[1], xaxis="x2", yaxis="y2", mode="text", text=[label(0, 0)],
                             textposition="bottom right", cliponaxis=False,
                             textfont=dict(family="JetBrains Mono", size=15, color=TEXT),
                             hoverinfo="skip", showlegend=False))
    frames, steps = [], []
    for t in times:
        (r, m), gap = frame_data(float(t))
        txt = go.Scatter(x=[0], y=[1], xaxis="x2", yaxis="y2", text=[label(t, gap)])
        frames.append(go.Frame(data=[r, m, txt], traces=[2, 3, 4], name=f"{t:.1f}"))
        steps.append(dict(method="animate", label=f"{t:.0f}" if t % 10 == 0 else "",
                          args=[[f"{t:.1f}"], dict(mode="immediate", frame=dict(duration=0, redraw=False),
                                                   transition=dict(duration=0))]))
    fig.frames = frames

    def play(ms):
        return dict(method="animate", args=[None, dict(frame=dict(duration=ms, redraw=False), fromcurrent=True,
                                                         transition=dict(duration=ms, easing="linear"), mode="immediate")])
    fig.update_layout(
        updatemenus=[dict(type="buttons", direction="right", x=0.0, y=-0.02, xanchor="left", yanchor="top",
                          bgcolor=CARD, bordercolor=LINE, font=dict(color=TEXT), showactive=False,
                          buttons=[dict(label="▶ 1×", **play(1000)), dict(label="▶ 5×", **play(200)),
                                   dict(label="❚❚", method="animate",
                                        args=[[None], dict(mode="immediate", frame=dict(duration=0, redraw=False))])])],
        sliders=[dict(steps=steps, x=0, len=1, y=-0.02, yanchor="top", currentvalue=dict(visible=False),
                      bgcolor=LINE, activebgcolor=accent, bordercolor=LINE, tickcolor=MUTED,
                      font=dict(color=MUTED, size=10), pad=dict(t=48))])
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(yaxis=dict(scaleanchor="x", scaleratio=1),
                      xaxis2=dict(overlaying="x", range=[0, 1], fixedrange=True, visible=False),
                      yaxis2=dict(overlaying="y", range=[0, 1], fixedrange=True, visible=False))
    rival = name if real is not None else "orta çizgiden giden araç"
    tip = "" if real is not None else " Gerçek pilotla yarıştırmak için üstteki <b>Gerçek tur</b> anahtarını açın."
    st.markdown(f'<div class="note">Renkli nokta model, beyaz nokta {rival}. İkisi aynı anda başlar; başlık, '
                f'modelin rakibin bulunduğu noktaya ne kadar önce ya da sonra vardığını gösterir.{tip}</div>',
                unsafe_allow_html=True)
    layout(fig, 680, margin=dict(l=0, r=0, t=40, b=110))
    fig.update_layout(legend=dict(orientation="h", x=1.0, xanchor="right", y=1.05, bgcolor="rgba(0,0,0,0)"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# --------------------------------------------------------------------------- #
# Ana gorunum: solda pist, sagda tur karti
# --------------------------------------------------------------------------- #

col_map, col_card = st.columns([2.15, 1], gap="large")

with col_card:
    car_label = f"{team} {season}" if team_rec else vehicle.name
    drivers = " · ".join(d.split()[-1].title() for d in team_rec["drivers"]) if team_rec else ""
    kind = "2025 takvimi" if is_f1_track(track_name) else "klasik pist (2019)"
    rows = [row("Orta çizgi", format_lap_time(center_prof.lap_time))]
    if line_kind == "Min zaman":
        rows.append(row("Min eğrilik", format_lap_time(mc_prof.lap_time),
                        f"{mc_prof.lap_time - center_prof.lap_time:+.2f}", "good"))
        rows.append(row("Min zaman", format_lap_time(race_prof.lap_time),
                        f"{race_prof.lap_time - mc_prof.lap_time:+.2f}", "good"))
    else:
        rows.append(row("Min eğrilik", format_lap_time(race_prof.lap_time),
                        f"{race_prof.lap_time - center_prof.lap_time:+.2f}", "good"))
    rows.append(row("Azami / en düşük hız", f"{race_prof.v.max() * 3.6:.0f} / {race_prof.v.min() * 3.6:.0f}", "km/h"))
    if real is not None:
        gap = race_prof.lap_time - real.lap.lap_time
        rows.append(row(f"Gerçek · {real.lap.driver.split()[-1].title()} {real.lap.year}",
                        format_lap_time(real.lap.lap_time), f"{gap:+.2f}", "good" if abs(gap) < 1 else "bad"))
    specs = (spec("μ", f"{vehicle.mu:.2f}") + spec("Güç", f"{vehicle.power / 1e3:.0f} kW")
             + spec("Rakım", f"{track_elevation(track_name):.0f} m")
             + spec("ClA", f"{vehicle.cl_a:.2f}")
             + spec("CdA", f"{vehicle.cd_a:.2f}") + spec("DRS", "açık" if drs is not None else "kapalı"))
    st.markdown(f"""
<div class="lap">
  <div class="track">{track_label(track_name)} · {track.length / 1000:.3f} km · {kind}</div>
  <div class="time">{format_lap_time(race_prof.lap_time)}</div>
  <div class="what"><span class="dot"></span><b>{car_label}</b>{' · ' + drivers if drivers else ''}
    <br>{line_kind.lower()} çizgisi</div>
  <div class="rows">{''.join(rows)}</div>
  <div class="specs">{specs}</div>
</div>""", unsafe_allow_html=True)
    if real_error:
        st.error(f"Gerçek tur alınamadı: {real_error}")
    elif real is not None and not real.alignment.ok:
        st.warning(f"Gerçek tur pist verisine iyi oturmuyor (hizalama hatası {real.alignment.rms:.1f} m); "
                   "pist düzeni değişmiş olabilir.")

with col_map, st.container(key="mapcard"):
    st.plotly_chart(track_map(560), width="stretch", config={"displaylogo": False})

st.write("")
tab_ghost, tab_tel, tab_teams, tab_delta, tab_about = st.tabs(
    ["Hayalet tur", "Telemetri", "Takımlar", "Zaman farkı", "Yöntem"])
with tab_ghost:
    ghost_section()
with tab_tel:
    st.plotly_chart(telemetry_chart(), width="stretch")
with tab_teams:
    teams_section()
with tab_delta:
    if real is None:
        st.info("Zaman farkı analizi için üstteki **Gerçek tur** anahtarını açın.")
    else:
        delta_section()
with tab_about:
    st.markdown("""
**Minimum eğrilik:** Pist sınırları içinde toplam kare eğriliği en küçük çizgi (konveks QP başlangıcı +
gerçek eğrilik üzerinde Gauss-Newton).

**Minimum zaman:** Çizgi, spline düğümleriyle doğrudan tur süresine göre optimize edilir. Tur süresinin
gradyanı JAX ile kesin olarak hesaplanır; uzun düzlüklerden önceki virajlarda çıkış hızı için giriş feda edilir.

**Araç modeli:** Nokta kütle; sürtünme elipsi, arkadan çekiş sınırı, aerodinamik bastırma ve sürükleme,
motor gücü, DRS bölgelerinde direnç azalması, pist rakımına göre hava yoğunluğu. Hız profili ileri-geri geçiş yöntemiyle bulunur.

**Takım araçları:** Her takımın her sezondaki aracı, o sezonun kuru sıralama seanslarında takımın en hızlı
turlarının hız verisine (OpenF1) kalibre edildi. Değerler efektiftir.

**Veri:** 2025 takvimi pistleri, sıralama seansındaki bütün pilotların konumlarından üretildi (OpenF1; orta
çizgi ters minimum-eğrilikle, genişlik TUMFTM ya da nominal). Klasik pistler TUMFTM racetrack-database
(LGPL-3.0, ~2019). Gerçek turlar OpenF1. Ayrıntılar: [GitHub](https://github.com/EmirhanSaral1903/race).
""")
