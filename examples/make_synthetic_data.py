"""Make a synthetic LIBS data set, so the app can be tried without real samples.

    python examples/make_synthetic_data.py

This writes to examples/synthetic_data/:
  spectrum.txt   one spectrum: known lines on a curved background, with noise
  map/           a 12 x 8 map with a bright rectangle in Ca II at 393.366 nm
  line_database/ the matching line list, as CSV files

Nothing here is a measurement. The wavelengths are those of well-known lines;
the transition data and intensities are round numbers chosen for testing.
"""

import csv
from pathlib import Path

import numpy as np

COLUMNS = ["obs_wavelength_air_nm", "element", "spectrum", "aki", "ek_ev", "gk", "intensity_estimate"]
LINES = [
    # wavelength, element, stage, Aki, Ek (eV), gk, relative intensity
    (279.553, "Mg", "II", 2.6e8, 4.43, 4, 1000),
    (285.213, "Mg", "I", 5.0e8, 4.35, 3, 600),
    (393.366, "Ca", "II", 1.4e8, 3.15, 4, 900),
    (394.401, "Al", "I", 5.0e7, 3.14, 2, 300),
    (396.152, "Al", "I", 9.9e7, 3.14, 2, 550),
    (396.847, "Ca", "II", 1.4e8, 3.12, 2, 500),
    (422.673, "Ca", "I", 2.2e8, 2.93, 3, 700),
]
SPECIES = sorted({(line[1], line[2]) for line in LINES})


def gaussian(wavelengths, center, height, sigma=0.08):
    return height * np.exp(-0.5 * ((wavelengths - center) / sigma) ** 2)


def curved_baseline(wavelengths):
    """Smooth, broad background like a plasma continuum."""
    t = (wavelengths - wavelengths[0]) / (wavelengths[-1] - wavelengths[0])
    return 200.0 + 150.0 * np.sin(np.pi * t) + 80.0 * t


def make_spectrum(seed=404):
    """Returns wavelengths, intensities and the true baseline."""
    wavelengths = np.linspace(275.0, 430.0, 2584)  # 0.06 nm per point
    baseline = curved_baseline(wavelengths)
    signal = sum(gaussian(wavelengths, line[0], line[6]) for line in LINES)
    noise = np.random.default_rng(seed).normal(0.0, 3.0, wavelengths.size)
    return wavelengths, baseline + signal + noise, baseline


def map_pattern(nx, ny):
    """Line height at each point: a bright rectangle on a left-to-right ramp."""
    pattern = 100.0 + 20.0 * np.arange(nx)[None, :] * np.ones((ny, 1))
    pattern[ny // 4:ny // 4 + ny // 2, nx // 3:nx // 3 + nx // 3] += 400.0
    return pattern


def make_map(nx, ny, seed=7):
    """Yields x, y, wavelengths, intensities for each point, row by row."""
    rng = np.random.default_rng(seed)
    wavelengths = np.linspace(391.0, 398.0, 281)
    pattern = map_pattern(nx, ny)
    for y in range(ny):
        for x in range(nx):
            yield x, y, wavelengths, (curved_baseline(wavelengths) + gaussian(wavelengths, 393.366, pattern[y, x])
                                      + rng.normal(0.0, 1.0, wavelengths.size))


def write_line_database(root):
    for element, stage in SPECIES:
        folder = Path(root) / element
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / f"{element}_{stage}.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            writer.writerows(line for line in LINES if (line[1], line[2]) == (element, stage))


def write_spectrum(path, wavelengths, intensities):
    np.savetxt(path, np.column_stack([wavelengths, intensities]), fmt="%.4f", delimiter="\t",
               header="Synthetic LIBS data, not a measurement\nWavelength (nm)\tIntensity (a.u.)")


def main():
    out = Path(__file__).resolve().parent / "synthetic_data"
    (out / "map").mkdir(parents=True, exist_ok=True)
    wavelengths, intensities, _ = make_spectrum()
    write_spectrum(out / "spectrum.txt", wavelengths, intensities)
    for x, y, wl, inten in make_map(12, 8):
        write_spectrum(out / "map" / f"map_x{x}_y{y}.txt", wl, inten)
    write_line_database(out / "line_database")
    print(f"Wrote synthetic data to {out}")


if __name__ == "__main__":
    main()
