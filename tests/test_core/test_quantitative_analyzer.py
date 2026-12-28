import numpy as np
import pytest

from team404.core.quantitative_analyzer import BoltzmannLinePoint, K_B_EV, QuantitativeAnalyzer


@pytest.mark.parametrize("temperature", [8000.0, 12000.0])
def test_boltzmann_plot_recovers_a_known_temperature(temperature):
    points = []
    for ek, gk, aki, wl in [(3.0, 5, 1e7, 370.0), (4.1, 7, 5e7, 404.0), (5.2, 3, 2e7, 438.0), (6.5, 9, 8e7, 495.0)]:
        intensity = 1e6 * gk * aki / wl * np.exp(-ek / (K_B_EV * temperature))
        points.append(BoltzmannLinePoint(intensity=intensity, wavelength_nm=wl, Aki=aki, gk=gk, Ek=ek))
    result = QuantitativeAnalyzer().calculate_boltzmann_plot(points, energy_unit="ev")
    assert result["temperature_k"] == pytest.approx(temperature, rel=1e-3)
