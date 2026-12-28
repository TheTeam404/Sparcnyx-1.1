# SpectraMapper Pro

Desktop software for analysing Laser-Induced Breakdown Spectroscopy (LIBS) spectra, by Team404: Raj Pandya, Soham Panchal and Megh Raval. It is written in Python with PyQt5.

Version 0.1.0-alpha. It is a student project and still in development.

## What works today

Everything here is covered by the automated tests, using synthetic spectra. It has not been checked for accuracy on real samples.

* **Import** of two-column text spectra (`.txt`, `.csv`, `.asc`), and saving and loading projects.
* **Preprocessing:** baseline correction (asymmetric least squares, polynomial), smoothing (Savitzky-Golay, moving average, median, Gaussian), spike removal with a median filter, and normalisation (maximum, area, SNV). Wavelet denoising needs the optional `pywavelets` package.
* **Peaks:** detection with SciPy, and Voigt fits that give position, height, width and area.
* **Element matching** of peaks against one or more line databases you supply, as SQLite or CSV files. You choose which column is which.
* **Boltzmann plot** for plasma temperature. It assumes local thermodynamic equilibrium and optically thin lines.
* **2D element maps** from a folder of spectra, using peak height, peak area or a Voigt fit. Maps in one HDF5 layout also load, with the optional `h5py` package.
* **Chemometrics** with scikit-learn: PCA, PLS regression, and LDA, SVM, k-NN and random forest classifiers.

## Known limits

* The online NIST search needs the optional `astroquery` package. It has not been checked against the live NIST server.
* PLS cross-validation scales the whole data set before splitting it, so its scores can be slightly optimistic.
* The tests for a vector-space element recogniser are skipped, because that module is not in this repository yet.
* The mapping tab does not subtract the background, so map values include it. The code can do it (`MappingProcessor` with a `baseline_als` step), but the tab has no control for it yet.
* For a map, name files with their position and give the pattern, for example `x(\d+)_y(\d+)`. Without a pattern, files are placed in alphabetical order, so `map_10` comes before `map_2`.
* Wavelengths are compared as they are. Use the same convention, air or vacuum, for your spectra and your line database.
* Baseline settings depend on how many points your spectrum has, so check the preview.

## Planned

Vector-space element recognition, Saha-Boltzmann plots, calibration curves, and more baseline methods (rubberband, SNIP).

## Install and run

You need Python 3.9 or newer.

```bash
git clone https://github.com/TheTeam404/Sparcnyx-1.1.git
cd Sparcnyx-1.1
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
python team404/main.py
```

## Try it with example data

```bash
python examples/make_synthetic_data.py
```

This writes a synthetic spectrum, a small map and a matching line database to `examples/synthetic_data/`. Then, in the app:

1. **File > New Project**, and import `spectrum.txt` in the Project & Data tab.
2. In Preprocessing, add the ALS baseline step and apply it.
3. In Peak Analysis, detect peaks. You should get seven.
4. In Elemental ID, add `lines.csv` as a database, match its columns in the dialog, and identify the peaks as Mg, Ca and Al.
5. In 2D Mapping, import the `map` folder, set 12 x 8 points and the pattern `x(\d+)_y(\d+)`, and make a map at 393.366 nm. A bright rectangle should appear.

## Line database format

A CSV file, or an SQLite file with one table per element and ion stage, such as `Ca_II`. It needs a wavelength, an element and an ion stage column. Boltzmann plots also need Aki, the upper energy in eV and the upper statistical weight. No database is included.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The guides in `docs/` describe the full design, including parts that are only planned.

## Licence

No licence has been chosen yet. Please ask the authors before reusing the code.
