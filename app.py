"""APEX: yaris cizgisi laboratuvari (Streamlit arayuzu).

Calistirma:  streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from racing_line.geometry import cumulative_distance
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import format_lap_time, speed_profile
from racing_line.teams import team_cars, team_vehicle
from racing_line.telemetry import OPENF1_CIRCUITS
from racing_line.f1_tracks import is_f1_track
from racing_line.track import all_tracks, drs_mask, load_track
from racing_line.vehicle import VEHICLES, Vehicle

st.set_page_config(page_title="APEX · Yarış Çizgisi Laboratuvarı", page_icon="🏁", layout="wide")

# --------------------------------------------------------------------------- #
# Gorunum
# --------------------------------------------------------------------------- #

ACCENT = "#FF2D55"
MUTED = "#8A93A6"
GRID = "rgba(255,255,255,0.06)"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText { font-family: 'Inter', sans-serif; }
h1, h2, h3, .hero-title { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.02em; }
.block-container { padding-top: 2.2rem; max-width: 1400px; }
section[data-testid="stSidebar"] { border-right: 1px solid #1C2130; }
section[data-testid="stSidebar"] .brand { font-family: 'Space Grotesk'; font-weight: 700; font-size: 1.5rem;
  letter-spacing: 0.08em; margin-bottom: 0; }
section[data-testid="stSidebar"] .brand span { color: #FF2D55; }
section[data-testid="stSidebar"] .tag { color: #8A93A6; font-size: 0.8rem; margin-top: -2px; margin-bottom: 1rem; }
.side-label { color: #8A93A6; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em;
  margin: 1.1rem 0 0.3rem; font-weight: 600; }

.hero { position: relative; border-radius: 22px; padding: 26px 30px 22px; margin-bottom: 18px; overflow: hidden;
  background: radial-gradient(1200px 300px at 0% 0%, var(--team) 0%, transparent 55%),
              linear-gradient(135deg, #141924 0%, #0D1016 100%);
  border: 1px solid #1E2433; }
.hero:after { content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
  background: repeating-linear-gradient(45deg, rgba(255,255,255,0.035) 0 12px, transparent 12px 24px);
  transform: rotate(8deg); }
.hero-kicker { color: #C9CED8; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.18em; font-weight: 600; }
.hero-title { font-size: 2.7rem; font-weight: 700; margin: 4px 0 6px; color: #fff; line-height: 1.05; }
.hero-sub { color: #AEB5C4; font-size: 0.95rem; }
.chip { display: inline-flex; align-items: center; gap: 8px; padding: 4px 12px; border-radius: 999px;
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08); font-size: 0.85rem;
  color: #E6E9EF; margin-right: 6px; }
.dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 18px; }
.kpi { background: #11141B; border: 1px solid #1E2433; border-radius: 16px; padding: 14px 16px 12px;
  position: relative; overflow: hidden; }
.kpi:before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px; background: var(--c, #3A4152); }
.kpi .l { color: #8A93A6; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.12em; font-weight: 600; }
.kpi .v { font-family: 'JetBrains Mono', monospace; font-size: 1.65rem; font-weight: 700; color: #fff; margin-top: 4px; }
.kpi .s { font-size: 0.8rem; color: #8A93A6; margin-top: 2px; }
.kpi .s.good { color: #34D399; } .kpi .s.bad { color: #F87171; }

.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #1E2433; }
.stTabs [data-baseweb="tab"] { height: 42px; padding: 0 16px; border-radius: 10px 10px 0 0;
  font-family: 'Space Grotesk'; font-weight: 500; }
.stTabs [aria-selected="true"] { background: #141924; }
.note { color: #8A93A6; font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)


def layout(fig: go.Figure, height: int, **kw) -> go.Figure:
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#C9CED8", size=12),
        margin=dict(l=10, r=10, t=30, b=10), hoverlabel=dict(bgcolor="#141924", font_color="#fff"),
        legend=dict(orientation="h", y=1.08, x=0, bgcolor="rgba(0,0,0,0)"), **kw)
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


def kpi(label: str, value: str, sub: str = "", tone: str = "", color: str = "#3A4152") -> str:
    return (f'<div class="kpi" style="--c:{color}"><div class="l">{label}</div><div class="v">{value}</div>'
            f'<div class="s {tone}">{sub}</div></div>')


# --------------------------------------------------------------------------- #
# Onbellekli hesaplar
# --------------------------------------------------------------------------- #

@st.cache_data(show_spinner="Pist yükleniyor...")
def get_track(name: str):
    return load_track(name)


@st.cache_data(show_spinner="Minimum eğrilik çizgisi hesaplanıyor...")
def get_min_curvature(name: str, width: float, margin: float):
    return minimum_curvature_line(get_track(name), width, margin)


@st.cache_data(show_spinner=False)
def get_min_time(name: str, width: float, margin: float, vehicle: Vehicle, knot_spacing: float,
                 use_drs: bool, _progress=None):
    from racing_line.min_time import minimum_time_line

    track = get_track(name)
    return minimum_time_line(track, vehicle, start=get_min_curvature(name, width, margin),
                             vehicle_width=width, safety_margin=margin,
                             knot_spacing=knot_spacing, callback=_progress,
                             drs=drs_mask(track) if use_drs else None)


@st.cache_data(show_spinner="Gerçek tur indiriliyor ve hizalanıyor...")
def get_real_lap(name: str, year: int, team: str | None):
    from racing_line.compare import map_real_lap
    from racing_line.telemetry import fetch_fastest_lap

    return map_real_lap(fetch_fastest_lap(name, year, team=team), get_track(name))


TEAMS = team_cars()
SEASONS = sorted({r["year"] for r in TEAMS}, reverse=True)


def team_record(year: int, team: str) -> dict:
    return next(r for r in TEAMS if r["year"] == year and r["team"] == team)


def season_order(year: int) -> list[dict]:
    """Sezonun takimlari, ortak pistlerdeki gercek en iyi turlarin ortalamasina gore (hizlidan yavasa)."""
    recs = [r for r in TEAMS if r["year"] == year]
    common = set.intersection(*(set(r["laps"]) for r in recs)) or set(recs[0]["laps"])
    return sorted(recs, key=lambda r: np.mean([r["laps"][t]["real"] for t in common if t in r["laps"]]))


# --------------------------------------------------------------------------- #
# Kenar cubugu
# --------------------------------------------------------------------------- #

sb = st.sidebar
sb.markdown('<div class="brand">APE<span>X</span></div><div class="tag">Yarış çizgisi laboratuvarı</div>',
            unsafe_allow_html=True)

sb.markdown('<div class="side-label">Pist</div>', unsafe_allow_html=True)
TRACKS = all_tracks()
track_name = sb.selectbox(
    "Pist", TRACKS, index=TRACKS.index("Monza 2025"), label_visibility="collapsed",
    format_func=lambda n: f"🏁 {n[:-5]} · 2025 takvimi" if is_f1_track(n) else f"{n} · klasik (TUMFTM ~2019)")
base_track = track_name[:-5] if is_f1_track(track_name) else track_name

sb.markdown('<div class="side-label">Araç</div>', unsafe_allow_html=True)
car_mode = sb.segmented_control("Araç türü", ["F1 takımları", "Genel"], default="F1 takımları",
                                label_visibility="collapsed") or "F1 takımları"
team_rec = None
if car_mode == "F1 takımları" and TEAMS:
    c1, c2 = sb.columns([1.15, 2])
    season = c1.selectbox("Sezon", SEASONS)
    team = c2.selectbox("Takım", [r["team"] for r in season_order(season)])
    team_rec = team_record(season, team)
    preset = team_vehicle(season, team)
    preset_key = f"{season}_{team}"
    team_color = team_rec["color"]
    sb.markdown(f'<span class="chip"><span class="dot" style="background:{team_color}"></span>'
                f'{" · ".join(d.split()[-1].title() for d in team_rec["drivers"])}</span>',
                unsafe_allow_html=True)
else:
    preset_key = sb.selectbox("Profil", list(VEHICLES), index=list(VEHICLES).index("f1_2025"),
                              format_func=lambda k: VEHICLES[k].name, label_visibility="collapsed")
    preset = VEHICLES[preset_key]
    season, team, team_color = 2025, None, ACCENT

with sb.expander("Araç parametreleri"):
    k = preset_key
    mu = st.slider("Lastik tutuşu μ", 0.5, 3.2, float(preset.mu), 0.01, key=f"mu_{k}",
                   help="Yağmur için düşürün")
    power = st.slider("Motor gücü [kW]", 50, 1000, int(round(preset.power / 1e3)), 5, key=f"p_{k}")
    cl_a = st.slider("Bastırma ClA [m²]", 0.0, 8.0, float(preset.cl_a), 0.01, key=f"cl_{k}")
    cd_a = st.slider("Sürükleme CdA [m²]", 0.2, 2.5, float(preset.cd_a), 0.01, key=f"cd_{k}")
    mass = st.slider("Kütle [kg]", 500, 2500, int(preset.mass), 10, key=f"m_{k}")
    drs_factor = st.slider("DRS açıkken direnç çarpanı", 0.3, 1.0, float(preset.drs_factor), 0.01,
                           key=f"drs_{k}", help="1 = DRS yok")
    traction = st.slider("Çekiş oranı", 0.2, 1.0, float(preset.traction), 0.01, key=f"tr_{k}",
                         help="Hızlanmada kullanılabilen tutuş oranı (yalnızca arka tekerlekler iter)")
    brake_ratio = st.slider("Frenleme / yanal tutuş", 0.6, 1.8, float(preset.brake_ratio), 0.01,
                            key=f"br_{k}")
vehicle = preset.with_(mu=mu, power=power * 1e3, cl_a=cl_a, cd_a=cd_a, mass=float(mass),
                       drs_factor=drs_factor, traction=traction, brake_ratio=brake_ratio)

sb.markdown('<div class="side-label">Yarış çizgisi</div>', unsafe_allow_html=True)
line_kind = sb.segmented_control(
    "Çizgi", ["Min eğrilik", "Min zaman"], default="Min eğrilik", label_visibility="collapsed",
    help="Min zaman çizgiyi doğrudan tur süresine göre optimize eder (~0.5–2 dk, önbelleğe alınır)") \
    or "Min eğrilik"

has_drs = drs_mask(get_track(track_name)) is not None
use_drs = sb.toggle("DRS bölgeleri", value=has_drs, disabled=not has_drs,
                    help="2025 sıralama turlarından çıkarılan DRS bölgeleri" if has_drs
                    else "Bu pist için DRS verisi yok")
use_drs = use_drs and has_drs and vehicle.drs_factor < 1.0

has_real = track_name in OPENF1_CIRCUITS
compare = sb.toggle("Gerçek turla karşılaştır", value=False, disabled=not has_real,
                    help=("Seçili takımın bu sezondaki en hızlı sıralama turu" if team else
                          "Seansın en hızlı sıralama turu") if has_real else "Bu pist için F1 verisi yok")
real_year = season if team else sb.selectbox("Karşılaştırma sezonu", [2025, 2024, 2023], disabled=not compare)

with sb.expander("Pist sınırları ve çözücü"):
    v_width = st.slider("Araç genişliği [m]", 1.5, 2.5, 2.0, 0.1)
    s_margin = st.slider("Güvenlik payı [m]", 0.0, 2.0, 0.5, 0.1)
    knot_spacing = st.slider("Min-zaman düğüm aralığı [m]", 5, 40, 10, 5,
                             help="10 m önerilir. Daha seyrek: daha az esnek; daha sık: daha yavaş.")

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

real = None
if compare:
    try:
        real = get_real_lap(track_name, real_year, team)
    except Exception as e:  # ag hatasi, seans yok vb.
        sb.error(f"Gerçek tur alınamadı: {e}")

# --------------------------------------------------------------------------- #
# Baslik ve kartlar
# --------------------------------------------------------------------------- #

car_label = f"{team} {season}" if team else vehicle.name
st.markdown(f"""
<div class="hero" style="--team:{team_color}40">
  <div class="hero-kicker">{track_name} · {track.length / 1000:.3f} km · {line_kind} çizgisi</div>
  <div class="hero-title">{format_lap_time(race_prof.lap_time)}</div>
  <div class="hero-sub">
    <span class="chip"><span class="dot" style="background:{team_color}"></span>{car_label}</span>
    <span class="chip">μ {vehicle.mu:.2f}</span><span class="chip">{vehicle.power / 1e3:.0f} kW</span>
    <span class="chip">ClA {vehicle.cl_a:.2f} · CdA {vehicle.cd_a:.2f}</span>
    {'<span class="chip">DRS açık</span>' if drs is not None else ''}
  </div>
