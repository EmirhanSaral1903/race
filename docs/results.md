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

## Faz 4-5: `F1 2025 (kalibre)` ile tur sureleri (mu=2.427, ClA=2.58, CdA=1.50, P=630 kW, DRS x0.76, fren x1.06, cekis x0.36)
| Pist | Rol | Gercek pole | Min egrilik | Min zaman | Hiz RMSE km/h (egrilik / zaman) |
|------|------|------|------|------|------|
| Monza | kalibrasyon | 1:18.792 | 1:20.084 (+1.29 s) | 1:18.142 (-0.65 s) | 14.8 / 14.1 |
| Spa | kalibrasyon | 1:40.562 | 1:44.305 (+3.74 s) | 1:41.572 (+1.01 s) | 13.6 / 8.9 |
| Suzuka | kalibrasyon | 1:26.983 | 1:28.366 (+1.38 s) | 1:25.446 (-1.54 s) | 15.4 / 11.4 |
| Silverstone | test | 1:24.892 | 1:26.234 (+1.34 s) | 1:23.556 (-1.34 s) | 17.3 / 10.6 |
| Budapest | test | 1:14.890 | 1:17.397 (+2.51 s) | 1:14.893 (+0.00 s) | 15.2 / 10.8 |
| Austin | test | 1:32.510 | 1:33.979 (+1.47 s) | 1:30.981 (-1.53 s) | 18.4 / 12.0 |

## Faz 5: Minimum zaman (10 m dugum, 3 baslangic)
| Pist | Min egrilik | Min zaman | Kazanc | Yayilim | Gercek cizgiye sapma | Sure |
|------|------|------|------|------|------|------|
| Monza | 1:20.084 | 1:18.142 | 1.94 s | 0.00 s | 1.18 -> 1.49 m | ~96 s |
| Spa | 1:44.305 | 1:41.572 | 2.73 s | 0.04 s | 1.67 -> 1.68 m | ~115 s |
| Suzuka | 1:28.366 | 1:25.446 | 2.92 s | 0.00 s | 2.60 -> 2.09 m | ~93 s |
| Silverstone | 1:26.234 | 1:23.556 | 2.68 s | 0.00 s | 2.13 -> 1.90 m | ~27 s |

## Zaman farki: modelin en cok kazandigi / kaybettigi viraj bolumu (min-zaman cizgisi)
Parantez icinde viraj minimum hizi: model / gercek.

| Pist | Viraj bolumu | En cok kazandigi | En cok kaybettigi |
|------|------|------|------|
| Monza | 6 | V2 @ 2146 m: +0.96 s (154 / 113 km/h) | V4 @ 2838 m: -0.22 s (187 / 190 km/h) |
| Spa | 6 | V6 @ 6773 m: +0.57 s (86 / 75 km/h) | V2 @ 2434 m: -0.69 s (154 / 174 km/h) |
| Suzuka | 7 | V6 @ 3962 m: +0.58 s (189 / 186 km/h) | V1 @ 832 m: -0.24 s (165 / 178 km/h) |
| Silverstone | 6 | V6 @ 5486 m: +0.85 s (131 / 106 km/h) | V2 @ 1992 m: -0.29 s (169 / 180 km/h) |
| Budapest | 10 | V1 @ 612 m: +0.27 s (102 / 98 km/h) | V3 @ 1828 m: -0.37 s (210 / 249 km/h) |
| Austin | 9 | V4 @ 2536 m: +0.56 s (89 / 81 km/h) | V8 @ 5030 m: -0.02 s (220 / 218 km/h) |

_Toplam sure: 739 s_
