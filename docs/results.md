# Yeniden uretilen sonuclar

`python scripts/reproduce.py` ciktisi. README'deki tablolar buradan alinir.

## Faz 2: Minimum egrilik
| Pist | kappa^2 orta | kappa^2 yaris | En dar yaricap |
|------|------|------|------|
| Monza | 0.361 | 0.194 (-46%) | 11.0 m -> 20.7 m |
| Spa | 0.604 | 0.424 (-30%) | 11.9 m -> 20.2 m |
| Suzuka | 0.485 | 0.364 (-25%) | 11.9 m -> 20.6 m |

## Faz 3: Tur suresi (minimum egrilik cizgisi)
| Pist | Arac | Orta cizgi | Yaris cizgisi | Kazanc |
|------|------|------|------|------|
| Monza | F1 | 1:26.618 | **1:20.175** | 6.4 s |
| Monza | GT3 | 1:50.738 | **1:43.909** | 6.8 s |
| Monza | Yol araci | 2:26.193 | **2:17.350** | 8.8 s |
| Spa | F1 | 1:54.921 | **1:46.804** | 8.1 s |
| Spa | GT3 | 2:27.495 | **2:19.007** | 8.5 s |
| Suzuka | F1 | 1:38.188 | **1:30.684** | 7.5 s |
| Suzuka | GT3 | 2:05.483 | **1:57.718** | 7.8 s |

Adim yakinsamasi (Monza, F1): 3 m 80.175 s, 1.5 m 80.147 s, fark 0.028 s

## Faz 4: Hizalama
| Pist | RMS | Kapsama | Durum |
|------|------|------|------|
| Suzuka | 1.7 m | 98% | ok |
| Monza | 2.1 m | 96% | ok |
| Budapest | 2.3 m | 97% | ok |
| Spa | 2.4 m | 96% | ok |
| Austin | 3.1 m | 97% | ok |
| Silverstone | 3.7 m | 95% | ok |
| Melbourne | 5.6 m | 92% | UYARI |
| Catalunya | 6.2 m | 95% | UYARI |
| YasMarina | 8.4 m | 85% | UYARI |

## Faz 4-5: `F1 2025 (kalibre)` ile tur sureleri (mu=2.346, ClA=2.61, CdA=0.96, P=446 kW, DRS x0.72)
| Pist | Rol | Gercek pole | Min egrilik | Min zaman | Hiz RMSE km/h (egrilik / zaman) |
|------|------|------|------|------|------|
| Monza | kalibrasyon | 1:18.792 | 1:20.400 (+1.61 s) | 1:18.019 (-0.77 s) | 16.9 / 15.5 |
| Spa | kalibrasyon | 1:40.562 | 1:44.123 (+3.56 s) | 1:40.430 (-0.13 s) | 17.1 / 14.2 |
| Suzuka | kalibrasyon | 1:26.983 | 1:28.175 (+1.19 s) | 1:24.828 (-2.15 s) | 17.1 / 15.4 |
| Silverstone | test | 1:24.892 | 1:26.293 (+1.40 s) | 1:22.961 (-1.93 s) | 20.4 / 16.0 |
| Budapest | test | 1:14.890 | 1:17.126 (+2.24 s) | 1:13.815 (-1.08 s) | 17.5 / 16.5 |
| Austin | test | 1:32.510 | 1:33.215 (+0.71 s) | 1:29.296 (-3.21 s) | 22.6 / 19.1 |

## Faz 5: Minimum zaman (10 m dugum, 3 baslangic)
| Pist | Min egrilik | Min zaman | Kazanc | Yayilim | Gercek cizgiye sapma | Sure |
|------|------|------|------|------|------|------|
| Monza | 1:20.400 | 1:18.019 | 2.38 s | 0.01 s | 1.18 -> 1.34 m | ~19 s |
| Spa | 1:44.123 | 1:40.430 | 3.69 s | 0.05 s | 1.67 -> 1.42 m | ~26 s |
| Suzuka | 1:28.175 | 1:24.828 | 3.35 s | 0.06 s | 2.60 -> 2.12 m | ~19 s |
| Silverstone | 1:26.293 | 1:22.961 | 3.33 s | 0.01 s | 2.13 -> 1.94 m | ~20 s |

## Zaman farki: modelin en cok kazandigi / kaybettigi viraj bolumu (min-zaman cizgisi)
Parantez icinde viraj minimum hizi: model / gercek.

| Pist | Viraj bolumu | En cok kazandigi | En cok kaybettigi |
|------|------|------|------|
| Monza | 6 | V2 @ 2132 m: +0.87 s (145 / 111 km/h) | V4 @ 2808 m: -0.41 s (178 / 190 km/h) |
| Spa | 7 | V7 @ 6775 m: +0.92 s (73 / 75 km/h) | V2 @ 2470 m: -0.47 s (139 / 175 km/h) |
| Suzuka | 7 | V5 @ 2882 m: +0.80 s (64 / 77 km/h) | V1 @ 812 m: -0.24 s (154 / 178 km/h) |
| Silverstone | 6 | V6 @ 5486 m: +1.03 s (123 / 106 km/h) | V2 @ 1968 m: -0.32 s (157 / 183 km/h) |
| Budapest | 10 | V1 @ 616 m: +0.43 s (88 / 98 km/h) | V3 @ 1792 m: -0.41 s (206 / 249 km/h) |
| Austin | 10 | V5 @ 2546 m: +0.82 s (69 / 80 km/h) | V9 @ 4984 m: -0.03 s (214 / 218 km/h) |

_Toplam sure: 162 s_