</div>
""", unsafe_allow_html=True)

cards = [kpi("Orta çizgi", format_lap_time(center_prof.lap_time), "pist ortasından", color="#3A4152")]
if line_kind == "Min zaman":
    cards.append(kpi("Min eğrilik", format_lap_time(mc_prof.lap_time),
                     f"{mc_prof.lap_time - center_prof.lap_time:+.2f} s orta çizgiye", "good"))
    cards.append(kpi("Min zaman", format_lap_time(race_prof.lap_time),
                     f"{race_prof.lap_time - mc_prof.lap_time:+.2f} s min eğriliğe", "good", team_color))
else:
    cards.append(kpi("Min eğrilik", format_lap_time(race_prof.lap_time),
                     f"{race_prof.lap_time - center_prof.lap_time:+.2f} s orta çizgiye", "good", team_color))
cards.append(kpi("Azami hız", f"{race_prof.v.max() * 3.6:.0f}",
                 f"km/h · en yavaş {race_prof.v.min() * 3.6:.0f} km/h"))
if real is not None:
    lap = real.lap
    gap = race_prof.lap_time - lap.lap_time
    cards.append(kpi(f"Gerçek · {lap.driver.split()[-1].title()} {lap.year}", format_lap_time(lap.lap_time),
                     f"model {gap:+.2f} s", "good" if abs(gap) < 1 else "bad", "#FFFFFF"))
st.markdown(f'<div class="kpis">{"".join(cards)}</div>', unsafe_allow_html=True)
if real is not None and not real.alignment.ok:
    st.warning(f"Gerçek tur pist verisine iyi oturmuyor (hizalama hatası {real.alignment.rms:.1f} m). "
               "Pist düzeni 2019 sonrası değişmiş olabilir; karşılaştırma güvenilir değil.")

# --------------------------------------------------------------------------- #
# Grafikler
# --------------------------------------------------------------------------- #


def closed(a: np.ndarray) -> np.ndarray:
    return np.vstack([a, a[:1]])


def track_map() -> go.Figure:
    fig = go.Figure()
    left, right = closed(track.left_boundary), closed(track.right_boundary)

    def area(p):
        return abs(np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])) / 2

    outer, inner = (left, right) if area(left) > area(right) else (right, left)
    for ring, color in ((outer, "#1C2230"), (inner, "#0A0C10")):  # asfalt = dis halka - ic halka
        fig.add_trace(go.Scatter(x=ring[:, 0], y=ring[:, 1], fill="toself", fillcolor=color,
                                 line=dict(width=0), hoverinfo="skip", showlegend=False))
    for b in (left, right):
        fig.add_trace(go.Scatter(x=b[:, 0], y=b[:, 1], mode="lines", line=dict(color="#3A4152", width=1),
                                 hoverinfo="skip", showlegend=False))
    if drs is not None:
        p = np.where(drs[:, None], line.points, np.nan)
        fig.add_trace(go.Scatter(x=p[:, 0], y=p[:, 1], mode="lines", name="DRS",
                                 line=dict(color="rgba(52,211,153,0.35)", width=14), hoverinfo="skip"))
    if line_kind == "Min zaman":
        m = closed(mc_line.points)
        fig.add_trace(go.Scatter(x=m[:, 0], y=m[:, 1], mode="lines", name="Min eğrilik",
                                 line=dict(color="rgba(255,255,255,0.35)", width=1.2, dash="dot"),
                                 hoverinfo="skip"))
    p = line.points
    fig.add_trace(go.Scatter(
        x=p[:, 0], y=p[:, 1], mode="markers", name=line_kind,
        marker=dict(size=4, color=race_prof.v * 3.6, colorscale="Plasma",
                    colorbar=dict(title="km/h", thickness=10, outlinewidth=0)),
        customdata=np.column_stack([s_c, race_prof.v * 3.6]),
        hovertemplate="%{customdata[0]:.0f} m · %{customdata[1]:.0f} km/h<extra></extra>"))
    fig.add_trace(go.Scatter(x=[p[0, 0]], y=[p[0, 1]], mode="markers", name="Başlangıç",
                             marker=dict(symbol="square", size=11, color="#fff", line=dict(color="#000", width=2))))
    if real is not None:
        fig.add_trace(go.Scatter(x=real.xy[:, 0], y=real.xy[:, 1], mode="markers",
                                 name=f"Gerçek ({real.lap.driver.split()[-1].title()})",
                                 marker=dict(size=4, color="#fff", opacity=0.6, symbol="x"), hoverinfo="skip"))
    fig.update_yaxes(scaleanchor="x", scaleratio=1, visible=False)
    fig.update_xaxes(visible=False)
    return layout(fig, 720)


def telemetry_chart() -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.06)
    fig.add_trace(go.Scatter(x=s_c, y=center_prof.v * 3.6, name="Orta çizgi",
                             line=dict(color="#4B5366", width=1)), 1, 1)
    if line_kind == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_prof.v * 3.6, name="Min eğrilik",
                                 line=dict(color="#9AA3B5", width=1.2)), 1, 1)
    fig.add_trace(go.Scatter(x=s_c, y=race_prof.v * 3.6, name=line_kind,
                             line=dict(color=team_color, width=2.2)), 1, 1)
    if real is not None:
        o = np.argsort(real.s_car)
        fig.add_trace(go.Scatter(x=real.s_car[o], y=real.v_car[o] * 3.6, mode="markers", name="Gerçek",
                                 marker=dict(size=4, color="#fff")), 1, 1)
    if drs is not None:
        fig.add_trace(go.Scatter(x=s_c, y=np.where(drs, 0.0, np.nan) + 60, mode="lines", name="DRS açık",
                                 line=dict(color="#34D399", width=6), hoverinfo="skip"), 1, 1)
    fig.add_trace(go.Scatter(x=np.r_[s_c, s_c[::-1]], y=np.r_[track.width_right, -track.width_left[::-1]],
                             fill="toself", fillcolor="rgba(255,255,255,0.05)", line=dict(width=0),
                             name="Pist", hoverinfo="skip", showlegend=False), 2, 1)
    if line_kind == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_line.alpha, name="Min eğrilik", showlegend=False,
                                 line=dict(color="#9AA3B5", width=1.2)), 2, 1)
    fig.add_trace(go.Scatter(x=s_c, y=line.alpha, name=line_kind, showlegend=False,
                             line=dict(color=team_color, width=2)), 2, 1)
    if real is not None:
        fig.add_trace(go.Scatter(x=real.s_pos, y=real.alpha_pos, mode="markers", name="Gerçek", showlegend=False,
                                 marker=dict(size=4, color="#fff")), 2, 1)
    fig.update_yaxes(title_text="hız [km/h]", row=1, col=1)
    fig.update_yaxes(title_text="sağa kayma [m]", row=2, col=1)
    fig.update_xaxes(title_text="orta çizgi boyunca mesafe [m]", row=2, col=1)
    return layout(fig, 640, hovermode="x unified")


def teams_section() -> None:
    recs = [r for r in TEAMS if r["year"] == season]
    if not recs:
        st.info("Takım verisi yok.")
        return
    st.markdown(f"**{season}** sezonunun bütün araçları, **{track_name}**'da aynı çizgi üzerinde "
                f"({line_kind.lower()}). Parametreler her takımın o sezondaki kuru sıralama turlarına "
                "kalibre edildi. Çubuk: modelde en hızlı araca fark. ◆: gerçek sıralamada en hızlı takıma "
                "fark (bu pistin kuru seansı varsa).")
    mask = drs_mask(track) if has_drs else None
    rows = []
    for r in recs:
        vh = team_vehicle(season, r["team"])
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
                                 name="Gerçek", marker=dict(symbol="diamond", size=11, color="#fff",
                                                            line=dict(color="#000", width=1))))
    lo = min([0.0] + [g for _, g in reals]) - 0.1
    hi = max([max(times) - best] + [g for _, g in reals])
    fig.update_xaxes(title_text="en hızlıya fark [s]", range=[lo, hi * 1.4 + 0.15])
    st.plotly_chart(layout(fig, 80 + 38 * len(rows), showlegend=bool(reals)), width="stretch")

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
    fig.add_trace(go.Scatter(x=d.u, y=d.v_model * 3.6, name="Model", line=dict(color=team_color, width=1.8)), 1, 1)
    delta = d.delta
    fig.add_trace(go.Scatter(x=d.u, y=np.minimum(delta, 0), fill="tozeroy", fillcolor="rgba(255,45,85,0.25)",
                             line=dict(width=0), name="model önde", hoverinfo="skip"), 2, 1)
    fig.add_trace(go.Scatter(x=d.u, y=np.maximum(delta, 0), fill="tozeroy", fillcolor="rgba(96,165,250,0.25)",
                             line=dict(width=0), name="gerçek önde", hoverinfo="skip"), 2, 1)
    fig.add_trace(go.Scatter(x=d.u, y=delta, name="model − gerçek", line=dict(color="#E6E9EF", width=1.6)), 2, 1)
    for c in d.corners:
        fig.add_vline(x=c.apex, line=dict(color="rgba(255,255,255,0.12)", width=1, dash="dot"))
        fig.add_annotation(x=c.apex, y=1.02, yref="paper", text=f"V{c.number}", showarrow=False,
                           font=dict(size=10, color=MUTED))
    fig.update_yaxes(title_text="hız [km/h]", row=1, col=1)
    fig.update_yaxes(title_text="zaman farkı [s]", row=2, col=1)
    fig.update_xaxes(title_text="bitiş çizgisinden mesafe [m]", row=2, col=1)
    st.plotly_chart(layout(fig, 560, hovermode="x unified"), width="stretch")
    if d.corners:
        best = max(d.corners, key=lambda c: c.gain)
        worst = min(d.corners, key=lambda c: c.gain)
        c1, c2 = st.columns(2)
        c1.markdown(kpi(f"Model en çok kazanıyor · V{best.number}", f"{best.gain:+.2f} s",
                        f"{best.v_min_model * 3.6:.0f} / {best.v_min_real * 3.6:.0f} km/h (model / gerçek)",
                        "good", ACCENT), unsafe_allow_html=True)
        c2.markdown(kpi(f"Model en çok kaybediyor · V{worst.number}", f"{worst.gain:+.2f} s",
                        f"{worst.v_min_model * 3.6:.0f} / {worst.v_min_real * 3.6:.0f} km/h (model / gerçek)",
                        "bad", "#60A5FA"), unsafe_allow_html=True)
        st.dataframe(corner_table(d), width="stretch", hide_index=True)


tab_map, tab_tel, tab_teams, tab_delta, tab_about = st.tabs(
    ["Pist", "Telemetri", "Takımlar", "Zaman farkı", "Yöntem"])
with tab_map:
    st.plotly_chart(track_map(), width="stretch")
with tab_tel:
    st.plotly_chart(telemetry_chart(), width="stretch")
with tab_teams:
    teams_section()
with tab_delta:
    if real is None:
        st.info("Zaman farkı analizi için kenar çubuğunda **Gerçek turla karşılaştır**'ı açın.")
    else:
        delta_section()
with tab_about:
    st.markdown("""
