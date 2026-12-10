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
from racing_line.track import AVAILABLE_TRACKS, drs_mask, load_track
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
                 use_drs: bool, _progress=None):
    from racing_line.min_time import minimum_time_line

    track = get_track(name)
    return minimum_time_line(track, vehicle, start=get_min_curvature(name, width, margin),
                             vehicle_width=width, safety_margin=margin,
                             knot_spacing=knot_spacing, callback=_progress,
                             drs=drs_mask(track) if use_drs else None)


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
    mu = st.slider("Lastik tutuşu μ", 0.5, 3.2, float(preset.mu), 0.01, key=f"mu_{preset_key}",
                   help="Yağmur için düşürün (örn. F1'de ~1.2)")
    power = st.slider("Motor gücü [kW]", 50, 1000, int(preset.power / 1e3), 5, key=f"p_{preset_key}")
    cl_a = st.slider("Bastırma ClA [m²]", 0.0, 8.0, float(preset.cl_a), 0.05, key=f"cl_{preset_key}")
    cd_a = st.slider("Sürükleme CdA [m²]", 0.2, 2.5, float(preset.cd_a), 0.01, key=f"cd_{preset_key}")
    mass = st.slider("Kütle [kg]", 500, 2500, int(preset.mass), 10, key=f"m_{preset_key}")
    drs_factor = st.slider("DRS açıkken direnç çarpanı", 0.3, 1.0, float(preset.drs_factor), 0.01,
                           key=f"drs_{preset_key}", help="1 = DRS yok. 2025 kalibrasyonu ~0.76")
    traction = st.slider("Çekiş oranı", 0.2, 1.0, float(preset.traction), 0.01, key=f"tr_{preset_key}",
                         help="Hızlanmada kullanılabilen tutuş oranı (yalnızca arka tekerlekler iter). "
                              "1 = tüm tutuş. 2025 kalibrasyonu ~0.36")
    brake_ratio = st.slider("Frenleme / yanal tutuş", 0.6, 1.8, float(preset.brake_ratio), 0.01,
                            key=f"br_{preset_key}", help="Sürtünme elipsi: frenlemedeki tutuşun yanal tutuşa oranı")
vehicle = preset.with_(mu=mu, power=power * 1e3, cl_a=cl_a, cd_a=cd_a, mass=float(mass),
                       drs_factor=drs_factor, traction=traction, brake_ratio=brake_ratio)

has_drs = drs_mask(get_track(track_name)) is not None
use_drs = st.sidebar.checkbox("DRS bölgeleri (2025)", value=has_drs, disabled=not has_drs,
                              help="DRS bölgeleri 2025 sıralama turlarından çıkarıldı" if has_drs
                              else "Bu pist için DRS verisi yok")
use_drs = use_drs and has_drs and vehicle.drs_factor < 1.0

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
drs = drs_mask(track) if use_drs else None
s_c = cumulative_distance(track.center)
mc_line = get_min_curvature(track_name, v_width, s_margin)

if line_kind == "Minimum zaman":
    bar = st.progress(0.0, text="Minimum-zaman optimizasyonu...")

    def progress(i: int, t: float) -> None:
        # Adim sayisi ust siniri: 3 asama x 3 ceza x 300 iterasyon (genelde daha erken yakinsar).
        bar.progress(min(i / 2700, 1.0), text=f"Minimum-zaman optimizasyonu: adım {i}, en iyi tur {format_lap_time(t)}")

    mt = get_min_time(track_name, v_width, s_margin, vehicle, float(knot_spacing), use_drs,
                      _progress=progress)
    bar.empty()
    line, line_label = mt.line, "Min zaman"
else:
    line, line_label = mc_line, "Min eğrilik"

center_prof = speed_profile(track.center, vehicle, drs=drs)
mc_prof = speed_profile(mc_line.points, vehicle, drs=drs)
race_prof = speed_profile(line.points, vehicle, drs=drs)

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
    if drs is not None:  # DRS bolgelerini alt kenarda serit olarak goster
        y = np.where(drs, 0.0, np.nan)
        fig.add_trace(go.Scatter(x=s_c, y=y, mode="lines", name="DRS açık",
                                 line=dict(color="#2ca02c", width=6), hoverinfo="skip"))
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


