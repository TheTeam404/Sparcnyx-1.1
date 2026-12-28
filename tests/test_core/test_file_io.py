import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from team404.core.data_models import LIBSpectrum
from team404.core.file_io import load_spectrum_from_file
from team404.core.project_manager import ProjectManager


@pytest.mark.parametrize("suffix,delimiter", [(".txt", "\t"), (".csv", ","), (".asc", " ")])
def test_loads_two_column_text(tmp_path, suffix, delimiter):
    wl, y = np.linspace(390, 400, 50), np.arange(50.0)
    path = tmp_path / f"s{suffix}"
    path.write_text("# a comment\n" + "\n".join(f"{a:.4f}{delimiter}{b:.2f}" for a, b in zip(wl, y)))
    loaded_wl, loaded_y, _ = load_spectrum_from_file(str(path))
    assert np.allclose(loaded_wl, wl, atol=1e-3) and np.allclose(loaded_y, y)


def test_project_survives_save_and_load(tmp_path):
    manager = ProjectManager()
    manager.new_project("demo")
    manager.add_spectrum_to_project(LIBSpectrum(np.linspace(390, 400, 20), np.arange(20.0), filename="a.txt"))
    path = tmp_path / "demo.libs_proj"
    assert manager.save_project(str(path))
    other = ProjectManager()
    assert other.load_project(str(path))
    spectrum, = other.get_current_project().spectra.values()
    assert spectrum.filename == "a.txt" and np.allclose(spectrum.raw_intensities, np.arange(20.0))


def test_core_only_imports_listed_requirements():
    """file_io used to import a package that requirements.txt does not install."""
    code = ("import sys; sys.modules['typing_extensions'] = None; "
            "import team404.core.file_io")
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, "-c", code], cwd=root, check=True, capture_output=True)


def test_loads_a_map_from_hdf5(tmp_path):
    h5py = pytest.importorskip("h5py")
    from team404.core.file_io import load_mapping_data_from_hdf5
    path = tmp_path / "map.h5"
    wl = np.linspace(390, 400, 50)
    data = np.arange(6 * 50.0).reshape(6, 50)
    with h5py.File(path, "w") as f:
        base = f.create_group("measurements/Measurement_1")
        base["libs/calibration"] = wl
        base["libs/data"] = data
        base["libs/metadata/X_pos"] = np.tile([0.0, 0.1, 0.2], 2)
        base["libs/metadata/Y_pos"] = np.repeat([0.0, 0.1], 3)
        base["global_metadata/xPosCount"] = [3]
        base["global_metadata/yPosCount"] = [2]
    spectra, shape = load_mapping_data_from_hdf5(str(path))
    assert shape == (3, 2) and len(spectra) == 6
    assert np.allclose(spectra[4].raw_intensities, data[4])
    assert (spectra[4].x_coord, spectra[4].y_coord) == (0.1, 0.1)
