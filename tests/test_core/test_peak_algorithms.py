import numpy as np
import pytest

from team404.core.data_models import Peak
from team404.core.peak_algorithms import detect_peaks_scipy, fit_peak_voigt
from team404.core.preprocessing_algorithms import baseline_als

from examples.make_synthetic_data import LINES, gaussian


def test_finds_exactly_the_known_lines(synthetic_spectrum):
    wl, y, _ = synthetic_spectrum
    corrected, _ = baseline_als(y, lam=1e5, p=0.01)
    peaks = detect_peaks_scipy(wl, corrected, {"prominence": 0.1, "distance": 5})
    found = sorted(p.detected_wavelength_nm for p in peaks)
    assert found == pytest.approx(sorted(l[0] for l in LINES), abs=0.06)


def test_voigt_fit_recovers_position_height_and_area():
    wl = np.linspace(392.0, 395.0, 301)
    sigma = 0.08
    y = gaussian(wl, 393.366, 900, sigma) + 20
    peak = Peak(detected_wavelength_nm=393.37, detected_intensity=float(y.max()))
    assert fit_peak_voigt(peak, wl, y, fit_window_nm=2.0)
    assert peak.fitted_wavelength_nm == pytest.approx(393.366, abs=0.005)
    assert peak.fitted_amplitude == pytest.approx(900, rel=0.02)
    assert peak.peak_area == pytest.approx(900 * sigma * np.sqrt(2 * np.pi), rel=0.03)
    assert peak.fit_r_squared > 0.999
