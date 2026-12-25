"""CP-K3 screening: seawater heat rejection, auxiliary power and receiving-water effect.

SCREENING ONLY. Lumped steady-state balances with textbook correlations. No vessel
geometry, site or permit condition is implied. Units are SI unless the name says otherwise.
Assumption IDs (K3-Axx) are defined in subsea/K3.md.
Run:  python3 subsea/models/k3_heat.py
"""
from dataclasses import dataclass, replace
import math

G = 9.81


@dataclass(frozen=True)
class Water:
    """Seawater near 35 g/kg and 10-25 degC, constant properties (K3-A01)."""
    rho: float = 1025.0      # kg/m3
    cp: float = 3990.0       # J/kg/K
    k: float = 0.60          # W/m/K
    nu: float = 1.05e-6      # m2/s
    beta: float = 2.2e-4     # 1/K, thermal expansion

    @property
    def alpha(self):
        return self.k / (self.rho * self.cp)

    @property
    def pr(self):
        return self.nu / self.alpha


W = Water()


def h_forced(u, d, w=W):
    """Churchill-Bernstein cross-flow over a cylinder of characteristic length d."""
    re = u * d / w.nu
    if re <= 0:
        return 0.0
    nu = 0.3 + (0.62 * re**0.5 * w.pr**(1/3)) / (1 + (0.4/w.pr)**(2/3))**0.25 \
        * (1 + (re/282000)**(5/8))**(4/5)
    return nu * w.k / d


def h_natural(dt, d, w=W):
    """Churchill-Chu natural convection, horizontal cylinder."""
    if dt <= 0:
        return 0.0
    ra = G * w.beta * dt * d**3 / (w.nu * w.alpha)
    nu = (0.60 + 0.387*ra**(1/6) / (1 + (0.559/w.pr)**(9/16))**(8/27))**2
    return nu * w.k / d


@dataclass(frozen=True)
class Case:
    name: str
    t_sea: float             # degC, ambient far from the module
    current: float           # m/s
    r_foul: float            # m2K/W on the seawater side
    blocked: float = 0.0     # fraction of wetted area lost to growth or sediment
    sea_rise: float = 0.0    # K, local ambient excess (recirculation or poor flushing)


@dataclass(frozen=True)
class Module:
    it_kw: float = 250.0
    house_kw: float = 7.5          # internal controls, conversion loss inside the boundary (K3-A02)
    circ_kw: float = 10.0          # internal fans/pumps moving heat to the wall (K3-A03)
    area_per_kw: float = 1.0       # m2 wetted exchange area per IT kW (K3-A04, swept)
    h_int: float = 500.0           # W/m2K, internal fluid to wall (K3-A05)
    r_wall: float = 3.0e-4         # m2K/W wall plus coating (K3-A06)
    d_char: float = 2.5            # m, characteristic length for the correlation only (K3-A07)
    t_limit: float = 45.0          # degC, internal coolant limit (K3-A08)


def wall_exchange(m: Module, c: Case):
    """Solve internal coolant temperature for a closed-wall exchanger."""
    q = (m.it_kw + m.house_kw + m.circ_kw) * 1e3
    a = m.area_per_kw * m.it_kw * (1 - c.blocked)
    flux = q / a
    hf = h_forced(c.current, m.d_char)
    # Outer film: flux = h(dT)*dT. Larger of forced and natural convection. Bisection.
    lo, hi = 0.0, 5000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if max(hf, h_natural(mid, m.d_char)) * mid < flux:
            lo = mid
        else:
            hi = mid
    film = (lo + hi) / 2
    t_int = c.t_sea + c.sea_rise + film + flux * (c.r_foul + m.r_wall + 1/m.h_int)
    local = c.t_sea + c.sea_rise          # U is referred to the water at the module
    u_tot = flux / (t_int - local)
    q_out = u_tot * a * (t_int - local)
    aux = m.house_kw + m.circ_kw
    return dict(case=c.name, q_kw=q/1e3, q_out_kw=q_out/1e3, residual_kw=(q - q_out)/1e3,
                film_k=film, u=u_tot, t_int=t_int, margin_k=m.t_limit - t_int,
                aux_kw=aux, ppue=(m.it_kw + aux)/m.it_kw, ok=t_int <= m.t_limit)


@dataclass(frozen=True)
class Pumped:
    dt_disch: float = 5.0        # K, discharge above intake (K3-A09, swept; NOT a permitted value)
    dp_clean: float = 60e3       # Pa, total seawater-side head (K3-A10)
    foul_dp: float = 1.0         # multiplier on dp
    flow_frac: float = 1.0       # achieved fraction of the design flow
    eta: float = 0.60            # wire-to-water (K3-A11)
    approach: float = 6.0        # K, coolant above seawater outlet, clean (K3-A12)
    foul_approach: float = 1.0   # multiplier on approach


