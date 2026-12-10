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

## Faz 4-5: `F1 2025 (kalibre)` ile tur sureleri (mu=2.363, ClA=2.62, CdA=0.85, P=423 kW)
| Pist | Rol | Gercek pole | Min egrilik | Min zaman | Hiz RMSE km/h (egrilik / zaman) |
|------|------|------|------|------|------|
| Monza | kalibrasyon | 1:18.792 | 1:20.926 (+2.13 s) | 1:18.388 (-0.40 s) | 18.5 / 17.3 |
| Spa | kalibrasyon | 1:40.562 | 1:44.140 (+3.58 s) | 1:40.357 (-0.20 s) | 17.2 / 14.6 |
| Suzuka | kalibrasyon | 1:26.983 | 1:28.328 (+1.35 s) | 1:24.907 (-2.08 s) | 17.4 / 16.0 |
| Silverstone | test | 1:24.892 | 1:26.559 (+1.67 s) | 1:23.138 (-1.75 s) | 20.7 / 16.8 |
| Budapest | test | 1:14.890 | 1:17.435 (+2.54 s) | 1:14.035 (-0.86 s) | 17.5 / 16.8 |
| Austin | test | 1:32.510 | 1:33.756 (+1.25 s) | 1:29.821 (-2.69 s) | 22.5 / 19.1 |

## Faz 5: Minimum zaman (10 m dugum, 3 baslangic)
| Pist | Min egrilik | Min zaman | Kazanc | Yayilim | Gercek cizgiye sapma | Sure |
|------|------|------|------|------|------|------|
| Monza | 1:20.926 | 1:18.388 | 2.54 s | 0.01 s | 1.18 -> 1.34 m | ~18 s |
| Spa | 1:44.140 | 1:40.357 | 3.78 s | 0.02 s | 1.67 -> 1.41 m | ~23 s |
| Suzuka | 1:28.328 | 1:24.907 | 3.42 s | 0.03 s | 2.60 -> 2.11 m | ~17 s |
| Silverstone | 1:26.559 | 1:23.138 | 3.42 s | 0.02 s | 2.13 -> 1.93 m | ~19 s |

_Toplam sure: 208 s_
