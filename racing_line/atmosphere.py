"""Pist rakimi ve hava yogunlugu.

Bastirma kuvveti ve hava direnci hava yogunluguyla (rho) orantilidir. Deniz
seviyesinde rho = 1.225 kg/m^3; Mexico City'de (2240 m) ~%22 daha dusuktur:
araclar en yuksek bastirma ayariyla bile Monaco'dakinden az bastirma uretir,
ama duzluklerde daha az direncle karsilasir.

Standart atmosfer (ISA, troposfer, 15 C deniz seviyesi):
    rho(h) = 1.225 * (1 - 2.25577e-5 h) ^ 4.25588

Sicaklik etkisi yok sayilir. Motor gucu degistirilmez: turbo, ince havayi
buyuk olcude telafi eder (turbo daha hizli doner).

Takim araclari ve f1_2025 profili deniz seviyesi yogunluguyla kalibre edildi;
kalibrasyon pistlerinin cogu alcaktir (Monza ~180 m, Suzuka ~45 m), Spa (~420 m)
haric. Bu yuzden rakim etkisi kalibre parametrelerin USTUNE eklenir.
"""

from __future__ import annotations

from .vehicle import RHO

# Yaklasik pist rakimlari [m] (pist anahtari, " 2025" eki olmadan).
TRACK_ELEVATION = {
    "Melbourne": 10, "Shanghai": 5, "Suzuka": 45, "Sakhir": 10, "Jeddah": 15, "Miami": 2,
    "Imola": 40, "Monaco": 10, "Catalunya": 110, "Montreal": 15, "Spielberg": 680,
    "Silverstone": 150, "Spa": 420, "Budapest": 250, "Zandvoort": 5, "Monza": 180, "Baku": 0,
    "Singapore": 15, "Austin": 160, "MexicoCity": 2240, "SaoPaulo": 760, "LasVegas": 610,
    "Lusail": 10, "YasMarina": 5,
    # Yalnizca TUMFTM klasikleri
    "BrandsHatch": 100, "Hockenheim": 105, "IMS": 220, "MoscowRaceway": 200, "Norisring": 320,
    "Nuerburgring": 620, "Oschersleben": 90, "Sepang": 20, "Sochi": 5,
}


def air_density(elevation: float) -> float:
    """Standart atmosferde rakima gore hava yogunlugu [kg/m^3]."""
    return RHO * (1.0 - 2.25577e-5 * elevation) ** 4.25588


def track_elevation(track_name: str) -> float:
    key = track_name.removesuffix(" 2025")
    return float(TRACK_ELEVATION.get(key, 0.0))


def track_density(track_name: str) -> float:
    return air_density(track_elevation(track_name))