def pumped(m: Module, c: Case, p: Pumped):
    """Pumped seawater heat exchanger. Pump heat is included in the rejected heat."""
    base = (m.it_kw + m.house_kw + m.circ_kw) * 1e3
    v_design = base / (W.rho * W.cp * p.dt_disch)
    v = v_design * p.flow_frac
    pump = v * p.dp_clean * p.foul_dp / p.eta
    q = base + pump
    dt = q / (W.rho * W.cp * v)
    t_int = c.t_sea + c.sea_rise + dt + p.approach * p.foul_approach
    aux = m.house_kw + m.circ_kw + pump/1e3
    return dict(case=c.name, q_kw=q/1e3, q_out_kw=W.rho*W.cp*v*dt/1e3, flow_m3s=v,
                flow_mgd=v*86400/3.785411784e3, pump_kw=pump/1e3, dt=dt, t_int=t_int,
                margin_k=m.t_limit - t_int, aux_kw=aux, ppue=(m.it_kw + aux)/m.it_kw,
                screen_m2=v/0.1524, ok=t_int <= m.t_limit)


def mixed_rise(q_kw, u, section_m2):
    """Fully mixed excess temperature over a stated flow cross-section."""
    return q_kw*1e3 / (W.rho*W.cp*u*section_m2)


def basin_rise(q_kw, surface_m2, k_surf=30.0):
    """Steady excess of an unflushed basin losing heat only at the surface.
    k_surf, W/m2K, is a bulk surface exchange coefficient (K3-A13)."""
    return q_kw*1e3 / (k_surf*surface_m2)


CASES = [
    Case("clean, temperate, 0.25 m/s", 12, 0.25, 0.0),
    Case("clean, warm season, 0.25 m/s", 25, 0.25, 0.0),
    Case("fouled, warm, 0.10 m/s", 25, 0.10, 8.0e-3, blocked=0.2),
    Case("stagnant, clean, warm", 25, 0.0, 0.0, sea_rise=1.0),
    Case("stagnant, fouled, extreme warm", 30, 0.0, 8.0e-3, blocked=0.2, sea_rise=3.0),
]
PUMPED_STATES = [Pumped(), Pumped(), Pumped(foul_dp=2.0, flow_frac=0.7, foul_approach=1.8),
                 Pumped(), Pumped(foul_dp=2.0, flow_frac=0.7, foul_approach=1.8)]


def min_area_per_kw(m, c):
    """Smallest wetted area per IT kW that holds the coolant limit, or None."""
    lo, hi = 0.01, 200.0
    if not wall_exchange(replace(m, area_per_kw=hi), c)["ok"]:
        return None
    for _ in range(100):
        mid = (lo + hi)/2
        if wall_exchange(replace(m, area_per_kw=mid), c)["ok"]:
            hi = mid
        else:
            lo = mid
    return hi


def main():
    m = Module()
    print("CLOSED WALL  IT=%g kW, %.1f m2/kW" % (m.it_kw, m.area_per_kw))
    print("%-32s %8s %8s %7s %7s %7s %9s %5s" % ("case", "Q kW", "aux kW", "film K", "U", "Tint C", "m2/kW min", "ok"))
    for c in CASES:
        r = wall_exchange(m, c)
        a = min_area_per_kw(m, c)
        print("%-32s %8.1f %8.1f %7.2f %7.1f %7.1f %9s %5s" % (r["case"], r["q_kw"], r["aux_kw"],
              r["film_k"], r["u"], r["t_int"], "none" if a is None else "%.2f" % a, r["ok"]))
    print("\nPUMPED")
    print("%-32s %8s %8s %7s %7s %7s %7s %5s" % ("case", "Q kW", "aux kW", "L/s", "MGD", "dT K", "Tint C", "ok"))
    for c, p in zip(CASES, PUMPED_STATES):
        r = pumped(m, c, p)
        print("%-32s %8.1f %8.1f %7.2f %7.3f %7.2f %7.1f %5s" % (r["case"], r["q_kw"], r["aux_kw"],
              r["flow_m3s"]*1e3, r["flow_mgd"], r["dt"], r["t_int"], r["ok"]))
    q = wall_exchange(m, CASES[0])["q_kw"]
    print("\nRECEIVING WATER, fully mixed rise, K")
    for u in (0.02, 0.1, 0.25):
        print("  u=%.2f m/s:" % u, ", ".join("%g m2 -> %.3f" % (s, mixed_rise(q, u, s)) for s in (10, 50, 250)))
    for ha in (1, 10, 100):
        print("  unflushed basin %g ha -> %.2f K" % (ha, basin_rise(q, ha*1e4)))


if __name__ == "__main__":
    main()
