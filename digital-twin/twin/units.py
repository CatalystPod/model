"""Closed UCUM subset. A code missing here is rejected, never guessed."""

# code: (dimension, factor to SI-coherent, offset)
UNITS = {
    "1": ("ratio", 1, 0), "%": ("ratio", 0.01, 0), "{count}": ("count", 1, 0),
    "m": ("length", 1, 0), "mm": ("length", 1e-3, 0), "[in_i]": ("length", 0.0254, 0),
    "kg": ("mass", 1, 0), "g": ("mass", 1e-3, 0),
    "s": ("time", 1, 0), "ms": ("time", 1e-3, 0), "min": ("time", 60, 0), "h": ("time", 3600, 0),
    "K": ("temperature", 1, 0), "Cel": ("temperature", 1, 273.15), "[degF]": ("temperature", 5 / 9, 459.67 * 5 / 9),
    "Pa": ("pressure", 1, 0), "kPa": ("pressure", 1e3, 0), "bar": ("pressure", 1e5, 0),
    "L/min": ("volume_flow", 1e-3 / 60, 0), "m3/h": ("volume_flow", 1 / 3600, 0),
    "V": ("voltage", 1, 0), "A": ("current", 1, 0), "mA": ("current", 1e-3, 0), "Ohm": ("resistance", 1, 0),
    "W": ("active_power", 1, 0), "kW": ("active_power", 1e3, 0), "V.A": ("apparent_power", 1, 0), "kV.A": ("apparent_power", 1e3, 0),
    "J": ("energy", 1, 0), "W.h": ("energy", 3600, 0), "kW.h": ("energy", 3.6e6, 0), "Hz": ("frequency", 1, 0),
    "K-1": ("per_temperature", 1, 0), "W/K": ("thermal_conductance", 1, 0), "kW/K": ("thermal_conductance", 1e3, 0),
    "MJ/K": ("heat_capacity", 1e6, 0), "kJ/K": ("heat_capacity", 1e3, 0),
}


def dimension(code):
    if code not in UNITS:
        raise ValueError(f"unknown unit {code!r}")
    return UNITS[code][0]


def convert(value, src, dst):
    """Absolute conversion. kW and kV.A are different dimensions on purpose."""
    if dimension(src) != dimension(dst):
        raise ValueError(f"{src} and {dst} measure different things")
    _, fs, os_ = UNITS[src]
    _, fd, od = UNITS[dst]
    return (value * fs + os_ - od) / fd