def delta_section() -> None:
    from racing_line.delta import corner_table, time_delta

    d = time_delta(track, race_prof, real)
    st.markdown(f"Bitiş çizgisinden itibaren **model − gerçek** zaman farkı ({line_label} çizgisi). "
                "Eğri aşağı iniyorsa model o bölümde daha hızlı. Bölümler modelin hız minimumlarından "
                "(virajlar) ayrılır; her bölüm bir frenleme + viraj + çıkıştır.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d.u, y=d.v_real * 3.6, name="Gerçek", line=dict(color="#1f77b4", width=1.4)))
    fig.add_trace(go.Scatter(x=d.u, y=d.v_model * 3.6, name="Model", line=dict(color="#d62728", width=1.4)))
    fig.add_trace(go.Scatter(x=d.u, y=d.delta, name="model − gerçek [s]", yaxis="y2",
                             line=dict(color="#444", width=2)))
    for c in d.corners:
        fig.add_vline(x=c.apex, line=dict(color="#bbb", width=1, dash="dot"))
        fig.add_annotation(x=c.apex, y=1.0, yref="paper", text=f"V{c.number}<br>{c.gain:+.2f}s",
                           showarrow=False, font=dict(size=10, color="#d62728" if c.gain > 0 else "#1f77b4"))
    fig.update_layout(height=480, hovermode="x unified", margin=dict(l=0, r=0, t=40, b=0),
                      xaxis_title="bitiş çizgisinden mesafe [m]", yaxis=dict(title="hız [km/h]"),
                      yaxis2=dict(title="zaman farkı [s]", overlaying="y", side="right", zeroline=True),
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, use_container_width=True)
    rows = corner_table(d)
    if rows:
        best = max(d.corners, key=lambda c: c.gain)
        worst = min(d.corners, key=lambda c: c.gain)
        st.markdown(f"Model en çok **V{best.number}** bölümünde kazanıyor ({best.gain:+.2f} s), "
                    f"en çok **V{worst.number}** bölümünde kaybediyor ({worst.gain:+.2f} s).")
        st.dataframe(rows, use_container_width=True, hide_index=True)


tab_map, tab_speed, tab_delta, tab_about = st.tabs(
    ["🗺️ Harita", "📈 Hız ve çizgi", "⏱️ Zaman farkı", "ℹ️ Yöntem"])
with tab_map:
    st.plotly_chart(track_map(), use_container_width=True)
with tab_speed:
    st.subheader("Hız profili")
    st.plotly_chart(speed_chart(), use_container_width=True)
    st.subheader("Pist içindeki konum")
    st.plotly_chart(lateral_chart(), use_container_width=True)
with tab_delta:
    if real is None:
        st.info("Zaman farkı analizi için kenar çubuğunda gerçek turla karşılaştırmayı açın.")
    else:
        delta_section()
with tab_about:
    st.markdown("""
- **Minimum eğrilik:** Pist sınırları içinde toplam kare eğriliği en küçük çizgi
  (konveks QP başlangıcı + gerçek eğrilik üzerinde Gauss-Newton).
- **Minimum zaman:** Çizgi, spline düğümleriyle doğrudan tur süresine göre optimize edilir.
  Tur süresinin gradyanı JAX ile kesin olarak hesaplanır (~1 ms); farklı başlangıçlar
  aynı sonuca yakınsar. Uzun düzlüklerden önceki virajlarda çıkış hızı için giriş feda edilir.
- **Hız profili:** Nokta kütle modeli (sürtünme elipsi, arkadan çekiş sınırı, bastırma,
  sürükleme, motor gücü), ileri-geri geçiş yöntemi.
- **Gerçek veri:** OpenF1 (konum ~3.7 Hz), ICP ile pist koordinatlarına hizalama.
- **DRS:** 2025 sıralama turlarından çıkarılan bölgelerde sürükleme katsayısı çarpanla azaltılır.
- **Zaman farkı:** Model ve gerçek tur, bitiş çizgisinden aynı mesafelerde karşılaştırılır;
  fark viraj bölümlerine ayrılır.

Ayrıntılar için repodaki README'ye bakın.
""")
