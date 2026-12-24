"""Faz 3: Nokta-kutle arac modeli.

Arac tek bir nokta olarak modellenir. Hesaba katilan kuvvetler:

- Lastik tutusu (surtunme cemberi): toplam ivme  sqrt(ax^2 + ay^2) <= mu * N / m
- Aerodinamik bastirma kuvveti (downforce): N = m g + 1/2 rho ClA v^2
  -> hiz arttikca tutus artar (F1 araclarini hizli virajlarda guclu kilan sey)
- Hava direnci (drag): F_d = 1/2 rho CdA v^2 -> her zaman yavaslatir
- Motor gucu: itis kuvveti en fazla P / v -> yuksek hizda hizlanmayi sinirlar

Lastik yuk hassasiyeti, agirlik transferi, vites ve frenleme dengesi gibi
etkiler yok sayilir. `f1`, `gt3` ve `road` profilleri YAKLASIKTIR;
`f1_2025` ve takim araclari gercek telemetriye kalibre edilmistir.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

G = 9.81      # yercekimi [m/s^2]
RHO = 1.225   # hava yogunlugu [kg/m^3]


@dataclass(frozen=True)
class Vehicle:
    name: str
    mass: float          # [kg] (surucu + yakit dahil)
    mu: float            # lastik surtunme katsayisi [-]
    power: float         # tekerlege iletilen azami guc [W]
    cl_a: float          # kaldirma katsayisi x on alan [m^2] (bastirma icin pozitif)
    cd_a: float          # surukleme katsayisi x on alan [m^2]
    v_max: float = np.inf  # mekanik azami hiz [m/s]
    drs_factor: float = 1.0  # DRS acikken CdA carpani (1 = DRS yok)
    # Surtunme elipsi: boylamsal (frenleme) tutus = brake_ratio x yanal tutus.
    # Lastikler frenlemede genellikle yanal yondekinden fazla kuvvet tasir.
    brake_ratio: float = 1.0
    # Cekis: hizlanmada kullanilabilen boylamsal tutus orani. Yalnizca arka
    # tekerlekler iter; agirlik dagilimi ve aero dengesiyle ~0.5-0.7 beklenir.
    traction: float = 1.0
    # Hava yogunlugu [kg/m^3]: bastirma ve direnc bununla orantilidir. Deniz
    # seviyesi varsayilan; yuksek pistler icin atmosphere.track_density.
    rho: float = RHO

    def downforce(self, v):
        return 0.5 * self.rho * self.cl_a * v**2

    def drag(self, v):
        return 0.5 * self.rho * self.cd_a * v**2

    def grip(self, v):
        """Hiz v'de lastiklerin saglayabilecegi azami toplam ivme [m/s^2]."""
        return self.mu * (G + self.downforce(v) / self.mass)

    def drag_scale(self, drs: np.ndarray | None) -> np.ndarray | None:
        """DRS bolgeleri maskesinden (N,) noktasal direnc carpani; DRS yoksa None."""
        if drs is None or self.drs_factor == 1.0:
            return None
        return np.where(drs, self.drs_factor, 1.0)

    def with_(self, **changes) -> "Vehicle":
        """Parametreleri degistirilmis bir kopya (orn. yagmur: mu dusuk)."""
        return replace(self, **changes)


VEHICLES: dict[str, Vehicle] = {
    # Modern F1, dusuk-orta bastirma ayari. ~1000 hp, ~800 kg.
    "f1": Vehicle("F1", mass=800, mu=1.7, power=746e3, cl_a=3.5, cd_a=1.3, v_max=97.0),
    # 2025 Monza, Spa ve Suzuka pole turlarinin (OpenF1) hiz verisine ORTAK
    # kalibrasyon: minimum-zaman cizgisi ve parametreler (DRS, frenleme orani ve
    # cekis dahil) donusumlu olarak yeniden bulunur (compare.calibrate_with_min_time).
    # Degerler EFEKTIF parametrelerdir; nokta kutle modeli agirlik transferini
    # bilmedigi icin bunlari telafi ederler.
    "f1_2025": Vehicle("F1 2025 (kalibre)", mass=800, mu=2.427, power=630e3, cl_a=2.58, cd_a=1.50,
                       drs_factor=0.76, brake_ratio=1.06, traction=0.36),
    # GT3 yaris araci (BoP sonrasi tipik degerler).
    "gt3": Vehicle("GT3", mass=1350, mu=1.5, power=370e3, cl_a=2.2, cd_a=1.0),
    # Sportif bir yol araci, yol lastikleri, aero yok.
    "road": Vehicle("Yol araci", mass=1500, mu=1.0, power=150e3, cl_a=0.0, cd_a=0.65),
}