**Minimum eğrilik:** Pist sınırları içinde toplam kare eğriliği en küçük çizgi (konveks QP başlangıcı +
gerçek eğrilik üzerinde Gauss-Newton).

**Minimum zaman:** Çizgi, spline düğümleriyle doğrudan tur süresine göre optimize edilir. Tur süresinin
gradyanı JAX ile kesin olarak hesaplanır; uzun düzlüklerden önceki virajlarda çıkış hızı için giriş feda edilir.

**Araç modeli:** Nokta kütle; sürtünme elipsi, arkadan çekiş sınırı, aerodinamik bastırma ve sürükleme,
motor gücü, DRS bölgelerinde direnç azalması. Hız profili ileri-geri geçiş yöntemiyle bulunur.

**Takım araçları:** Her takımın her sezondaki aracı, o sezonun kuru sıralama seanslarında takımın en hızlı
turlarının hız verisine (OpenF1) kalibre edildi. Değerler efektiftir.

**Veri:** 2025 takvimi pistleri, sıralama seansındaki bütün pilotların konumlarından üretildi (OpenF1; orta çizgi ters minimum-eğrilikle, genişlik TUMFTM ya da nominal). Klasik pistler TUMFTM racetrack-database (LGPL-3.0, ~2019). Gerçek turlar OpenF1.
Ayrıntılar: [GitHub](https://github.com/EmirhanSaral1903/race).
""")
