# race: Yarış Çizgisi Optimizasyonu

[![tests](https://github.com/EmirhanSaral1903/race/actions/workflows/tests.yml/badge.svg)](https://github.com/EmirhanSaral1903/race/actions/workflows/tests.yml)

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

## Kurulum

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Web arayüzü

```powershell
streamlit run app.py
```

Tarayıcıda `http://localhost:8501` açılır. Pist ve araç seçimi, araç parametreleri için kaydırıcılar (örneğin yağmur için μ'yü düşürmek), minimum eğrilik / minimum zaman çizgisi ve gerçek F1 turuyla karşılaştırma tek ekranda. Harita yakınlaştırılabilir. Hesaplar önbelleğe alınır, yani aynı ayarlar ikinci kez hesaplanmaz.

## Komut satırı

```powershell
python -m racing_line --track Monza --vehicle f1

# Minimum-zaman çizgisi (~10-30 s)
python -m racing_line --track Silverstone --vehicle f1_2025 --line time

# Gerçek 2025 sıralama turuyla karşılaştır ve aracı kalibre et (internet gerekir)
python -m racing_line --track Monza --vehicle f1_2025 --compare
```

Pist verisi ilk çalıştırmada `data/tracks/` klasörüne indirilir. Grafikler `outputs/` klasörüne yazılır: pist haritası, yarış çizgisi ve hız profili (`<pist>_<araç>_speed.png`).

| Parametre | Varsayılan | Açıklama |
|-----------|-----------|----------|
| `--track` | `Monza` | Pist adı (aşağıdaki listeden) |
| `--vehicle` | `f1` | Araç profili: `f1`, `f1_2025` (gerçek veriye kalibre), `gt3`, `road` |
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
| `--no-drs` | kapalı | DRS bölgelerini yok say (varsayılan: 2025 DRS bölgeleri, veri olan 10 pistte) |
| `--out` | `outputs` | Çıktı klasörü |

**Pistler:** Austin, BrandsHatch, Budapest, Catalunya, Hockenheim, IMS, Melbourne, MexicoCity, Montreal, Monza, MoscowRaceway, Norisring, Nuerburgring, Oschersleben, Sakhir, SaoPaulo, Sepang, Shanghai, Silverstone, Sochi, Spa, Spielberg, Suzuka, YasMarina, Zandvoort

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

- **Sürtünme çemberi:** Toplam ivme $\sqrt{a_x^2 + a_y^2} \le \mu \, (g + F_{down}/m)$. Viraj yaparken kullanılan tutuş, frenleme/hızlanma için kalan tutuşu azaltır.
- **Aerodinamik bastırma:** $F_{down} = \tfrac12 \rho C_L A v^2$. Hız arttıkça tutuş artar; F1 aracı bu yüzden hızlı virajlarda neredeyse hiç yavaşlamaz.
- **Hava direnci:** $F_{drag} = \tfrac12 \rho C_D A v^2$. Son hızı sınırlar, frenlemeye yardım eder.
- **Motor gücü:** İtiş kuvveti en fazla $P/v$.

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

Basit bir modele rağmen F1 süreleri, gerçek sıralama turlarının (yaklaşık olarak Monza ~1:19, Spa ~1:44–1:46, Suzuka ~1:28–1:29) birkaç saniye yakınında. Araç parametreleri yaklaşık değerlerdir; Faz 4'te gerçek telemetriyle karşılaştırılıp ayarlanacak. Nokta aralığı 3 m'den 1.5 m'ye düşürüldüğünde Monza tur süresi yalnızca 0.028 s değişiyor.

**Eğrilik tabanı:** Hız modelinde eğrilik komşu noktalardan değil, her iki yanda ~9 m ötedeki noktalardan geçen çemberle hesaplanır (`CURVATURE_BASELINE`). 3 m aralıklı komşu noktalarla 2 cm'lik bir kıvrım bile ~0.004 1/m eğrilik gürültüsü yaratıyordu; bu, F1 aracının aerodinamik eşiği (~0.006 1/m) mertebesinde. Gerçek bir çemberde sonuç tabandan bağımsız olduğu için viraj yarıçapları değişmez; yalnızca fiziksel olmayan santimetrik dalgalanmalar bastırılır. Minimum-zaman optimizasyonunun bu gürültüyü istismar etmesini de engeller (Faz 5).

**Sınırlamalar:** Ağırlık transferi, lastik yük hassasiyeti, vites geçişleri, pist eğimi ve banking yok sayılır. Hızlanmada sürtünme çemberinin tamamı kullanılabilir varsayılır (gerçekte yalnızca çekiş tekerlekleri iter).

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

Araç ve çizgi birbirine bağlıdır: hangi çizgi üzerinde kalibre edildiği, bulunan tutuşu doğrudan etkiler. İlk sürümde `f1_2025` minimum eğrilik çizgisi üzerinde kalibre edilmişti; minimum-zaman çizgisi o araçla gerçek pole'lardan ~3 s hızlı çıkıyordu. Artık **ortak kalibrasyon** yapılıyor (`calibrate_with_min_time(..., drs=True)`): Monza, Spa ve Suzuka için (1) mevcut araçla ve gerçek turun DRS bölgeleriyle minimum-zaman çizgisi bulunur, (2) parametreler (DRS çarpanı dahil) o çizgiler üzerinde yeniden uydurulur. Yeni parametreler eskileriyle yarı yarıya karıştırılarak (sönüm) bu sekiz kez tekrarlanır.

| Yineleme | μ | ClA | CdA | P [kW] | DRS | Monza / Spa / Suzuka | Hız RMSE |
|------|------|------|------|------|------|------|------|
| 1 | 2.24 | 2.87 | 1.11 | 483 | 0.70 | 78.33 / 101.23 / 85.30 s | 14.8 km/h |
| 2 | 2.37 | 2.53 | 0.97 | 449 | 0.73 | 78.06 / 100.70 / 84.96 s | 14.3 km/h |
| 3 | 2.27 | 2.82 | 1.03 | 460 | 0.71 | 78.16 / 100.81 / 85.00 s | 14.8 km/h |
| … | | | | | | | |
| 7 | 2.29 | 2.76 | 1.00 | 455 | 0.71 | 78.17 / 100.75 / 85.20 s | 15.0 km/h |
| 8 | 2.40 | 2.45 | 0.92 | 437 | 0.73 | 78.11 / 100.56 / 84.92 s | 14.7 km/h |
| 7–8 ort. → `f1_2025` | **2.35** | **2.61** | **0.96** | **446** | **0.72** | | |

- **DRS çarpanı kararlı:** her yinelemede 0.70–0.73, yani DRS açıkken direnç ~%28 düşüyor. DRS'siz kalibrasyona göre hız hatası ~1 km/h azaldı ve CdA daha fiziksel bir değere (0.85 → 0.96) çıktı.
- **μ ile ClA yakınsamıyor:** sönümsüz yinelemede 2.2 ↔ 2.5 arasında, sönümle 2.29 ↔ 2.40 arasında gidip geliyor. İkisi de viraj hızını artırır; tek bir (μ, ClA) çifti hem yavaş hem hızlı virajları aynı anda iyi tutturamıyor (aşağıdaki zaman farkı analizi nedenini gösteriyor). Tur süreleri ise ±0.3 s içinde sabit, bu yüzden son iki yinelemenin ortalaması alındı.

Sonuçlar (2025 sıralama, pole turları; hepsi [scripts/reproduce.py](scripts/reproduce.py) ile üretildi, tam çıktı [docs/results.md](docs/results.md)):

| Pist | Rol | Gerçek pole | Min eğrilik çizgisi | Min zaman çizgisi |
|------|------|------|------|------|
| Monza | kalibrasyon | 1:18.792 | +1.61 s | **−0.77 s** |
| Spa | kalibrasyon | 1:40.562 | +3.56 s | **−0.13 s** |
| Suzuka | kalibrasyon | 1:26.983 | +1.19 s | **−2.15 s** |
| Silverstone | test | 1:24.892 | +1.40 s | **−1.93 s** |
| Budapest | test | 1:14.890 | +2.24 s | **−1.08 s** |
| Austin | test | 1:32.510 | +0.71 s | **−3.21 s** |

Kalibrasyonda **hiç kullanılmamış** üç pistte gerçek pole turu her zaman iki modelin arasında kalıyor: minimum eğrilik çizgisi 0.7–2.2 s yavaş, minimum-zaman çizgisi 1.1–3.2 s hızlı. DRS'li model, DRS'siz önceki sürüme göre test pistlerinde biraz daha hızlı çıkıyor (ortalama −0.3 s); hız eğrisini daha iyi tutturuyor ama tur süresini daha iyi tahmin etmiyor. Model çizgisi optimal, gerçek pilot ise sınırda biraz pay bırakıyor ve nokta kütle modelinin bilmediği kısıtlarla (ağırlık transferi, lastik sıcaklığı) sürüyor; bu yüzden min-zaman modelinin hafifçe hızlı çıkması beklenen bir durum. Suzuka ve Austin gibi çok virajlı pistlerde fark büyüyor.

**Bulgular:**
- Gerçek pilotların çizgisi, minimum eğrilik çizgisini pistin büyük kısmında birkaç metre içinde takip ediyor (yukarıdaki görselde alttaki panel). Şikanlarda dışarıdan girip apekse değme deseni neredeyse aynı.
- Tur süresi iyi tahmin edilse de nokta nokta hız hatası (RMSE) 14–19 km/h (min-zaman çizgisinde) civarında kalıyor. Zaman ve konum eşlemesi kontrol edildi ve doğru; fark modelin yapısından geliyor:
  - Gerçek araç hızlı virajlarda modelden hızlı, yavaş virajlarda yavaş (bkz. "Zaman farkı analizi").
  - Gerçek çizgi bazı virajlarda farklı (örneğin Parabolica öncesi sola daha erken geçiş).
  - Nokta kütle modelinde ağırlık transferi yok.
- Kalibre parametreler fiziksel değil **efektif** değerlerdir. Model eksik etkileri bu parametrelerle telafi eder; örneğin bulunan güç (~445 kW), gerçek ~750 kW'ın altında.

### Faz 5: Minimum-zaman çizgisi

![Monza minimum zaman ve minimum eğrilik](docs/images/Monza_f1_2025_mintime.png)

Minimum eğrilik çizgisi aracı tanımaz. Uzun bir düzlüğe çıkan virajda girişi biraz sıkıp daha erken ve hızlı çıkmanın değerli olduğunu göremez. [min_time.py](racing_line/min_time.py) çizgiyi doğrudan **tur süresine** göre optimize eder:

$$\alpha = \alpha_{\text{ref}} + B\,c, \qquad \min_c \; T(\alpha) + w \sum \text{(sınır ihlali)}^2$$

- $\alpha_{\text{ref}}$: başlangıç çizgisi (minimum eğrilik). $B$: periyodik kübik spline tabanı; çizgi her zaman pürüzsüz kalır.
- $T$: Faz 3'teki hız profilinin tur süresi. **Gradyanı JAX ile kesin olarak** ve tek bir geri geçişle hesaplanır ([speed_jax.py](racing_line/speed_jax.py)): değer ve gradyan birlikte ~1 ms. NumPy sürümüyle fark < 1e-5 s; gradyan sonlu farkla doğrulandı.
- Kabadan inceye: 40 m → 20 m → 10 m düğüm aralığı. Her aşamada ceza katsayısı $w$ = 1 → 100 → 10⁴ artırılır; sınır ihlali sonda milimetre düzeyine iner.
- Çözücü L-BFGS-B. İsteğe bağlı çok başlangıç (`--starts`): pürüzsüz bozulmuş başlangıçlardan en iyisi seçilir.

Sonuçlar (`f1_2025` aracı, DRS dahil, 10 m düğüm, 3 başlangıç):

| Pist | Min eğrilik | Min zaman | Kazanç | 3 başlangıcın yayılımı | Süre |
|------|------|------|------|------|------|
| Monza | 1:20.400 | 1:18.019 | 2.38 s | 0.01 s | ~19 s |
| Spa | 1:44.123 | 1:40.430 | 3.69 s | 0.05 s | ~25 s |
| Suzuka | 1:28.175 | 1:24.828 | 3.35 s | 0.06 s | ~19 s |
| Silverstone | 1:26.293 | 1:22.961 | 3.33 s | 0.01 s | ~19 s |

Kazanç beklenen yerlerden geliyor: uzun düzlüklerden önceki virajlar (Monza'da Lesmo, Ascari, Parabolica). Parabolica'da çizgi viraja girmeden dışa açılıyor ve virajın büyük kısmını sabit yarıçapla dönüyor. Silverstone'da Maggotts/Becketts frene basmadan geçiliyor.

**Gerçek pilotla karşılaştırma:** Dört pistin üçünde minimum-zaman çizgisi gerçek pole turunun çizgisine yaklaşıyor. Gerçek konumların çizgiye ortalama yanal uzaklığı şöyle değişiyor: Spa 1.67 → 1.42 m, Suzuka 2.60 → 2.12 m, Silverstone 2.13 → 1.94 m; Monza'da 1.18 → 1.34 m. Nokta nokta hız hatası da her pistte azalıyor (örneğin Spa 17.1 → 14.2 km/h, Silverstone 20.4 → 16.0 km/h): gerçek pilot, minimum eğrilik çizgisinden çok minimum-zaman çizgisine benzer sürüyor.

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
- **Model:** `Vehicle.drs_factor`, DRS açıkken CdA çarpanıdır. Hız profili (NumPy ve JAX) bu bölgelerde direnci çarpanla azaltır. Minimum-zaman optimizasyonu da DRS'i görür. `f1_2025` profilinde çarpan 0.72 (ortak kalibrasyon). Komut satırında `--no-drs`, web arayüzünde "DRS bölgeleri" kutusu ve çarpan kaydırıcısı ile kapatılabilir.

Pist başına ayrı uydurma (CdA ve DRS çarpanı birlikte; μ, ClA, P sabit), kaynak [scripts/drs.py](scripts/drs.py), çıktı [docs/drs.md](docs/drs.md):

| Pist | DRS açık mesafe | DRS çarpanı | Hız RMSE, DRS bölgesinde | DRS'in tur kazancı |
|------|------|------|------|------|
| Monza | %27 | 0.81 | 21.4 → 4.4 km/h | 0.47 s |
| Spa | %16 | 0.77 | 12.2 → 9.1 km/h | 0.42 s |
| Suzuka | %12 | 0.63 | 9.7 → 3.7 km/h | 0.61 s |
| Silverstone | %22 | 0.76 | 10.4 → 5.1 km/h | 0.52 s |
| Budapest | %23 | 0.52 | 9.6 → 5.2 km/h | 0.93 s |
| Austin | %24 | 0.59 | 10.1 → 6.0 km/h | 1.08 s |

DRS bölgelerindeki hız hatası belirgin şekilde azalıyor; Monza'da düzlüklerdeki sistematik hata neredeyse tamamen kayboluyor. Direnç azalması ortalama ~%32, tur kazancı 0.4–1.1 s. Pist başına çarpan değişiyor, çünkü her pistte ayrı uydurulan CdA modelin diğer eksiklerini de telafi ediyor (yüksek bastırmalı Budapest'te kapalı CdA yüksek, çarpan düşük). Üç pistin ortak kalibrasyonunda ise çarpan çok kararlı (0.70–0.73).

### Zaman farkı analizi

![Monza zaman farkı](docs/images/Monza_2025_delta.png)

[delta.py](racing_line/delta.py) model turunu gerçek turla bitiş çizgisinden itibaren aynı mesafelerde karşılaştırır: $\Delta(u) = t_{model}(u) - t_{gerçek}(u)$ (negatif: model önde).

- Gerçek zaman, hız verisinin mesafeye göre integraliyle bulunur ve resmi tur süresine ölçeklenir. Konum örnekleri ~3.7 Hz ve metrelerce gürültülü olduğu için zamanı doğrudan konumdan okumak testere dişi gibi bir eğri veriyordu.
- Pist, modelin hız minimumlarından (virajlar) bölümlere ayrılır. Bölüm sınırları iki viraj arasındaki en hızlı noktalardır; 150 m'den yakın minimumlar (şikanlar) tek viraj sayılır. Her bölümde $\Delta$'nın değişimi o virajda kazanılan/kaybedilen süredir; bölümlerin toplamı tur farkına eşittir.
- Komut satırında `--compare` tabloyu ve grafiği üretir; web arayüzünde "Zaman farkı" sekmesi.

Modelin (min-zaman çizgisi, `f1_2025`) en çok kazandığı ve kaybettiği bölüm; parantezde viraj minimum hızı, model / gerçek:

| Pist | En çok kazandığı | En çok kaybettiği |
|------|------|------|
| Monza | Roggia (2132 m): +0.87 s (145 / 111 km/h) | Lesmo 2 bölümü (2808 m): −0.41 s (178 / 190 km/h) |
| Spa | 6775 m: +0.92 s (73 / 75 km/h) | 2470 m: −0.47 s (139 / 175 km/h) |
| Suzuka | 2882 m: +0.80 s (64 / 77 km/h) | 812 m: −0.24 s (154 / 178 km/h) |
| Silverstone | 5486 m: +1.03 s (123 / 106 km/h) | 1968 m: −0.32 s (157 / 183 km/h) |
| Budapest | 616 m: +0.43 s (88 / 98 km/h) | 1792 m: −0.41 s (206 / 249 km/h) |
| Austin | 2546 m: +0.82 s (69 / 80 km/h) | 4984 m: −0.03 s (214 / 218 km/h) |

Mesafeler bitiş çizgisinden, apeks konumudur (tam tablo [docs/results.md](docs/results.md)).

**Bulgu:** Desen her pistte aynı. Model **yavaş virajlarda** ve onlardan çıkışta kazanıyor, **hızlı virajlarda** kaybediyor: en çok kaybettiği bölümlerde gerçek araç virajı Spa'da 36 km/h, Budapest'te 43 km/h, Silverstone'da 26 km/h daha hızlı dönüyor. Yani gerçek aracın tutuşu hızla modelin varsaydığından daha çok artıyor (daha fazla aerodinamik, daha az mekanik tutuş). Tek pistte kalibrasyon da bunu söylüyor: yalnız Monza'ya uydurulduğunda μ 1.60'a düşüp ClA 5.25'e çıkıyor. Ortak kalibrasyonda μ/ClA'nın yakınsamamasının sebebi bu: nokta kütle modelinde tek bir (μ, ClA) çifti iki uca birden uymuyor. Yavaş virajlardan çıkışta modelin kazancı, hızlanmada sürtünme çemberinin tamamını (dört tekerlek) kullanmasından da geliyor; gerçekte yalnızca arka tekerlekler iter. Bir sonraki model iyileştirmesi bu ikisi olmalı: lastik yük hassasiyeti ve arkadan çekiş sınırı.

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
  drs_data.py   # 2025 DRS bölgeleri (scripts/make_drs_zones.py üretir)
  plot.py       # grafikler
  __main__.py   # komut satırı arayüzü
app.py          # Faz 5: Streamlit web arayüzü
scripts/reproduce.py  # README'deki tüm tabloları yeniden üretir (docs/results.md)
scripts/drs.py        # DRS etkisi analizi (docs/drs.md)
scripts/make_drs_zones.py  # DRS bölgelerini OpenF1'den çıkarır
tests/          # pytest testleri (geometri, optimizasyon, hız profili, hizalama, kalibrasyon, DRS, zaman farkı; ağ gerektirmez)
```

## Testler

```powershell
python -m pytest
```

README'deki sonuçları yeniden üretmek için (internet gerekir, ~3 dk; `--offline` yalnızca Faz 2–3, `--joint` ortak kalibrasyonu da baştan çalıştırır):

```powershell
python scripts/reproduce.py
```
