# race: Yarış Çizgisi Optimizasyonu

[![tests](https://github.com/EmirhanSaral1903/race/actions/workflows/tests.yml/badge.svg)](https://github.com/EmirhanSaral1903/race/actions/workflows/tests.yml)
[![Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://raceway.streamlit.app/)

**Canlı demo:** [raceway.streamlit.app](https://raceway.streamlit.app/), kurulum gerektirmeden tarayıcıda.

Gerçek pist verisinden, bir yarış aracının en hızlı turu atmak için izlemesi gereken çizgiyi (**racing line**), bu çizgideki hız profilini ve tur süresini hesaplayan bir Python projesi.

![Monza F1 hız profili](docs/images/Monza_f1_speed.png)

## Yol haritası

| Faz | İçerik | Durum |
|-----|--------|-------|
| 1 | Pist verisini indirme, yükleme, yeniden örnekleme, çizim | ✅ |
| 2 | Minimum eğrilik yarış çizgisi | ✅ |
| 3 | Araç modeli ile hız profili ve tur süresi | ✅ |
| 4 | Gerçek F1 telemetrisiyle (OpenF1) karşılaştırma ve araç kalibrasyonu | ✅ |
| 5 | Minimum-zaman optimizasyonu ve web arayüzü | ✅ |
| + | DRS, çekiş sınırı, zaman farkı analizi, 30 takım-sezon aracı, 24 takvim pisti, hayalet tur, rakım | ✅ |

## Kurulum

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Web arayüzü

Yayındaki sürüm: **[raceway.streamlit.app](https://raceway.streamlit.app/)**. Yerelde çalıştırmak için:

```powershell
streamlit run app.py
```

Tarayıcıda `http://localhost:8501` açılır (**APEX** arayüzü). Bütün seçimler üstteki tek satırlık çubukta: pist, sezon, takım, çizgi türü ve gerçek tur karşılaştırması. Araç parametreleri, DRS ve çözücü ayarları **Ayarlar** penceresinde. Altta solda pist haritası, sağda tur süresi kartı yer alır; telefonda bunlar alt alta dizilir:

- **Araç seçimi:** 2023–2025 sezonlarının bütün F1 takımları (aşağıda "Takım araçları") veya genel profiller. Bütün parametreler kaydırıcılarla değiştirilebilir (örneğin yağmur için μ'yü düşürmek).
- **Pist seçimi:** 2025 takviminin 24 pisti (gerçek konum verisinden üretildi, aşağıda) ve TUMFTM klasikleri.
- **Pist:** DRS bölgeleri işaretli, hıza göre renklenmiş yarış çizgisi; yakınlaştırılabilir.
- **Hayalet tur:** model aracı ile gerçek pilot (ya da orta çizgiden giden araç) aynı anda koşar. Üstte süre ve aradaki fark kare kare güncellenir, 1× ya da 5× hızda oynatılabilir.
- **Telemetri:** hız profili ve pist içindeki konum, gerçek turla üst üste.
- **Takımlar:** seçili sezonun bütün araçları aynı pistte; modelin ve gerçek sıralamanın en hızlıya farkı.
- **Zaman farkı:** modelin gerçek turdan nerede kazanıp kaybettiği, viraj viraj.

Hesaplar önbelleğe alınır, yani aynı ayarlar ikinci kez hesaplanmaz. 2025 pistlerinin varsayılan minimum-eğrilik çizgileri depoda hazır gelir ([default_lines.py](racing_line/default_lines.py)), bu yüzden bu pistler ilk açılışta beklemez.

## Komut satırı

```powershell
python -m racing_line --track "Monaco 2025" --vehicle f1_2025

# Minimum-zaman çizgisi (~10-30 s)
python -m racing_line --track Silverstone --vehicle f1_2025 --line time

# Gerçek 2025 sıralama turuyla karşılaştır ve aracı kalibre et (internet gerekir)
python -m racing_line --track Monza --vehicle f1_2025 --compare

# Bir takımın belirli bir sezondaki aracı; karşılaştırma o takımın kendi turuyla
python -m racing_line --track Suzuka --team Ferrari --season 2024 --compare
```

Pist verisi ilk çalıştırmada `data/tracks/` klasörüne indirilir. Grafikler `outputs/` klasörüne yazılır: pist haritası, yarış çizgisi ve hız profili (`<pist>_<araç>_speed.png`).

| Parametre | Varsayılan | Açıklama |
|-----------|-----------|----------|
| `--track` | `Monza 2025` | Pist adı (aşağıdaki listeden) |
| `--vehicle` | `f1` | Araç profili: `f1`, `f1_2025` (gerçek veriye kalibre), `gt3`, `road` |
| `--team`, `--season` | — | Takım aracı (örn. `--team McLaren --season 2025`); `--vehicle` yerine |
| `--mu` | profilden | Lastik sürtünme katsayısı (örn. yağmur için düşürün) |
| `--power` | profilden | Motor gücü [kW] |
| `--mass` | profilden | Araç kütlesi [kg] |
| `--step` | `3.0` | Noktalar arası mesafe [m] |
| `--vehicle-width` | `2.0` | Araç genişliği [m] |
| `--safety-margin` | `0.5` | Pist kenarından her iki yanda bırakılan pay [m] |
| `--line` | `curvature` | `curvature`: minimum eğrilik (birkaç saniye); `time`: minimum tur süresi (~10–30 s) |
| `--knot-spacing` | `10` | Minimum-zaman için en ince spline düğüm aralığı [m] |
| `--starts` | `1` | Minimum-zaman için başlangıç sayısı (en iyisi seçilir) |
| `--compare` | kapalı | Seansın en hızlı turunu OpenF1'den indirip modelle karşılaştırır |
| `--year` | `2025` | Karşılaştırma sezonu |
| `--no-drs` | kapalı | DRS bölgelerini yok say (varsayılan: 2025 DRS bölgeleri, veri olan pistlerde) |
| `--no-altitude` | kapalı | Rakımı yok say (varsayılan: hava yoğunluğu pist rakımından) |
| `--out` | `outputs` | Çıktı klasörü |

**2025 takvimi** (adın sonunda ` 2025`): Melbourne, Shanghai, Suzuka, Sakhir, Jeddah, Miami, Imola, Monaco, Catalunya, Montreal, Spielberg, Silverstone, Spa, Budapest, Zandvoort, Monza, Baku, Singapore, Austin, MexicoCity, SaoPaulo, LasVegas, Lusail, YasMarina

**TUMFTM klasikleri (~2019):** Austin, BrandsHatch, Budapest, Catalunya, Hockenheim, IMS, Melbourne, MexicoCity, Montreal, Monza, MoscowRaceway, Norisring, Nuerburgring, Oschersleben, Sakhir, SaoPaulo, Sepang, Shanghai, Silverstone, Sochi, Spa, Spielberg, Suzuka, YasMarina, Zandvoort

Kod içinden kullanım:

```python
from racing_line import load_track, minimum_curvature_line
from racing_line.speed import format_lap_time, speed_profile
from racing_line.vehicle import VEHICLES

track = load_track("Spa")
line = minimum_curvature_line(track, vehicle_width=2.0, safety_margin=0.5)

f1 = VEHICLES["f1"]
wet = f1.with_(mu=1.1)  # yağmur senaryosu
for car in (f1, wet):
    print(car.mu, format_lap_time(speed_profile(line.points, car).lap_time))
```

## Yöntem

### Faz 1: Pist verisi

Veri [TUMFTM racetrack-database](https://github.com/TUMFTM/racetrack-database) deposundan alınır (LGPL-3.0). Her satır orta çizgi üzerinde bir noktadır: `x, y, sağ genişlik, sol genişlik`. Ham ölçüm verisi gürültülü olduğu için orta çizgi periyodik kübik spline ile hafifçe yumuşatılır ve eşit aralıklarla (varsayılan 3 m) yeniden örneklenir.

### Faz 2: Minimum eğrilik çizgisi

Yarış çizgisinin her noktası, orta çizgi noktasının normal yönünde kaydırılmış halidir:

$$p_i = c_i + \alpha_i\, n_i, \qquad -(w^{sol}_i - m) \le \alpha_i \le w^{sağ}_i - m$$

Burada $m$ araç yarı genişliği ile güvenlik payının toplamıdır. Hedef, toplam kare eğriliği en küçük yapmaktır:

$$\min_\alpha \; \sum_i \kappa_i(\alpha)^2 \, \Delta s_i$$

Bir virajda çıkılabilecek en yüksek hız $v = \sqrt{\mu g / \kappa}$ olduğundan, eğriliği azaltmak viraj hızını artırır. Bu yöntem minimum tur süresine iyi ve hızlı bir yaklaşımdır.

Çözüm iki aşamada yapılır:

1. **Konveks başlangıç:** Eğrilik, ikinci fark $p_{i+1} - 2p_i + p_{i-1}$ ile yaklaşıklanır. Bu ifade $\alpha$'ya göre doğrusal olduğu için problem kutu kısıtlı bir QP'ye dönüşür ve [OSQP](https://osqp.org) ile global optimumu bulunur. Ancak bu yaklaşım aslında $\kappa\,\Delta s^2$'yi ölçer ve çizgiyi virajın içine fazla çeker. Örneğin sabit genişlikli bir çemberde çizgiyi iç kenara yapıştırır, oysa doğru cevap dış kenardır.
2. **Gauss-Newton iyileştirmesi:** Gerçek geometrik eğrilik (komşu üç noktadan geçen çember) $\alpha$ etrafında doğrusallaştırılır. Her adım yine seyrek bir QP'dir. Adımlar bir güven bölgesiyle sınırlanır ve maliyet azalmadıkça küçültülür.

Sonuçlar (varsayılan parametrelerle):

| Pist | ∫κ² ds orta çizgi | ∫κ² ds yarış çizgisi | En dar yarıçap orta → yarış |
|------|------|------|------|
| Monza | 0.361 | 0.194 (−46%) | 11.0 m → 20.7 m |
| Spa | 0.604 | 0.424 (−30%) | 11.9 m → 20.2 m |
| Suzuka | 0.485 | 0.364 (−25%) | 11.9 m → 20.6 m |

Doğrulama: Monza'da bağımsız bir L-BFGS-B çözücüsü, bulunan çözümü yalnızca %0.1 iyileştirebiliyor. Bu da Gauss-Newton sonucunun yerel optimumda olduğunu gösteriyor.

**Sınırlamalar:**
- Minimum eğrilik, minimum tur süresi demek değildir. Çizgi aracın hızlanma/frenleme özelliklerini bilmez; örneğin bir virajdan erken çıkış için daha keskin girmek gerekebilir (Faz 5: minimum-zaman optimizasyonu).
- Problem gerçek eğrilikte konveks değildir. Bulunan çözüm, konveks başlangıç noktasına yakın bir yerel optimumdur.

![Monza minimum eğrilik yarış çizgisi](docs/images/Monza_racing_line.png)

### Faz 3: Hız profili ve tur süresi

Araç bir **nokta kütle** olarak modellenir ([vehicle.py](racing_line/vehicle.py)):

- **Sürtünme elipsi:** $(a_x / (b\,G))^2 + (a_y / G)^2 \le 1$, $G = \mu \, (g + F_{down}/m)$. Viraj yaparken kullanılan tutuş, frenleme/hızlanma için kalan tutuşu azaltır. $b$ (`brake_ratio`) frenlemedeki tutuşun yanal tutuşa oranıdır.
- **Çekiş sınırı:** Hızlanmada yalnızca arka tekerlekler iter; kullanılabilen boylamsal tutuş `traction` oranıyla sınırlıdır.
- **Aerodinamik bastırma:** $F_{down} = \tfrac12 \rho C_L A v^2$. Hız arttıkça tutuş artar; F1 aracı bu yüzden hızlı virajlarda neredeyse hiç yavaşlamaz.
- **Hava direnci:** $F_{drag} = \tfrac12 \rho C_D A v^2$. Son hızı sınırlar, frenlemeye yardım eder.
- **Motor gücü:** İtiş kuvveti en fazla $P/v$.
- **DRS:** Belirlenen bölgelerde CdA, `drs_factor` ile çarpılır (aşağıda "DRS etkisi").

Hız profili üç adımda hesaplanır ([speed.py](racing_line/speed.py)):

1. **Viraj limiti:** Her noktada $v^2 \kappa \le \mu (g + k v^2)$ koşulundan azami hız çıkarılır.
2. **İleri geçiş:** Başlangıçtan itibaren, motorun ve kalan tutuşun izin verdiği kadar hızlanılır.
3. **Geri geçiş:** Sondan başa doğru, her virajın limitine zamanında yavaşlamak için frenleme noktaları bulunur.

Pist kapalı bir döngü olduğu için geçişler, viraj limitinin en düşük olduğu noktadan başlatılır.

| Pist | Araç | Orta çizgi | Yarış çizgisi | Kazanç |
|------|------|-----------|---------------|--------|
| Monza | F1 | 1:26.618 | **1:20.175** | 6.4 s |
| Monza | GT3 | 1:50.738 | **1:43.909** | 6.8 s |
| Monza | Yol aracı | 2:26.193 | **2:17.350** | 8.8 s |
| Spa | F1 | 1:54.921 | **1:46.804** | 8.1 s |
| Spa | GT3 | 2:27.495 | **2:19.007** | 8.5 s |
| Suzuka | F1 | 1:38.188 | **1:30.684** | 7.5 s |
| Suzuka | GT3 | 2:05.483 | **1:57.718** | 7.8 s |

Basit bir modele rağmen F1 süreleri, gerçek sıralama turlarının (yaklaşık olarak Monza ~1:19, Spa ~1:44–1:46, Suzuka ~1:28–1:29) birkaç saniye yakınında. Bu tablodaki `f1`, `gt3` ve `road` profilleri yaklaşık değerlerdir (deniz seviyesi hava yoğunluğuyla); gerçek veriye kalibre edilmiş araçlar Faz 4'te. Nokta aralığı 3 m'den 1.5 m'ye düşürüldüğünde Monza tur süresi yalnızca 0.028 s değişiyor.

**Eğrilik tabanı:** Hız modelinde eğrilik komşu noktalardan değil, her iki yanda ~9 m ötedeki noktalardan geçen çemberle hesaplanır (`CURVATURE_BASELINE`). 3 m aralıklı komşu noktalarla 2 cm'lik bir kıvrım bile ~0.004 1/m eğrilik gürültüsü yaratıyordu; bu, F1 aracının aerodinamik eşiği (~0.006 1/m) mertebesinde. Gerçek bir çemberde sonuç tabandan bağımsız olduğu için viraj yarıçapları değişmez; yalnızca fiziksel olmayan santimetrik dalgalanmalar bastırılır. Minimum-zaman optimizasyonunun bu gürültüyü istismar etmesini de engeller (Faz 5).

**Sınırlamalar:** Ağırlık transferi, lastik yük hassasiyeti, vites geçişleri, pist eğimi ve banking yok sayılır. Çekiş sınırı sabit bir oran olarak modellenir; gerçekte ağırlık transferiyle değişir.

### Faz 4: Gerçek telemetriyle karşılaştırma

![Monza 2025 karşılaştırması](docs/images/Monza_2025_compare.png)

**Veri:** [OpenF1](https://openf1.org) API'sinden seansın en hızlı turunun konum (x, y) ve araç verisi (hız, gaz, fren, vites) alınır ([telemetry.py](racing_line/telemetry.py)). Örnekleme ~3.7 Hz'dir; 340 km/h'de iki örnek arası ~25 m. FastF1 başlangıçta düşünülmüştü, ancak kullandığı F1 zamanlama arşivi artık F1 hesabı istiyor (HTTP 401). OpenF1 geçmiş veriyi hesapsız sunuyor. Yanıtlar `data/openf1/` altında önbelleğe alınır.

**Hizalama:** OpenF1 koordinatları desimetre cinsinden ve farklı bir eksen takımındadır. Gerçek tur, sabit ölçekte (0.1) döndürme + öteleme (gerekirse yansıma) ile ICP kullanılarak pist orta çizgisine oturtulur. Birden çok başlangıç açısı denenir. Ölçek serbest bırakıldığında ICP bazı pistlerde bütün noktaları tek bir yere büzüp sahte bir "sıfır hata" çözümüne kaçıyordu; ölçek bu yüzden sabittir.

| Pist | Hizalama RMS | Durum |
|------|------|------|
| Suzuka, Monza, Budapest, Spa, Austin, Silverstone | 1.7 – 3.8 m | ✅ |
| Melbourne, Catalunya, Yas Marina | 5.6 – 8.4 m | ⚠️ Düzen değişmiş (TUMFTM verisi ~2019) |

Kötü uyum (RMS > 4 m ya da kapsama < %95) otomatik olarak uyarı verir.

**Kalibrasyon** ([compare.py](racing_line/compare.py)): Araç parametreleri $(\mu, C_LA, C_DA, P)$, gerçek hız verisine en küçük karelerle uydurulur.

Araç ve çizgi birbirine bağlıdır: hangi çizgi üzerinde kalibre edildiği, bulunan tutuşu doğrudan etkiler. İlk sürümde `f1_2025` minimum eğrilik çizgisi üzerinde kalibre edilmişti; minimum-zaman çizgisi o araçla gerçek pole'lardan ~3 s hızlı çıkıyordu. Artık **ortak kalibrasyon** yapılıyor (`calibrate_with_min_time(..., drs=True, extra=("brake_ratio", "traction"))`): Monza, Spa ve Suzuka için (1) mevcut araçla ve gerçek turun DRS bölgeleriyle minimum-zaman çizgisi bulunur, (2) yedi parametre (μ, ClA, CdA, P, DRS çarpanı, frenleme oranı, çekiş) o çizgiler üzerinde yeniden uydurulur. Yeni parametreler eskileriyle yarı yarıya karıştırılarak (sönüm) bu sekiz kez tekrarlanır.

| Yineleme | μ | ClA | CdA | P [kW] | DRS | Fren | Çekiş | Monza / Spa / Suzuka | Hız RMSE |
|------|------|------|------|------|------|------|------|------|------|
| 1 | 2.69 | 2.10 | 1.54 | 654 | 0.77 | 0.93 | 0.39 | 78.16 / 101.39 / 85.48 s | 12.0 km/h |
| 2 | 2.54 | 2.38 | 1.52 | 640 | 0.76 | 1.00 | 0.38 | 77.72 / 100.89 / 84.81 s | 11.6 km/h |
| 4 | 2.46 | 2.50 | 1.51 | 633 | 0.76 | 1.05 | 0.37 | 78.01 / 101.35 / 85.30 s | 11.7 km/h |
| 8 | 2.42 | 2.60 | 1.50 | 627 | 0.76 | 1.06 | 0.36 | 78.16 / 101.58 / 85.50 s | 11.7 km/h |
| → `f1_2025` | **2.43** | **2.58** | **1.50** | **630** | **0.76** | **1.06** | **0.36** | | |

Çekiş sınırını eklemek modeli belirgin şekilde iyileştirdi:

- **Hız hatası** 14.6'dan 11.7 km/h'ye düştü (sabit çizgilerde, yalnız DRS'li modelle 14.8 → çekişli 12.0).
- **Çekiş ~0.36:** Hızlanmada tutuşun yalnızca ~%36'sı kullanılabiliyor. Eski model dört tekerleğin tutuşunu kullandığı için yavaş virajlardan çıkışta haksız kazanıyordu. Frenleme oranı ~1, yani frenlemede ayrı bir düzeltme gerekmedi.
- **Parametreler daha fiziksel:** Motor gücü 446'dan 630 kW'a çıktı (gerçek ~750 kW). Eskiden düşük güç, eksik çekiş sınırını telafi ediyordu.
- **Kararlılık:** Önceki sürümde μ/ClA iki çözüm arasında gidip geliyordu; artık tek yönde, yavaşlayarak ilerliyor (8 yinelemede 2.54 → 2.42). Tam yakınsamadığı için son iki yinelemenin ortalaması alındı.

Sonuçlar (2025 sıralama, pole turları; hepsi [scripts/reproduce.py](scripts/reproduce.py) ile üretildi, tam çıktı [docs/results.md](docs/results.md)):

| Pist | Rol | Gerçek pole | Min eğrilik çizgisi | Min zaman çizgisi | Hız RMSE (min zaman) |
|------|------|------|------|------|------|
| Monza | kalibrasyon | 1:18.792 | +1.29 s | **−0.65 s** | 14.1 km/h |
| Spa | kalibrasyon | 1:40.562 | +3.74 s | **+1.01 s** | 8.9 km/h |
| Suzuka | kalibrasyon | 1:26.983 | +1.38 s | **−1.54 s** | 11.4 km/h |
| Silverstone | test | 1:24.892 | +1.34 s | **−1.34 s** | 10.6 km/h |
| Budapest | test | 1:14.890 | +2.51 s | **+0.00 s** | 10.8 km/h |
| Austin | test | 1:32.510 | +1.47 s | **−1.53 s** | 12.0 km/h |

Kalibrasyonda **hiç kullanılmamış** üç pistte çekişli model belirgin şekilde daha iyi:

| Test pisti | Önceki (yalnız DRS) | Çekişli model | Hız RMSE önce → sonra |
|------|------|------|------|
| Silverstone | −1.93 s | **−1.34 s** | 16.0 → 10.6 km/h |
| Budapest | −1.08 s | **+0.00 s** | 16.5 → 10.8 km/h |
| Austin | −3.21 s | **−1.53 s** | 19.1 → 12.0 km/h |

Gerçek pole turu hâlâ iki modelin arasında: minimum eğrilik çizgisi 1.3–2.5 s yavaş, minimum-zaman çizgisi 0–1.5 s hızlı. Model çizgisi optimal, gerçek pilot ise sınırda biraz pay bırakıyor ve nokta kütle modelinin bilmediği kısıtlarla (ağırlık transferi, lastik sıcaklığı) sürüyor.

**Bulgular:**
- Gerçek pilotların çizgisi, minimum eğrilik çizgisini pistin büyük kısmında birkaç metre içinde takip ediyor (yukarıdaki görselde alttaki panel). Şikanlarda dışarıdan girip apekse değme deseni neredeyse aynı.
- Tur süresi iyi tahmin edilse de nokta nokta hız hatası (RMSE) 9–14 km/h (min-zaman çizgisinde) civarında kalıyor. Zaman ve konum eşlemesi kontrol edildi ve doğru; fark modelin yapısından geliyor:
  - Gerçek araç hızlı virajlarda modelden hızlı (bkz. "Zaman farkı analizi").
  - Gerçek çizgi bazı virajlarda farklı (örneğin Parabolica öncesi sola daha erken geçiş).
  - Nokta kütle modelinde ağırlık transferi yok.
- Kalibre parametreler fiziksel değil **efektif** değerlerdir. Model eksik etkileri bu parametrelerle telafi eder; örneğin bulunan güç (~630 kW), gerçek ~750 kW'ın altında.

### Faz 5: Minimum-zaman çizgisi

![Monza minimum zaman ve minimum eğrilik](docs/images/Monza_f1_2025_mintime.png)

Minimum eğrilik çizgisi aracı tanımaz. Uzun bir düzlüğe çıkan virajda girişi biraz sıkıp daha erken ve hızlı çıkmanın değerli olduğunu göremez. [min_time.py](racing_line/min_time.py) çizgiyi doğrudan **tur süresine** göre optimize eder:

$$\alpha = \alpha_{\text{ref}} + B\,c, \qquad \min_c \; T(\alpha) + w \sum \text{(sınır ihlali)}^2$$

- $\alpha_{\text{ref}}$: başlangıç çizgisi (minimum eğrilik). $B$: periyodik kübik spline tabanı; çizgi her zaman pürüzsüz kalır.
- $T$: Faz 3'teki hız profilinin tur süresi. **Gradyanı JAX ile kesin olarak** ve tek bir geri geçişle hesaplanır ([speed_jax.py](racing_line/speed_jax.py)): değer ve gradyan birlikte ~1 ms. NumPy sürümüyle fark < 1e-5 s; gradyan sonlu farkla doğrulandı.
- Kabadan inceye: 40 m → 20 m → 10 m düğüm aralığı. Her aşamada ceza katsayısı $w$ = 1 → 100 → 10⁴ artırılır; sınır ihlali sonda milimetre düzeyine iner.
- Çözücü L-BFGS-B. İsteğe bağlı çok başlangıç (`--starts`): pürüzsüz bozulmuş başlangıçlardan en iyisi seçilir.

Sonuçlar (`f1_2025` aracı, DRS ve çekiş sınırı dahil, 10 m düğüm, 3 başlangıç):

| Pist | Min eğrilik | Min zaman | Kazanç | 3 başlangıcın yayılımı | Süre |
|------|------|------|------|------|------|
| Monza | 1:20.084 | 1:18.142 | 1.94 s | < 0.01 s | ~30–100 s |
| Spa | 1:44.305 | 1:41.572 | 2.73 s | 0.04 s | ~2 dk |
| Suzuka | 1:28.366 | 1:25.446 | 2.92 s | < 0.01 s | ~1.5 dk |
| Silverstone | 1:26.234 | 1:23.556 | 2.68 s | < 0.01 s | ~30 s |

Kazanç beklenen yerlerden geliyor: uzun düzlüklerden önceki virajlar (Monza'da Lesmo, Ascari, Parabolica). Parabolica'da çizgi viraja girmeden dışa açılıyor ve virajın büyük kısmını sabit yarıçapla dönüyor. Silverstone'da Maggotts/Becketts frene basmadan geçiliyor.

**Gerçek pilotla karşılaştırma:** Dört pistin ikisinde minimum-zaman çizgisi gerçek pole turunun çizgisine yaklaşıyor. Gerçek konumların çizgiye ortalama yanal uzaklığı şöyle değişiyor: Suzuka 2.60 → 2.09 m, Silverstone 2.13 → 1.90 m; Spa'da değişmiyor (1.67 → 1.68 m), Monza'da 1.18 → 1.49 m. Nokta nokta hız hatası da her pistte azalıyor (örneğin Spa 13.6 → 8.9 km/h, Silverstone 17.3 → 10.6 km/h): gerçek pilot, minimum eğrilik çizgisinden çok minimum-zaman çizgisine benzer sürüyor.

#### Sağlamlaştırma: bulunan hatalar

İlk sürüm (sonlu fark gradyanı) yavaştı (pist başına 1.5–3 dk) ve sonucu başlangıca aşırı bağlıydı: OSQP toleransındaki küçük bir değişiklik Suzuka'daki kazancı 0.65 s'den 0 s'ye düşürdü. İncelemede üç sorun bulundu:

1. **Kırpma kırıkları:** Çizgi her aşama sonunda ve başlangıçta pist sınırlarına kırpılıyordu (`np.clip`). Kırpma, çizginin kenara değdiği yerlerde kırık oluşturur. Pürüzsüz spline düzeltmesi bir kırığı asla silemez, bu yüzden kırık sonraki aşamalara taşınıp optimizasyonu kötü yerel minimumlara kilitliyordu. Monza'da 0.3 m'lik bir bozulma sonucu 76.3 s'den 79.5 s'ye çıkarıyordu. Artık ara adımlarda hiç kırpma yapılmıyor; sınırlar yalnızca artan cezayla sağlanıyor.
2. **Sonlu fark gradyanı:** ~190 değişken için her adımda ~190 hız profili hesaplamak gerekiyordu. JAX ile kesin gradyan bunu ~1000 kat hızlandırdı. Bu hız, daha sık düğümlere ve çok başlangıca izin veriyor.
3. **Ölçekten bağımsız olmayan bozulma:** Çok başlangıç için kullanılan rastgele bozulmanın dalga boyu pist uzunluğuna bağlıydı; kısa pistlerde zikzak üretiyordu. Artık en kısa dalga boyu 150 m.

Düzeltmelerden sonra pürüzsüz bozulmuş başlangıçlar (1.8 m'ye kadar) Monza'da 76.26–76.31 s aralığına yakınsıyor (15 m düğümle ölçüldü).

**Düğüm aralığı neden 10 m:** Eğrilik eskiden 3 m aralıklı komşu noktalardan hesaplanıyordu ve daha sık düğüm bu gürültüyü istismar etmeye başlıyordu (2 cm'lik kıvrım → ~0.004 1/m, aerodinamik eşik ~0.006). O modelle kazanç bir de ±9 m'lik geniş tabanla ölçüldü:

| Düğüm aralığı | Model kazancı | ±9 m tabanla kazanç | Fark |
|------|------|------|------|
| 15 m | 2.87 s | 2.81 s | 0.06 s |
| **10 m** | **3.29 s** | **3.16 s** | 0.13 s |
| 7.5 m | 3.18 s | 3.03 s | 0.15 s |
| 5 m | 3.09 s | 2.92 s | 0.17 s |

10 m, gürültüden bağımsız (±9 m tabanlı) kazancı en yükseğe çıkarıyor. Bu ölçümden sonra hız modelinin kendisi ±9 m tabana geçirildi (Faz 3, "Eğrilik tabanı"); böylece optimizasyon artık bu gürültüyü hiç göremiyor.

**Sınırlamalar:** Amaç fonksiyonu konveks değil ve her yerde türevli değil. Farklı başlangıçlar aynı sonuca yakınsasa da bu bir yerel optimumdur. Tam bir optimal kontrol çözümü (örneğin CasADi ile araç dinamiğiyle birlikte) hâlâ daha kesin olurdu.

### DRS etkisi

Sıralamada DRS bölgelerinde arka kanat açılır ve hava direnci düşer. Tek bir CdA kullanan model bunu ortalar: DRS düzlüklerinde fazla, diğer yerlerde az direnç.

- **Veri:** OpenF1 araç verisindeki `drs` alanı (10/12/14 = açık) ile DRS bölgeleri 2025 pole turlarından çıkarılır ve pist uzunluğunun kesri olarak [drs_data.py](racing_line/drs_data.py) içinde saklanır ([scripts/make_drs_zones.py](scripts/make_drs_zones.py)). Hizalaması iyi olan 10 pistte veri var; internet gerekmez.
- **Model:** `Vehicle.drs_factor`, DRS açıkken CdA çarpanıdır. Hız profili (NumPy ve JAX) bu bölgelerde direnci çarpanla azaltır. Minimum-zaman optimizasyonu da DRS'i görür. `f1_2025` profilinde çarpan 0.76 (ortak kalibrasyon). Komut satırında `--no-drs`, web arayüzünde "DRS bölgeleri" anahtarı ve çarpan kaydırıcısı ile kapatılabilir.

Pist başına ayrı uydurma (CdA ve DRS çarpanı birlikte; μ, ClA, P sabit), kaynak [scripts/drs.py](scripts/drs.py), çıktı [docs/drs.md](docs/drs.md):

| Pist | DRS açık mesafe | DRS çarpanı | Hız RMSE, DRS bölgesinde | DRS'in tur kazancı |
|------|------|------|------|------|
| Monza | %27 | 0.81 | 21.4 → 4.4 km/h | 0.47 s |
| Spa | %16 | 0.77 | 12.2 → 9.1 km/h | 0.42 s |
| Suzuka | %12 | 0.63 | 9.7 → 3.7 km/h | 0.61 s |
| Silverstone | %22 | 0.76 | 10.4 → 5.1 km/h | 0.52 s |
| Budapest | %23 | 0.52 | 9.6 → 5.2 km/h | 0.93 s |
| Austin | %24 | 0.59 | 10.1 → 6.0 km/h | 1.08 s |

DRS bölgelerindeki hız hatası belirgin şekilde azalıyor; Monza'da düzlüklerdeki sistematik hata neredeyse tamamen kayboluyor. Direnç azalması ortalama ~%32, tur kazancı 0.4–1.1 s. Pist başına çarpan değişiyor, çünkü her pistte ayrı uydurulan CdA modelin diğer eksiklerini de telafi ediyor (yüksek bastırmalı Budapest'te kapalı CdA yüksek, çarpan düşük). Üç pistin ortak kalibrasyonunda ise çarpan kararlı (yinelemelerde 0.76–0.77).

### Zaman farkı analizi

![Monza zaman farkı](docs/images/Monza_2025_delta.png)

[delta.py](racing_line/delta.py) model turunu gerçek turla bitiş çizgisinden itibaren aynı mesafelerde karşılaştırır: $\Delta(u) = t_{model}(u) - t_{gerçek}(u)$ (negatif: model önde).

- Gerçek zaman, hız verisinin mesafeye göre integraliyle bulunur ve resmi tur süresine ölçeklenir. Konum örnekleri ~3.7 Hz ve metrelerce gürültülü olduğu için zamanı doğrudan konumdan okumak testere dişi gibi bir eğri veriyordu.
- Pist, modelin hız minimumlarından (virajlar) bölümlere ayrılır. Bölüm sınırları iki viraj arasındaki en hızlı noktalardır; 150 m'den yakın minimumlar (şikanlar) tek viraj sayılır. Her bölümde $\Delta$'nın değişimi o virajda kazanılan/kaybedilen süredir; bölümlerin toplamı tur farkına eşittir.
- Komut satırında `--compare` tabloyu ve grafiği üretir; web arayüzünde "Zaman farkı" sekmesi.

Modelin (min-zaman çizgisi, `f1_2025`) en çok kazandığı ve kaybettiği bölüm; parantezde viraj minimum hızı, model / gerçek:

| Pist | En çok kazandığı | En çok kaybettiği |
|------|------|------|
| Monza | Roggia (2146 m): +0.96 s (154 / 113 km/h) | Lesmo 2 bölümü (2838 m): −0.22 s (187 / 190 km/h) |
| Spa | 6773 m: +0.57 s (86 / 75 km/h) | 2434 m: −0.69 s (154 / 174 km/h) |
| Suzuka | 3962 m: +0.58 s (189 / 186 km/h) | 832 m: −0.24 s (165 / 178 km/h) |
| Silverstone | 5486 m: +0.85 s (131 / 106 km/h) | 1992 m: −0.29 s (169 / 180 km/h) |
| Budapest | 612 m: +0.27 s (102 / 98 km/h) | 1828 m: −0.37 s (210 / 249 km/h) |
| Austin | 2536 m: +0.56 s (89 / 81 km/h) | 5030 m: −0.02 s (220 / 218 km/h) |

Mesafeler bitiş çizgisinden, apeks konumudur (tam tablo [docs/results.md](docs/results.md)).

**Bulgu:** Çekiş sınırı eklenmeden önce desen her pistte aynıydı: model yavaş virajlardan çıkışta saniyeler kazanıyor, hızlı virajlarda kaybediyordu. Yavaş viraj çıkışlarındaki haksız kazanç çekiş sınırıyla büyük ölçüde kayboldu (örneğin Suzuka ve Austin'de en çok kazanılan bölümün kazancı 0.8'den ~0.6 s'ye indi). Kalan iki sistematik fark:

- **Hızlı virajlar:** Gerçek araç bazı hızlı virajları hâlâ belirgin şekilde daha hızlı dönüyor (Budapest 1828 m'de 39 km/h, Spa 2434 m'de 20 km/h). Gerçek aracın tutuşu hızla modelin varsaydığından daha çok artıyor. Tek pistte kalibrasyon da bunu söylüyor: yalnız Monza'ya uydurulduğunda μ düşüp ClA yükseliyor. μ/ClA'nın tam yakınsamamasının sebebi bu.
- **Şikanlar:** Monza'daki Roggia'da model 154, gerçek 113 km/h. Modelin çizgisi şikanı gerçekte mümkün olandan daha düz alıyor olabilir (kerb kullanımı, aracın yön değiştirme hızı nokta kütle modelinde yok).

Bir sonraki iyileştirme adayı lastik yük hassasiyeti ve aracın yön değiştirme dinamiği (en azından basit bir "bisiklet modeli").

### Takım araçları (2023–2025)

Takımlar aracın gerçek özelliklerini yayınlamaz. Bu yüzden her takımın her sezondaki aracı, o sezonun **kuru** sıralama seanslarında takımın en hızlı turlarının hız verisine kalibre edilir ([teams.py](racing_line/teams.py), [scripts/calibrate_teams.py](scripts/calibrate_teams.py)). Sonuç: 3 sezon × 10 takım = **30 araç** ([team_data.py](racing_line/team_data.py)).

- **Veri:** 10 pist (Monza, Spa, Suzuka, Silverstone, Budapest, Austin, Zandvoort, Montreal, Sakhir, Interlagos). OpenF1'in hava verisine göre yağmur kaydedilen seanslar atlanır: 2025'te 10, 2023 ve 2024'te 5'er kuru seans kaldı.
- **Uydurma:** μ, ClA, CdA, P, DRS çarpanı ve çekiş, takımın kendi DRS bölgeleriyle. Çizgi her pist için sabit (`f1_2025` minimum-zaman). μ ile ClA birbirinin yerine geçebildiği için `f1_2025` değerlerine doğru zayıf bir öncül (prior) eklenir. Hız profili ve Jacobian JAX ile hesaplandığı için bir takım-sezon birkaç saniye sürer.
- **Doğrulama:** Ortak pistlerdeki ortalama tur süresine göre gerçek ve model sıralaması arasındaki Spearman korelasyonu **2023: 0.96, 2024: 0.95, 2025: 0.85**. 2023'te Red Bull, 2025'te McLaren en hızlı çıkıyor.
- **Sınırlama:** Pist başına mutlak hata takımdan bağımsız ve sistematik: örneğin Sakhir'de model bütün takımlar için 2–4.5 s hızlı, Zandvoort'ta ~2 s yavaş. Aynı pistte takımlar arasındaki hata yayılımı ise yalnızca 0.2–0.5 s. Yani takımlar arası **karşılaştırma** güvenilir, bazı pistlerde mutlak süre değil. Parametreler efektiftir: bir takımın yüksek gücü, pilotlarının ve kurulumunun etkisini de içerir.

### 2025 takvimi pistleri

TUMFTM verisi ~2019 tarihli: Jeddah, Miami, Las Vegas, Bakü, Singapur, Imola, Katar ve Monako yok, Melbourne, Barcelona ve Yas Marina'nın düzeni de değişmiş. Bu yüzden 2025 takviminin 24 pisti, sıralama seansındaki **bütün pilotların** hızlı turlarının konumlarından üretilir ([f1_tracks.py](racing_line/f1_tracks.py), [scripts/make_f1_tracks.py](scripts/make_f1_tracks.py)):

1. **Veri temizliği.** OpenF1 konumlarında üç tür hata var: (a) aynı konumun ardışık tekrarları (bir turda bütün noktalar aynı bile olabiliyor), (b) tek noktalık ~7 m'lik sıçramalar, (c) veri boşlukları. Örneğin Miami'de köprü altında konum önce donuyor, sonra 0.4 s'de 140 m "ışınlanıyor". Tekrarlar ayıklanır. Komşularını birleştiren doğruya dik uzaklığı 4 m'yi aşan noktalar atılır. 0.8 s'den uzun boşlukların ya da çevresindeki tipik aralığın 2.5 katından uzun adımların iki ucundaki noktalar da atılır. Zaman damgaları titrek olduğu için ölçütler hıza değil mesafeye dayanır.
2. **Ortalama yarış çizgisi.** Referans, verisinde büyük boşluk olmayan en hızlı turdur (turun sonu ile başı arasındaki kapanış boşluğu dahil). En iyi turun %107'si içindeki bütün turlar (pist başına ~60–100 tur, 20 pilot) bu referansa izdüşürülür. Her 8 m'lik pencerede yanal kaymanın medyanı alınır (iki geçiş: ikinci geçişte referans, ilk geçişin ortalama çizgisidir).
3. **Hıza bağlı yumuşatma.** Konumlar 3.7 Hz'de örneklenir: 300 km/s'de iki örnek arası ~22 m. Bu seyreklik hızlı bölümlerde sahte kırılmalar üretiyordu (Melbourne'da 241 km/s'de R≈39 m, yani 11.6 g yanal ivme). Bu yüzden çizgi, genişliği hızla artan bir Gauss filtresiyle yumuşatılır: σ = max(5 m, 0.4 s · v). v burada ±50 m içindeki en düşük hızdır; böylece fren bölgesinin yüksek hızı virajı bozmaz. Tek Gauss geçişi virajı içine çeker (R = 20 m, σ = 10 m'de ~2.4 m), bu yüzden süzgecin aldığı kısım yeniden süzülüp geri eklenir: S(y) + S(y − S(y)).
4. **Pist genişliği.** Pilotların konumu pistin kenarlarını vermez: hepsi neredeyse aynı çizgiyi izler (kullanılan genişlik araçla birlikte yalnızca ~2–3 m). Bu yüzden genişlik dışarıdan alınır: TUMFTM'de bulunan pistlerde TUMFTM medyanı (9–14 m), diğerlerinde nominal değer (sokak pistlerinde daha dar, örneğin Monako 8.5 m). Genişlik pist boyunca sabittir.
5. **Orta çizgi: ters minimum-eğrilik.** Ortalama çizgi pistin ortası değildir: yarış çizgisi virajın içine, giriş ve çıkışta dışa yaklaşır. Bu yüzden orta çizgi, minimum-eğrilik çizgisi gerçek ortalama çizgiye oturana kadar kaydırılır (orta çizgi = gözlenen çizgi + yanal kayma d; `d ← d + 0.8·(gözlenen − mincurv)`, 15 adım; d hıza bağlı yumuşatılır, yoksa çizginin kenara değmediği serbest bölgelerde orta çizgi salınıyor). Sonuçta pistin minimum-eğrilik çizgisi, pilotların çizgisinden yalnızca ~0.4–0.7 m RMS sapar.
6. **DRS:** en hızlı 5 turun araç verisinden (en az 3 turda açık).
7. **Islak seans:** sıralama yağmurluysa (OpenF1 hava verisi) sırasıyla 3., 2. ve 1. antrenman denenir.

Koordinatlar OpenF1 ile aynı eksen takımında olduğu için gerçek turlar doğrudan üstüne oturur. Yumuşatma dengesi önemli: fazlası şikanları düzleştirir (ilk denemede Monza'nın minimum-eğrilik turu 74 s çıktı), azı hızlı virajlarda imkânsız kırılmalar bırakır (Melbourne ve Suzuka 4–5 s yavaş çıktı). Sınırlama: genişlik sabit ve kısmen nominal, kaçış alanları ve kerbler yok. Bakü'de gidiş ve dönüş yolları ~14 m arayla yan yana olduğundan nominal genişlikle kenarlar orada çakışıyor.

**Doğrulama ve bulunan iki hata.** Pist uzunluğu bağımsız bir ölçüyle denetlendi: en hızlı turun araç hızının zamana göre integrali. TUMFTM'nin Monza ve Suzuka çizgileri bu ölçüyle %0.1 içinde tutuyor. İlk üretilen pistler ise ortalama %1.25 kısaydı:

1. **Yumuşatma köşe kesiyordu.** Yukarıdaki geri eklemeyle uzunluk hatası ortalama %1.25'ten **%0.48'e** indi. Model − gerçek farkının medyanı da −1.6 s'den ~0'a geldi: modelin sistematik "hızlılığının" önemli bir kısmı aslında kısa pistlerdi.
2. **Monako'nun son bölümü yanlıştı.** Referans turun sonu eksikti, ama boşluk denetimi kapanışa bakmadığı için fark edilmedi; Yüzme Havuzu–Rascasse bölümü bozuk çıktı. Düzeltince hız hatası 65'ten 16 km/h'ye, tur farkı −6.0'dan −3.3 s'ye indi. Bu fark önceden tümseklere ve duvarlara bağlanmıştı.

Hız hatasının pist medyanı ise iyileşmedi (13.7 → 14.4 km/h): geometri düzeldi, hızlı virajlarda modelin gerçekten yavaş kalması daha görünür oldu.

Sonuçlar ([docs/f1_tracks.md](docs/f1_tracks.md)). Model sütunu `f1_2025` ile minimum-eğrilik çizgisidir, DRS yoktur. Minimum-zaman çizgisi daha hızlıdır.

| Pist | Seans | Tur | Uzunluk [m] | Genislik [m] | Cizgi RMS [m] | DRS [%] | En iyi gercek | Model (min. egrilik) |
|---|---|---|---|---|---|---|---|---|
| Melbourne | Qualifying | 90 | 5273 | 12.2 (TUMFTM) | 0.72 | 43 | 1:15.096 | 1:16.926 |
| Shanghai | Qualifying | 98 | 5295 | 12.7 (TUMFTM) | 0.46 | 25 | 1:30.641 | 1:29.964 |
| Suzuka | Qualifying | 94 | 5772 | 9.2 (TUMFTM) | 0.49 | 12 | 1:26.983 | 1:29.095 |
| Sakhir | Qualifying | 82 | 5359 | 12.9 (TUMFTM) | 0.46 | 31 | 1:29.841 | 1:26.165 |
| Jeddah | Qualifying | 87 | 6138 | 11.0 (nominal) | 0.74 | 32 | 1:27.294 | 1:31.113 |
| Miami | Qualifying | 93 | 5379 | 12.0 (nominal) | 0.60 | 34 | 1:26.204 | 1:24.870 |
| Imola | Qualifying | 84 | 4884 | 10.0 (nominal) | 0.61 | 18 | 1:14.670 | 1:14.910 |
| Monaco | Qualifying | 135 | 3261 | 8.5 (nominal) | 0.57 | 12 | 1:09.954 | 1:06.699 |
| Catalunya | Qualifying | 78 | 4635 | 10.9 (TUMFTM) | 0.51 | 26 | 1:11.546 | 1:13.379 |
| Montreal | Qualifying | 114 | 4306 | 9.0 (TUMFTM) | 0.40 | 39 | 1:10.899 | 1:09.118 |
| Spielberg | Qualifying | 98 | 4311 | 10.8 (TUMFTM) | 0.44 | 43 | 1:03.971 | 1:05.182 |
| Silverstone | Qualifying | 91 | 5879 | 13.8 (TUMFTM) | 0.62 | 22 | 1:24.892 | 1:25.323 |
| Spa | Qualifying | 85 | 6958 | 9.2 (TUMFTM) | 0.48 | 16 | 1:40.562 | 1:42.606 |
| Budapest | Qualifying | 88 | 4353 | 10.0 (TUMFTM) | 0.40 | 22 | 1:14.890 | 1:14.947 |
| Zandvoort | Qualifying | 94 | 4220 | 9.5 (TUMFTM) | 0.49 | 30 | 1:08.662 | 1:12.438 |
| Monza | Qualifying | 100 | 5768 | 9.0 (TUMFTM) | 0.37 | 27 | 1:18.792 | 1:18.304 |
| Baku | Practice 3 | 112 | 5979 | 10.0 (nominal) | 0.54 | 24 | 1:41.223 | 1:38.660 |
| Singapore | Qualifying | 89 | 4880 | 10.0 (nominal) | 0.49 | 38 | 1:29.158 | 1:25.595 |
| Austin | Qualifying | 78 | 5465 | 13.0 (TUMFTM) | 0.60 | 24 | 1:32.510 | 1:31.138 |
| MexicoCity | Qualifying | 99 | 4273 | 11.6 (TUMFTM) | 0.46 | 41 | 1:15.586 | 1:12.128 |
| SaoPaulo | Qualifying | 96 | 4236 | 11.7 (TUMFTM) | 0.53 | 28 | 1:09.511 | 1:08.561 |
| LasVegas | Qualifying (islak) | 112 | 6188 | 12.0 (nominal) | 0.48 | 0 | 1:47.934 | 1:30.472 |
| Lusail | Qualifying | 116 | 5425 | 12.0 (nominal) | 0.74 | 13 | 1:19.387 | 1:23.922 |
| YasMarina | Qualifying | 92 | 5257 | 12.8 (TUMFTM) | 0.62 | 28 | 1:22.207 | 1:23.972 |

Kuru seanslarda model − gerçek farkının medyanı **+0.1 s**, ortalama mutlak fark 2.0 s; 15/23 pistte fark 2.5 s'den küçük. En büyük sapmalar iki yönde: model Lusail (+4.5 s), Jeddah (+3.8 s) ve Zandvoort'ta (+3.8 s) yavaş, Sakhir (−3.7 s), Singapur (−3.6 s), Mexico City (−3.5 s) ve Monako'da (−3.3 s) hızlı. İlk grup hızlı virajlı pistler; bu, modelin hızlı virajlarda eksik kalan tutuşuyla uyumlu. İkinci grupta tümsek, düşük tutuş ve nominal genişlik olası nedenler, ama ayrı ayrı sınanmadı. **Bakü:** sıralama ıslak olduğu için gerçek süre 3. antrenmandan. **Las Vegas:** 2025'te bütün seanslar ıslaktı. Geometri ıslak sıralama turlarından çıkarıldı, DRS bölgesi yok, gerçek süre de ıslak tur.

### Rakım ve hava yoğunluğu

Bastırma kuvveti ve hava direnci hava yoğunluğuyla orantılıdır ([atmosphere.py](racing_line/atmosphere.py)). Yoğunluk, pist rakımından standart atmosferle hesaplanır: ρ(h) = 1.225·(1 − 2.256·10⁻⁵·h)^4.256. Mexico City (2240 m) deniz seviyesinin %80'i, Interlagos (760 m) %93'ü, Spa (420 m) %96'sı. Uygulamada **Ayarlar → Rakım**, komut satırında `--no-altitude` ile kapatılır (varsayılan açık). Pist rakımları yaklaşık değerlerdir. Motor gücü değiştirilmez, çünkü turbo ince havayı büyük ölçüde telafi eder. Sıcaklık etkisi yok sayılır.

**Sonuç beklenenden küçük.** 23 kuru pistte model ile gerçek tur arasındaki ortalama mutlak fark 2.03 s'den 2.02 s'ye iniyor. Mexico City'de sapma −3.46 s'den −3.07 s'ye düşüyor. İnce hava virajlarda bastırmayı azaltıp aracı yavaşlatıyor, düzlükte ise direnci azaltıp hızlandırıyor. Bu iki etki büyük ölçüde birbirini götürüyor. Yani Mexico'daki sapmanın çoğu rakımdan değil, başka etkilerden geliyor; düşük tutuşlu zemin ya da motorun ince havadaki güç kaybı olabilir, bunlar sınanmadı.

### Performans notu

Minimum eğrilik çözümünde OSQP toleransı 1e-9'dan 1e-7'ye gevşetildi. Sonuç birebir aynı (polishing adımı kesinliği sağlıyor), süre ise Monza'da 17.6 s'den 2.8 s'ye indi.

## Proje yapısı

```
racing_line/
  track.py      # Faz 1: indirme, yükleme, yeniden örnekleme, normaller, sınırlar
  geometry.py   # eğrilik ve yay uzunluğu yardımcıları
  optimize.py   # Faz 2: minimum eğrilik optimizasyonu
  vehicle.py    # Faz 3: nokta kütle araç modeli ve hazır profiller
  speed.py      # Faz 3: hız profili ve tur süresi
  telemetry.py  # Faz 4: OpenF1 verisi, hizalama (ICP), izdüşüm
  compare.py    # Faz 4: gerçek-model karşılaştırması ve kalibrasyon
  min_time.py   # Faz 5: minimum-zaman çizgisi
  speed_jax.py  # Faz 5: türevlenebilir tur süresi (JAX)
  delta.py      # model - gerçek zaman farkı ve viraj bölümleri
  f1_tracks.py  # 2025 takvimi pistlerini OpenF1 konumlarından üretir ve yükler
  f1_track_data/  # 24 üretilmiş pist (scripts/make_f1_tracks.py)
  default_lines.py # 2025 pistlerinin hazır minimum-eğrilik çizgileri
  drs_data.py   # 2025 DRS bölgeleri (scripts/make_drs_zones.py üretir)
  teams.py      # takım-sezon araç kalibrasyonu (JAX)
  team_data.py  # 30 takım-sezon profili (scripts/calibrate_teams.py üretir)
  atmosphere.py # pist rakımı ve hava yoğunluğu
  plot.py       # grafikler
  __main__.py   # komut satırı arayüzü
app.py          # APEX: Streamlit web arayüzü
scripts/reproduce.py  # README'deki tüm tabloları yeniden üretir (docs/results.md)
scripts/drs.py        # DRS etkisi analizi (docs/drs.md)
scripts/make_drs_zones.py  # DRS bölgelerini OpenF1'den çıkarır
scripts/calibrate_teams.py # takım araçlarını kalibre eder
scripts/make_f1_tracks.py  # 2025 takvimi pistlerini üretir (docs/f1_tracks.md)
tests/          # pytest testleri (geometri, optimizasyon, hız profili, hizalama, kalibrasyon, DRS, zaman farkı, pist üretimi, arayüz; ağ gerektirmez)
```

## Testler

```powershell
python -m pytest
```

README'deki sonuçları yeniden üretmek için (internet gerekir, ~3 dk; `--offline` yalnızca Faz 2–3, `--joint` ortak kalibrasyonu da baştan çalıştırır):

```powershell
python scripts/reproduce.py
```

## Lisans

Kod [MIT](LICENSE) lisansıyla dağıtılır. Üçüncü taraf veri, görsel ve kütüphaneler kendi lisanslarına tabidir.
