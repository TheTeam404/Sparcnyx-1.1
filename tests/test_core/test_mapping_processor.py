import numpy as np
import pytest

from team404.core.data_models import LIBSpectrum, ProcessingStep
from team404.core.mapping_processor import MappingProcessor

from examples.make_synthetic_data import make_map as synthetic_map, map_pattern

NX, NY = 6, 4


def known_pattern():
    return map_pattern(NX, NY)


def make_map(with_coords=True, order=None):
    spectra = [LIBSpectrum(wl, inten, filename=f"map_x{x}_y{y}.txt",
                           x_coord=float(x) if with_coords else None,
                           y_coord=float(y) if with_coords else None)
               for x, y, wl, inten in synthetic_map(NX, NY)]
    return spectra if order is None else [spectra[i] for i in order]


# 281 points across a strongly curved background need a softer baseline than the default.
PIPELINE = [ProcessingStep("baseline_als", {"lambda": 1e3, "p": 0.001, "niter": 20})]


@pytest.mark.parametrize("method,params", [
    ("peak_height", {}),
    ("peak_area", {"integration_window_nm": 0.6}),
    ("voigt_fit", {"fit_metric": "area", "fit_window_nm_map": 1.5}),
])
def test_map_reproduces_the_known_pattern(method, params):
    processor = MappingProcessor(make_map(), (NX, NY), preprocessing_pipeline=PIPELINE)
    result = processor.generate_elemental_map("Ca II", 393.366, method, params)
    assert result.intensity_matrix.shape == (NY, NX)
    assert np.corrcoef(result.intensity_matrix.ravel(), known_pattern().ravel())[0, 1] > 0.999
    if method == "peak_height":
        assert np.allclose(result.intensity_matrix, known_pattern(), rtol=0.05)


def test_map_remembers_how_it_was_made():
    processor = MappingProcessor(make_map(), (NX, NY))
    result = processor.generate_elemental_map("Ca II", 393.366, "peak_area", {"integration_window_nm": 0.4})
    assert result.target_wavelength_nm == 393.366
    assert result.quantification_method == "peak_area"
    assert result.quant_params == {"integration_window_nm": 0.4}


def test_coordinates_from_file_names_do_not_depend_on_file_order():
    order = np.random.default_rng(1).permutation(NX * NY)
    processor = MappingProcessor(make_map(False, order), (NX, NY), preprocessing_pipeline=PIPELINE,
                                 filename_coord_pattern=r"x(\d+)_y(\d+)")
    result = processor.generate_elemental_map("Ca II", 393.366, "peak_height")
    assert np.corrcoef(result.intensity_matrix.ravel(), known_pattern().ravel())[0, 1] > 0.999


def test_bad_file_name_pattern_is_reported():
    with pytest.raises(ValueError):
        MappingProcessor(make_map(False), (NX, NY), filename_coord_pattern=r"row(\d+)_col(\d+)")
    with pytest.raises(ValueError):
        MappingProcessor(make_map(False), (NX, NY), filename_coord_pattern=r"x(\d+")


def test_grid_shape_nearest_spectrum_and_cancel():
    processor = MappingProcessor(make_map(), (NX, NY))
    assert processor.get_map_grid_shape() == (NX, NY)
    nearest = processor.get_spectrum_at_coords(2.2, 0.9)
    assert (nearest.x_coord, nearest.y_coord) == (2.0, 1.0)
    assert processor.generate_elemental_map("Ca II", 393.366, "peak_height",
                                            interruption_check_callback=lambda: True) is None
