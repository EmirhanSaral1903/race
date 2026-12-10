"""Faz 5: Etkilesimli web arayuzu.

Calistirma:  streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from racing_line.geometry import cumulative_distance
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import format_lap_time, speed_profile
from racing_line.telemetry import OPENF1_CIRCUITS
from racing_line.track import AVAILABLE_TRACKS, load_track
from racing_line.vehicle import VEHICLES, Vehicle

st.set_page_config(page_title="Yarış Çizgisi Optimizasyonu", page_icon="🏁", layout="wide")


# --------------------------------------------------------------------------- #
# Onbellekli hesaplar (ayni girdilerle tekrar hesaplanmaz)
# --------------------------------------------------------------------------- #

@st.cache_data(show_spinner="Pist yükleniyor...")
def get_track(name: str):
    return load_track(name)


@st.cache_data(show_spinner="Minimum eğrilik çizgisi hesaplanıyor...")
def get_min_curvature(name: str, width: float, margin: float):
    return minimum_curvature_line(get_track(name), width, margin)


@st.cache_data(show_spinner=False)
def get_min_time(name: str, width: float, margin: float, vehicle: Vehicle, knot_spacing: float,
                 _progress=None):
    from racing_line.min_time import minimum_time_line

    return minimum_time_line(get_track(name), vehicle, start=get_min_curvature(name, width, margin),
                             vehicle_width=width, safety_margin=margin,
                             knot_spacing=knot_spacing, callback=_progress)


@st.cache_data(show_spinner="Gerçek tur indiriliyor ve hizalanıyor...")
def get_real_lap(name: str, year: int):
    from racing_line.compare import map_real_lap
    from racing_line.telemetry import fetch_fastest_lap

    return map_real_lap(fetch_fastest_lap(name, year), get_track(name))


# --------------------------------------------------------------------------- #
# Kenar cubugu
# --------------------------------------------------------------------------- #

st.sidebar.title("🏁 Ayarlar")
track_name = st.sidebar.selectbox("Pist", AVAILABLE_TRACKS, index=AVAILABLE_TRACKS.index("Monza"))

preset_key = st.sidebar.selectbox(
    "Araç profili", list(VEHICLES), index=list(VEHICLES).index("f1_2025"),
    format_func=lambda k: VEHICLES[k].name)
preset = VEHICLES[preset_key]

with st.sidebar.expander("Araç parametreleri", expanded=True):
    # Anahtar profile bagli: profil degisince kaydiricilar profilin degerlerine doner.
    mu = st.slider("Lastik tutuşu μ", 0.5, 2.6, float(preset.mu), 0.01, key=f"mu_{preset_key}",
                   help="Yağmur için düşürün (örn. F1'de ~1.2)")
    power = st.slider("Motor gücü [kW]", 50, 1000, int(preset.power / 1e3), 5, key=f"p_{preset_key}")
    cl_a = st.slider("Bastırma ClA [m²]", 0.0, 8.0, float(preset.cl_a), 0.05, key=f"cl_{preset_key}")
    cd_a = st.slider("Sürükleme CdA [m²]", 0.2, 2.5, float(preset.cd_a), 0.01, key=f"cd_{preset_key}")
    mass = st.slider("Kütle [kg]", 500, 2500, int(preset.mass), 10, key=f"m_{preset_key}")
vehicle = preset.with_(mu=mu, power=power * 1e3, cl_a=cl_a, cd_a=cd_a, mass=float(mass))

line_kind = st.sidebar.radio(
    "Yarış çizgisi", ["Minimum eğrilik", "Minimum zaman"],
    help="Minimum eğrilik birkaç saniyede hesaplanır. Minimum zaman, çizgiyi doğrudan "
         "tur süresine göre optimize eder ve ~10-30 saniye sürer (sonuç önbelleğe alınır).")

with st.sidebar.expander("Pist sınırları"):
    v_width = st.slider("Araç genişliği [m]", 1.5, 2.5, 2.0, 0.1)
    s_margin = st.slider("Güvenlik payı [m]", 0.0, 2.0, 0.5, 0.1)
    knot_spacing = st.slider("Min-zaman düğüm aralığı [m]", 5, 40, 10, 5,
                             help="10 m önerilir. Daha seyrek: daha az esnek. Daha sık: modelin "
                                  "nokta ölçeğindeki eğrilik gürültüsüne duyarlılık artar.")

has_real = track_name in OPENF1_CIRCUITS
compare = st.sidebar.checkbox("Gerçek F1 sıralama turuyla karşılaştır", value=False,
                              disabled=not has_real,
                              help=None if has_real else "Bu pist için F1 verisi yok")
year = st.sidebar.selectbox("Sezon", [2025, 2024, 2023], disabled=not compare)

# --------------------------------------------------------------------------- #
# Hesap
# --------------------------------------------------------------------------- #

track = get_track(track_name)
s_c = cumulative_distance(track.center)
mc_line = get_min_curvature(track_name, v_width, s_margin)

if line_kind == "Minimum zaman":
    bar = st.progress(0.0, text="Minimum-zaman optimizasyonu...")

    def progress(i: int, t: float) -> None:
        # Adim sayisi ust siniri: 3 asama x 3 ceza x 300 iterasyon (genelde daha erken yakinsar).
        bar.progress(min(i / 2700, 1.0), text=f"Minimum-zaman optimizasyonu: adım {i}, en iyi tur {format_lap_time(t)}")

    mt = get_min_time(track_name, v_width, s_margin, vehicle, float(knot_spacing), _progress=progress)
    bar.empty()
    line, line_label = mt.line, "Min zaman"
else:
    line, line_label = mc_line, "Min eğrilik"

center_prof = speed_profile(track.center, vehicle)
mc_prof = speed_profile(mc_line.points, vehicle)
race_prof = speed_profile(line.points, vehicle)

real = None
if compare:
    try:
        real = get_real_lap(track_name, year)
    except Exception as e:  # ag hatasi, seans yok vb.
        st.sidebar.error(f"Gerçek tur alınamadı: {e}")

# --------------------------------------------------------------------------- #
# Ust bilgi
# --------------------------------------------------------------------------- #

st.title(f"{track_name}: {vehicle.name}")
st.caption(f"Pist uzunluğu {track.length / 1000:.3f} km · {track.n_points} nokta · "
           f"veri: TUMFTM racetrack-database")

cols = st.columns(4 if real is not None else 3)
cols[0].metric("Orta çizgi", format_lap_time(center_prof.lap_time))
if line_label == "Min zaman":
    cols[1].metric("Min eğrilik", format_lap_time(mc_prof.lap_time),
                   f"{mc_prof.lap_time - center_prof.lap_time:+.2f} s", delta_color="inverse")
    cols[2].metric("Min zaman", format_lap_time(race_prof.lap_time),
                   f"{race_prof.lap_time - mc_prof.lap_time:+.2f} s", delta_color="inverse")
else:
    cols[1].metric("Min eğrilik", format_lap_time(race_prof.lap_time),
                   f"{race_prof.lap_time - center_prof.lap_time:+.2f} s", delta_color="inverse")
    cols[2].metric("Azami hız", f"{race_prof.v.max() * 3.6:.0f} km/h")
if real is not None:
    lap = real.lap
    cols[3].metric(f"Gerçek: {lap.driver.split()[-1].title()} ({lap.year})",
                   format_lap_time(lap.lap_time),
                   f"model {race_prof.lap_time - lap.lap_time:+.2f} s", delta_color="off")
    if not real.alignment.ok:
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
    for b in (left, right):
        fig.add_trace(go.Scatter(x=b[:, 0], y=b[:, 1], mode="lines", line=dict(color="#9a9a9a", width=1.2),
                                 hoverinfo="skip", showlegend=False))
    c = closed(track.center)
    fig.add_trace(go.Scatter(x=c[:, 0], y=c[:, 1], mode="lines", name="Orta çizgi",
                             line=dict(color="#999", width=1, dash="dash"), hoverinfo="skip"))
    if line_label == "Min zaman":
        m = closed(mc_line.points)
        fig.add_trace(go.Scatter(x=m[:, 0], y=m[:, 1], mode="lines", name="Min eğrilik",
                                 line=dict(color="#888", width=1.5), hoverinfo="skip"))
    p = line.points
    fig.add_trace(go.Scatter(
        x=p[:, 0], y=p[:, 1], mode="markers", name=line_label,
        marker=dict(size=4, color=race_prof.v * 3.6, colorscale="Turbo",
                    colorbar=dict(title="km/h")),
        customdata=np.column_stack([s_c, race_prof.v * 3.6]),
        hovertemplate="s=%{customdata[0]:.0f} m<br>%{customdata[1]:.0f} km/h<extra></extra>"))
    if real is not None:
        fig.add_trace(go.Scatter(x=real.xy[:, 0], y=real.xy[:, 1], mode="markers",
                                 name=f"Gerçek ({real.lap.driver.split()[-1].title()})",
                                 marker=dict(size=4, color="white", opacity=0.7, symbol="x"), hoverinfo="skip"))
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    fig.update_layout(height=750, margin=dict(l=0, r=0, t=30, b=0), legend=dict(x=0, y=1),
                      title="Fareyle yakınlaştırın (örn. şikanlar)")
    return fig


def speed_chart() -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s_c, y=center_prof.v * 3.6, name="Orta çizgi",
                             line=dict(color="#bbb", width=1)))
    if line_label == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_prof.v * 3.6, name="Min eğrilik",
                                 line=dict(color="#777", width=1.2)))
    fig.add_trace(go.Scatter(x=s_c, y=race_prof.v * 3.6, name=line_label,
                             line=dict(color="#d62728", width=1.6)))
    if real is not None:
        o = np.argsort(real.s_car)
        fig.add_trace(go.Scatter(x=real.s_car[o], y=real.v_car[o] * 3.6, mode="markers",
                                 name="Gerçek", marker=dict(size=4, color="#1f77b4")))
    fig.update_layout(height=380, xaxis_title="orta çizgi boyunca mesafe [m]",
                      yaxis_title="hız [km/h]", margin=dict(l=0, r=0, t=10, b=0),
                      hovermode="x unified")
    return fig


def lateral_chart() -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.r_[s_c, s_c[::-1]],
                             y=np.r_[track.width_right, -track.width_left[::-1]],
                             fill="toself", fillcolor="rgba(150,150,150,0.25)",
                             line=dict(width=0), name="Pist", hoverinfo="skip"))
    if line_label == "Min zaman":
        fig.add_trace(go.Scatter(x=s_c, y=mc_line.alpha, name="Min eğrilik",
                                 line=dict(color="#777", width=1.2)))
    fig.add_trace(go.Scatter(x=s_c, y=line.alpha, name=line_label, line=dict(color="#d62728")))
    if real is not None:
        fig.add_trace(go.Scatter(x=real.s_pos, y=real.alpha_pos, mode="markers", name="Gerçek",
                                 marker=dict(size=5, color="#1f77b4")))
    fig.update_layout(height=300, xaxis_title="orta çizgi boyunca mesafe [m]",
                      yaxis_title="sağa kayma [m]", margin=dict(l=0, r=0, t=10, b=0))
    return fig


tab_map, tab_speed, tab_about = st.tabs(["🗺️ Harita", "📈 Hız ve çizgi", "ℹ️ Yöntem"])
with tab_map:
    st.plotly_chart(track_map(), use_container_width=True)
with tab_speed:
    st.subheader("Hız profili")
    st.plotly_chart(speed_chart(), use_container_width=True)
    st.subheader("Pist içindeki konum")
    st.plotly_chart(lateral_chart(), use_container_width=True)
with tab_about:
    st.markdown("""
- **Minimum eğrilik:** Pist sınırları içinde toplam kare eğriliği en küçük çizgi
  (konveks QP başlangıcı + gerçek eğrilik üzerinde Gauss-Newton).
- **Minimum zaman:** Çizgi, spline düğümleriyle doğrudan tur süresine göre optimize edilir.
  Tur süresinin gradyanı JAX ile kesin olarak hesaplanır (~1 ms); farklı başlangıçlar
  aynı sonuca yakınsar. Uzun düzlüklerden önceki virajlarda çıkış hızı için giriş feda edilir.
- **Hız profili:** Nokta kütle modeli (sürtünme çemberi, bastırma, sürükleme, motor gücü),
  ileri-geri geçiş yöntemi.
- **Gerçek veri:** OpenF1 (konum ~3.7 Hz), ICP ile pist koordinatlarına hizalama.

Ayrıntılar için repodaki README'ye bakın.
""")
