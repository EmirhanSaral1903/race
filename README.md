# race: Yarış Çizgisi Optimizasyonu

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
| Suzuka | 0.485 | 0.365 (−25%) | 11.9 m → 20.6 m |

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
| Monza | F1 | 1:27.129 | **1:20.463** | 6.7 s |
| Monza | GT3 | 1:51.252 | **1:44.177** | 7.1 s |
| Monza | Yol aracı | 2:26.860 | **2:17.669** | 9.2 s |
| Spa | F1 | 1:55.600 | **1:47.065** | 8.5 s |
| Spa | GT3 | 2:28.194 | **2:19.303** | 8.9 s |
| Suzuka | F1 | 1:38.718 | **1:30.895** | 7.8 s |
| Suzuka | GT3 | 2:05.981 | **1:57.925** | 8.1 s |

Basit bir modele rağmen F1 süreleri, gerçek sıralama turlarının (yaklaşık olarak Monza ~1:19, Spa ~1:44–1:46, Suzuka ~1:28–1:29) birkaç saniye yakınında. Araç parametreleri yaklaşık değerlerdir; Faz 4'te gerçek telemetriyle karşılaştırılıp ayarlanacak. Nokta aralığı 3 m'den 1.5 m'ye düşürüldüğünde Monza tur süresi yalnızca 0.015 s değişiyor.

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

**Kalibrasyon** ([compare.py](racing_line/compare.py)): Araç parametreleri $(\mu, C_LA, C_DA, P)$, gerçek hız verisine en küçük karelerle uydurulur. Model hızları bizim yarış çizgimiz üzerinde hesaplanır.

Çapraz doğrulama (2025 sıralama, pole turları):

| Kalibre edilen | Monza (1:18.792) | Spa (1:40.562) | Suzuka (1:26.983) |
|------|------|------|------|
| Hazır `f1` profili | +1.67 s | +6.50 s | +3.91 s |
| Yalnız Monza | *−0.15 s* | +1.02 s | −0.64 s |
| Yalnız Spa | −0.65 s | *+1.10 s* | −2.00 s |
| Yalnız Suzuka | +1.93 s | +2.32 s | *−0.17 s* |
| Üçü birlikte → `f1_2025` | +0.43 s | +0.89 s | −1.08 s |

`f1_2025` profilinin kalibrasyonda **hiç kullanılmamış** pistlerdeki tahmini:

| Pist | Gerçek pole | Model | Fark |
|------|------|------|------|
| Silverstone | 1:24.892 | 1:24.463 | −0.43 s |
| Budapest | 1:14.890 | 1:15.643 | +0.75 s |
| Austin | 1:32.510 | 1:31.962 | −0.55 s |

**Bulgular:**
- Gerçek pilotların çizgisi, minimum eğrilik çizgisini pistin büyük kısmında birkaç metre içinde takip ediyor (yukarıdaki görselde alttaki panel). Şikanlarda dışarıdan girip apekse değme deseni neredeyse aynı.
- Tur süresi iyi tahmin edilse de nokta nokta hız hatası (RMSE) 12–23 km/h civarında kalıyor. Zaman ve konum eşlemesi kontrol edildi ve doğru; fark modelin yapısından geliyor:
  - Sıralamada DRS açık olduğu için düzlüklerde direnç daha düşük.
  - Gerçek çizgi bazı virajlarda farklı (örneğin Parabolica öncesi sola daha erken geçiş).
  - Nokta kütle modelinde ağırlık transferi yok.
- Kalibre parametreler fiziksel değil **efektif** değerlerdir. Model eksik etkileri bu parametrelerle telafi eder; örneğin bulunan güç (~475 kW), gerçek ~750 kW'ın altında.

### Faz 5: Minimum-zaman çizgisi

![Monza minimum zaman ve minimum eğrilik](docs/images/Monza_f1_2025_mintime.png)

Minimum eğrilik çizgisi aracı tanımaz. Uzun bir düzlüğe çıkan virajda girişi biraz sıkıp daha erken ve hızlı çıkmanın değerli olduğunu göremez. [min_time.py](racing_line/min_time.py) çizgiyi doğrudan **tur süresine** göre optimize eder:

$$\alpha = \alpha_{\text{ref}} + B\,c, \qquad \min_c \; T(\alpha) + w \sum \text{(sınır ihlali)}^2$$

- $\alpha_{\text{ref}}$: başlangıç çizgisi (minimum eğrilik). $B$: periyodik kübik spline tabanı; çizgi her zaman pürüzsüz kalır.
- $T$: Faz 3'teki hız profilinin tur süresi. **Gradyanı JAX ile kesin olarak** ve tek bir geri geçişle hesaplanır ([speed_jax.py](racing_line/speed_jax.py)): değer ve gradyan birlikte ~1 ms. NumPy sürümüyle fark < 1e-5 s; gradyan sonlu farkla doğrulandı.
- Kabadan inceye: 40 m → 20 m → 10 m düğüm aralığı. Her aşamada ceza katsayısı $w$ = 1 → 100 → 10⁴ artırılır; sınır ihlali sonda milimetre düzeyine iner.
- Çözücü L-BFGS-B. İsteğe bağlı çok başlangıç (`--starts`): pürüzsüz bozulmuş başlangıçlardan en iyisi seçilir.

Sonuçlar (`f1_2025` aracı, 10 m düğüm, 3 başlangıç):

