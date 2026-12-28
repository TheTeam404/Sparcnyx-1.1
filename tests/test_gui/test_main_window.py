"""Drives the real window, without a screen, through the main workflow."""

import numpy as np
import pytest

pytest.importorskip("pytestqt")

from PyQt5.QtWidgets import QFileDialog, QMessageBox

from team404.core.data_models import ProcessingStep
from team404.core.project_manager import ProjectManager

from examples.make_synthetic_data import LINES
from tests.test_core.test_elemental_identifier import MAPPING
from tests.test_core.test_mapping_processor import NX, NY, known_pattern, make_map


@pytest.fixture
def messages(monkeypatch):
    """Records message boxes instead of blocking on them."""
    shown = []
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name,
                            lambda *a, _n=name, **k: shown.append((_n, str(a[2]))) or QMessageBox.Yes)
    return shown


@pytest.fixture
def window(qtbot, messages):
    from team404.gui.main_window import MainWindow
    win = MainWindow(ProjectManager())
    qtbot.addWidget(win)
    win.show()
    win.project_manager.new_project("test")
    yield win
    win.project_manager.close_project(save_if_dirty=False)


def errors(messages):
    return [m for m in messages if m[0] == "critical"]


def write_spectrum(path, wl, y):
    np.savetxt(path, np.column_stack([wl, y]), fmt="%.5f", delimiter="\t")


def test_window_opens_with_all_tabs(window):
    tabs = window.central_tab_widget
    assert [tabs.tabText(i) for i in range(tabs.count())] == [
        "Project & Data", "Preprocessing", "Peak Analysis", "Elemental ID",
        "Quantitative", "2D Mapping", "Chemometrics"]


def test_import_preprocess_find_fit_and_identify(window, qtbot, messages, monkeypatch, tmp_path,
                                                 synthetic_spectrum, sqlite_line_db):
    wl, y, _ = synthetic_spectrum
    path = tmp_path / "synthetic.txt"
    write_spectrum(path, wl, y)
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([str(path)], ""))
    window.project_data_tab._import_spectra()
    spectrum = window.project_manager.get_active_spectrum()
    assert spectrum is not None and spectrum.raw_wavelengths.size == wl.size

    pre = window.preprocessing_tab
    pre.current_pipeline_ui = [ProcessingStep("baseline_als", {"lam": 1e5, "p": 0.01, "niter": 10})]
    pre._apply_pipeline_to_active_spectrum()
    assert np.median(spectrum.intensities) < 20 < np.median(spectrum.raw_intensities)

    peaks_tab = window.peak_analysis_tab
    peaks_tab.detect_prominence_spinbox.setValue(0.1)
    peaks_tab._run_peak_detection()
    assert len(spectrum.peaks) == len(LINES)
    peaks_tab._run_peak_fitting_on_all_detected()
    qtbot.waitUntil(lambda: all(p.is_fitted for p in spectrum.peaks), timeout=20000)
    qtbot.waitUntil(lambda: peaks_tab.fit_thread is None, timeout=5000)

    id_tab = window.elemental_id_tab
    assert id_tab.db_manager.add_database(str(sqlite_line_db), "sqlite", MAPPING)
    id_tab._update_active_db_list()
    id_tab._update_element_filter_list()
    id_tab._run_identification()
    qtbot.waitUntil(lambda: all(p.is_identified for p in spectrum.peaks), timeout=10000)
    qtbot.waitUntil(lambda: id_tab.worker_thread is None, timeout=5000)
    assert id_tab.results_table.rowCount() == len(LINES)
    assert float(id_tab.results_table.item(0, 0).text()) == pytest.approx(LINES[0][0], abs=0.01)
    assert not errors(messages)


def test_map_from_a_folder_of_files(window, qtbot, messages, monkeypatch, tmp_path):
    for s in make_map(with_coords=False):
        write_spectrum(tmp_path / s.filename, s.raw_wavelengths, s.raw_intensities)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(tmp_path))
    tab = window.mapping_tab
    tab._import_map_data_folder()
    tab.map_dim_x_spinbox.setValue(NX)
    tab.map_dim_y_spinbox.setValue(NY)
    tab.coord_filename_pattern_edit.setText(r"x(\d+)_y(\d+)")
    tab._initialize_map_processor()
    tab.map_element_label_edit.setText("Ca II")
    tab.map_target_wl_spinbox.setValue(393.366)
    tab._generate_map()
    qtbot.waitUntil(lambda: "Ca II" in tab.generated_maps, timeout=20000)
    qtbot.waitUntil(lambda: tab.map_gen_thread is None, timeout=5000)
    matrix = tab.generated_maps["Ca II"].intensity_matrix
    assert np.corrcoef(matrix.ravel(), known_pattern().ravel())[0, 1] > 0.99
    tab._on_map_pixel_clicked(2.0, 1.0, 1.0)
    assert not errors(messages)


def test_boltzmann_plot_from_identified_lines(window, messages):
    """Two Ca II lines are enough to check the button-to-plot path."""
    from team404.core.data_models import LIBSpectrum, Peak
    spectrum = LIBSpectrum(np.linspace(390, 400, 100), np.ones(100))
    for (wl, ek, height) in [(393.366, 3.15, 900.0), (396.847, 3.90, 300.0)]:
        spectrum.peaks.append(Peak(wl, height, is_identified=True, identified_elements=[
            {"element": "Ca", "ion_stage": "II", "wavelength_nm": wl, "Aki": 1.4e8, "gk": 4, "Ek_ev": ek}]))
    window.project_manager.add_spectrum_to_project(spectrum)
    window.project_manager.set_active_spectrum(spectrum.spectrum_id)
    tab = window.quantitative_tab
    tab._populate_identified_peaks_table()
    tab.identified_peaks_table.selectAll()
    tab.boltzmann_intensity_key_combo.setCurrentText("Detected Intensity")
    tab._calculate_boltzmann_plot()
    assert "Plasma Temperature" in tab.boltzmann_results_label.text()
    assert not errors(messages)


def test_pca_from_project_spectra(window, qtbot, messages):
    spectra = make_map()[:6]
    for s in spectra:
        window.project_manager.add_spectrum_to_project(s)
    tab = window.chemometrics_tab
    tab._use_project_spectra_for_analysis()
    qtbot.waitUntil(lambda: tab.current_chem_data is not None, timeout=20000)
    assert tab.current_chem_data.shape[0] == 6
    tab.pca_n_components_spinbox.setValue(2)
    tab._run_pca()
    assert tab.results_table_widget.rowCount() == 2
    assert not errors(messages)


def test_dialogs_open(qtbot, messages):
    from team404.gui.dialogs import AboutDialog, ErrorDialog, PreferencesDialog
    for dialog in (AboutDialog(), PreferencesDialog(), ErrorDialog("title", "message", "details")):
        qtbot.addWidget(dialog)
        dialog.show()
