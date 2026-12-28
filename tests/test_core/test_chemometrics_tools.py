"""Chemometrics on synthetic spectra from two made-up materials."""

import numpy as np
import pytest

from team404.core import chemometrics_tools as chem

from examples.make_synthetic_data import gaussian


@pytest.fixture(scope="module")
def two_materials():
    """30 spectra. Class 'a' is rich in Ca, class 'b' in Al; Ca content varies in both."""
    rng = np.random.default_rng(5)
    wl = np.linspace(391.0, 398.0, 281)
    labels = np.array(["a", "b"] * 15)
    calcium = np.where(labels == "a", 500, 200) + rng.uniform(-80, 80, labels.size)
    aluminium = np.where(labels == "a", 100, 400) + rng.uniform(-20, 20, labels.size)
    matrix = np.array([gaussian(wl, 393.366, c) + gaussian(wl, 396.152, a) + rng.normal(0, 3, wl.size)
                       for c, a in zip(calcium, aluminium)])
    return wl, matrix, labels, calcium


def test_pca_separates_the_two_materials(two_materials):
    _, matrix, labels, _ = two_materials
    model, scores, loadings, ratio = chem.perform_pca(matrix, n_components=3, scale_data=False)
    assert scores.shape == (30, 3) and loadings.shape == (3, 281)
    assert ratio[0] > 0.8
    a, b = scores[labels == "a", 0], scores[labels == "b", 0]
    assert a.max() < b.min() or b.max() < a.min()


def test_pls_predicts_calcium_content(two_materials):
    _, matrix, _, calcium = two_materials
    result = chem.perform_pls_regression(matrix, calcium, n_components=2, scale_data=False, cross_validate=True)
    assert result["r2_cv"] > 0.98


def test_pls_finds_nothing_in_random_targets(two_materials):
    _, matrix, _, _ = two_materials
    target = np.random.default_rng(1).normal(size=30)
    result = chem.perform_pls_regression(matrix, target, n_components=2, scale_data=False, cross_validate=True)
    assert result["r2_cv"] < 0.3


@pytest.mark.parametrize("model", ["lda", "svm", "knn", "randomforest"])
def test_classifiers_tell_the_materials_apart(two_materials, model):
    _, matrix, labels, _ = two_materials
    result = chem.train_classifier_model(matrix, labels, model, test_size=0.3, random_state=0)
    assert result["accuracy"] >= 0.8
    assert result["confusion_matrix"].sum() == 9


@pytest.mark.parametrize("norm", [None, "snv", "msc", "max", "area"])
def test_preparation_puts_spectra_on_one_axis(two_materials, norm):
    wl, matrix, _, _ = two_materials
    spectra = [(wl, matrix[0]), (wl[::2], matrix[1][::2])]
    data, axis = chem._preprocess_spectra_for_chemometrics(
        spectra, interpolation_step_nm=0.05, baseline_method=None, normalization_method=norm)
    assert data.shape == (2, axis.size) and np.all(np.isfinite(data))