| Pist | Min eğrilik | Min zaman | Kazanç | 3 başlangıcın yayılımı | Süre |
|------|------|------|------|------|------|
| Monza | 1:19.217 | 1:15.929 | 3.29 s | 0.01 s | ~20 s |
| Suzuka | 1:25.900 | 1:22.349 | 3.55 s | 0.02 s | ~21 s |
| Spa | 1:41.450 | 1:38.540 | 2.91 s | < 0.01 s | ~27 s |
| Silverstone | 1:24.463 | 1:20.665 | 3.80 s | 0.01 s | ~24 s |

Kazanç beklenen yerlerden geliyor: uzun düzlüklerden önceki virajlar (Monza'da Lesmo, Ascari, Parabolica). Parabolica'da çizgi viraja girmeden dışa açılıyor ve virajın büyük kısmını sabit yarıçapla dönüyor. En dar yarıçap 85 m'den 100 m'ye çıkıyor, minimum hız 222'den 262 km/h'ye. Silverstone'da Maggotts/Becketts frene basmadan geçiliyor.

**Gerçek pilotla karşılaştırma:** Dört pistin üçünde minimum-zaman çizgisi gerçek pole turunun çizgisine yaklaşıyor. Ortalama yanal sapma şöyle değişiyor: Suzuka 3.22 → 2.74 m, Spa 2.22 → 1.99 m, Silverstone 2.92 → 2.49 m; Monza'da 1.55 → 1.72 m.

**Dikkat: araç ve çizgi birbirine bağlı.** Minimum-zaman süreleri gerçek pole'lardan ~3 s hızlı. Bunun sebebi `f1_2025`'in minimum eğrilik çizgisi üzerinde kalibre edilmiş olması. O çizgi gerçekte sürülenden daha dar olduğu için kalibrasyon tutuşu fazla tahmin ediyor (örneğin Parabolica'da gerçek ~215 km/h, model 262 km/h). Tutarlı bir sonuç için kalibrasyon, minimum-zaman çizgisiyle birlikte yinelenmeli.

#### Sağlamlaştırma: bulunan hatalar

İlk sürüm (sonlu fark gradyanı) yavaştı (pist başına 1.5–3 dk) ve sonucu başlangıca aşırı bağlıydı: OSQP toleransındaki küçük bir değişiklik Suzuka'daki kazancı 0.65 s'den 0 s'ye düşürdü. İncelemede üç sorun bulundu:

1. **Kırpma kırıkları:** Çizgi her aşama sonunda ve başlangıçta pist sınırlarına kırpılıyordu (`np.clip`). Kırpma, çizginin kenara değdiği yerlerde kırık oluşturur. Pürüzsüz spline düzeltmesi bir kırığı asla silemez, bu yüzden kırık sonraki aşamalara taşınıp optimizasyonu kötü yerel minimumlara kilitliyordu. Monza'da 0.3 m'lik bir bozulma sonucu 76.3 s'den 79.5 s'ye çıkarıyordu. Artık ara adımlarda hiç kırpma yapılmıyor; sınırlar yalnızca artan cezayla sağlanıyor.
2. **Sonlu fark gradyanı:** ~190 değişken için her adımda ~190 hız profili hesaplamak gerekiyordu. JAX ile kesin gradyan bunu ~1000 kat hızlandırdı. Bu hız, daha sık düğümlere ve çok başlangıca izin veriyor.
3. **Ölçekten bağımsız olmayan bozulma:** Çok başlangıç için kullanılan rastgele bozulmanın dalga boyu pist uzunluğuna bağlıydı; kısa pistlerde zikzak üretiyordu. Artık en kısa dalga boyu 150 m.

Düzeltmelerden sonra pürüzsüz bozulmuş başlangıçlar (1.8 m'ye kadar) Monza'da 76.26–76.31 s aralığına yakınsıyor (15 m düğümle ölçüldü).

**Düğüm aralığı neden 10 m:** Daha sık düğüm, modelin bir zayıflığını istismar etmeye başlıyor. Eğrilik 3 m aralıklı üç noktadan hesaplandığı için 2 cm'lik bir kıvrım bile ~0.004 1/m'lik eğrilik gürültüsü yaratıyor. Bu, aerodinamik eşik (~0.006) mertebesinde. Kontrol için kazanç ±9 m'lik daha geniş bir eğrilik tabanıyla da ölçüldü:

| Düğüm aralığı | Model kazancı | ±9 m tabanla kazanç | Fark |
|------|------|------|------|
| 15 m | 2.87 s | 2.81 s | 0.06 s |
| **10 m** | **3.29 s** | **3.16 s** | 0.13 s |
| 7.5 m | 3.18 s | 3.03 s | 0.15 s |
| 5 m | 3.09 s | 2.92 s | 0.17 s |

10 m, gürültüden bağımsız (±9 m tabanlı) kazancı en yükseğe çıkarıyor. Kazancın büyük kısmı her iki ölçümde de korunuyor, yani fiziksel.

**Sınırlamalar:** Amaç fonksiyonu konveks değil ve her yerde türevli değil. Farklı başlangıçlar aynı sonuca yakınsasa da bu bir yerel optimumdur. Tam bir optimal kontrol çözümü (örneğin CasADi ile araç dinamiğiyle birlikte) hâlâ daha kesin olurdu.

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
app.py          # Faz 5: Streamlit web arayüzü
  plot.py       # grafikler
  __main__.py   # komut satırı arayüzü
tests/          # pytest testleri (geometri, optimizasyon, hız profili, hizalama, kalibrasyon; ağ gerektirmez)
```

## Testler

```powershell
python -m pytest
```
