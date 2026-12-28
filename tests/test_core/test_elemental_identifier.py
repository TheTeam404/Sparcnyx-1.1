import threading

import pytest

from team404.core.data_models import ElementalLine
from team404.core.elemental_identifier import ElementalIdentifier
from team404.core.peak_algorithms import detect_peaks_scipy
from team404.core.preprocessing_algorithms import baseline_als
from team404.database.database_manager import DatabaseManager

from examples.make_synthetic_data import LINES

MAPPING = {"wavelength_nm": "obs_wavelength_air_nm", "element": "element", "ion_stage": "spectrum",
           "Aki": "aki", "Ek_ev": "ek_ev", "gk": "gk", "intensity_db_str": "intensity_estimate"}


@pytest.fixture(params=["sqlite", "csv"])
def manager(request):
    path = request.getfixturevalue(f"{request.param}_line_db")
    manager = DatabaseManager()
    assert manager.add_database(str(path), request.param, MAPPING)
    yield manager
    manager.clear_all()


@pytest.fixture
def identifier(manager):
    connector, = manager.connections.values()
    return ElementalIdentifier(connector)


def test_matches_every_synthetic_line_to_its_element(identifier, synthetic_spectrum):
    wl, y, _ = synthetic_spectrum
    corrected, _ = baseline_als(y, lam=1e5, p=0.01)
    peaks = detect_peaks_scipy(wl, corrected, {"prominence": 0.1, "distance": 5})
    identifier.identify_peaks_in_list(peaks, wavelength_tolerance_nm=0.1)
    found = {(m["element"], m["ion_stage"]) for p in peaks for m in p.identified_elements}
    assert all(p.is_identified for p in peaks)
    assert found == {(l[1], l[2]) for l in LINES}


def test_match_carries_the_atomic_data(identifier):
    match, = identifier.identify_single_peak(393.40, 0.1)
    assert match["wavelength_nm"] == pytest.approx(393.366)
    assert match["delta_wavelength_nm"] == pytest.approx(0.034)
    assert (match["Aki"], match["Ek_ev"], match["gk"]) == (1.4e8, 3.15, 4)


@pytest.mark.parametrize("elements,count", [
    (None, 4), (["Ca"], 2), (["Ca II"], 2), (["Al I", "Ca II"], 4), (["Mg II", "Fe"], 0)])
def test_filter_accepts_elements_and_species(manager, elements, count):
    """The element list in the app shows "Ca II"; the database column holds "Ca"."""
    assert len(manager.search_all_databases(395.0, 2.0, elements)) == count


def test_available_species(manager):
    assert manager.get_all_available_elements_stages() == {"Al": ["I"], "Ca": ["I", "II"], "Mg": ["I", "II"]}


def test_works_from_a_background_thread(manager):
    result = []
    thread = threading.Thread(target=lambda: result.extend(manager.search_all_databases(393.366, 0.1)))
    thread.start()
    thread.join()
    assert len(result) == 1


def test_elemental_line_can_be_printed():
    assert "Ca II @ 393.366" in repr(ElementalLine(393.366, "Ca", "II", Aki=1.4e8, Ek_ev=3.15))
    assert "N/A" in repr(ElementalLine(393.366, "Ca", "II"))
