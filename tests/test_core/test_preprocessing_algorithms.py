import numpy as np
import pytest

from team404.core import preprocessing_algorithms as pre
from team404.core.data_models import LIBSpectrum, ProcessingStep
from team404.core.mapping_processor import _apply_baseline_als
from team404.core.spectrum_handler import SpectrumProcessor

from examples.make_synthetic_data import curved_baseline, gaussian


def _small_spectrum():
    wl = np.linspace(390.0, 400.0, 500)
    baseline = curved_baseline(wl)
    return wl, baseline + gaussian(wl, 393.366, 900) + gaussian(wl, 396.847, 500), baseline


def test_baseline_als_recovers_a_curved_baseline():
    _, y, true_baseline = _small_spectrum()
    corrected, baseline = pre.baseline_als(y, lam=1e5, p=0.001, niter=20)
    assert corrected.shape == baseline.shape == y.shape
    assert np.allclose(corrected + baseline, y)
    assert np.max(np.abs(baseline - true_baseline)) < 15  # peaks are 500 to 900 high
    assert corrected.max() == pytest.approx(900, rel=0.03)


def test_mapping_baseline_als_removes_a_curved_baseline():
    _, y, true_baseline = _small_spectrum()
    corrected = _apply_baseline_als(y, **{"lambda": 1e5, "p": 0.001, "niter": 20})
    assert np.max(np.abs((y - corrected) - true_baseline)) < 15


def test_baseline_als_keeps_a_straight_line():
    """The smoothness term is zero for a straight line, so the fit is exact."""
    y = np.linspace(10.0, 50.0, 200)
    corrected, _ = pre.baseline_als(y)
    assert np.allclose(corrected, 0, atol=1e-6)


def test_baseline_als_matches_the_textbook_equations():
    """Same answer as solving (W + lam D'D) z = W y with ordinary dense matrices."""
    _, y, _ = _small_spectrum()
    lam, p, n = 1e4, 0.01, 5
    d = np.diff(np.eye(y.size), 2, axis=0)
    w = np.ones(y.size)
    for _ in range(n):
        z = np.linalg.solve(np.diag(w) + lam * d.T @ d, w * y)
        w = np.where(y > z, p, 1 - p)
    _, baseline = pre.baseline_als(y, lam=lam, p=p, niter=n, tol=1e-15)
    assert np.allclose(baseline, z, rtol=1e-6)


def test_baseline_als_handles_a_long_spectrum():
    """With dense matrices this size needed tens of gigabytes."""
    wl = np.linspace(200.0, 900.0, 40000)
    corrected, _ = pre.baseline_als(curved_baseline(wl), lam=1e7, p=0.01)
    assert np.max(np.abs(corrected)) < 5


def test_normalize_to_area_gives_unit_area():
    wl, y, _ = _small_spectrum()
    out = pre.normalize_to_area(y, wavelengths=wl)
    area = np.sum((out[1:] + out[:-1]) / 2 * np.diff(wl))
    assert area == pytest.approx(1.0)


@pytest.mark.parametrize("name", [n for n in pre.PROCESSING_FUNCTION_REGISTRY if n != "normalize_msc"])
def test_every_step_runs_in_a_pipeline(name):
    wl, y, _ = _small_spectrum()
    spectrum = LIBSpectrum(wl, y)
    assert SpectrumProcessor().apply_pipeline(spectrum, [ProcessingStep(name)])
    assert spectrum.intensities.shape == y.shape
    assert np.all(np.isfinite(spectrum.intensities))
    assert np.array_equal(spectrum.raw_intensities, y)
