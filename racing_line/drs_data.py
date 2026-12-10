"""2025 siralama pole turlarindan cikarilmis DRS bolgeleri (scripts/make_drs_zones.py uretir).

Her bolge (baslangic, bitis): orta cizgi boyunca pist uzunlugunun kesri.
Bitis < baslangic ise bolge baslangic/bitis cizgisini kesiyor demektir.
"""

DRS_ZONES: dict[str, list[tuple[float, float]]] = {
    'Austin': [(0.5426, 0.6658), (0.9918, 0.1028)],
    'Budapest': [(0.1693, 0.2407), (0.969, 0.1218)],
    'Montreal': [(0.3431, 0.4417), (0.6964, 0.876), (0.9267, 0.0351)],
    'Monza': [(0.0031, 0.1383), (0.5339, 0.6644)],
    'Sakhir': [(0.1904, 0.254), (0.5204, 0.6201), (0.9844, 0.1182)],
    'SaoPaulo': [(0.1903, 0.303), (0.8867, 0.0538)],
    'Silverstone': [(0.222, 0.3176), (0.7157, 0.8413)],
    'Spa': [(0.2327, 0.3328), (0.9841, 0.0417)],
    'Suzuka': [(0.9849, 0.1089)],
    'Zandvoort': [(0.6276, 0.719), (0.8579, 0.0628)],
}
