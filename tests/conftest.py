"""Shared fixtures. All data is synthetic; see examples/make_synthetic_data.py."""

import os
import sqlite3
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from examples.make_synthetic_data import LINES, SPECIES, make_spectrum, write_line_database


@pytest.fixture
def synthetic_spectrum():
    return make_spectrum()


@pytest.fixture
def csv_line_db(tmp_path):
    path = tmp_path / "lines.csv"
    write_line_database(path)
    return path


@pytest.fixture
def sqlite_line_db(tmp_path):
    path = tmp_path / "lines.db"
    con = sqlite3.connect(path)
    for element, stage in SPECIES:
        con.execute(f"CREATE TABLE {element}_{stage} (obs_wavelength_air_nm REAL, element TEXT, "
                    "spectrum TEXT, aki REAL, ek_ev REAL, gk INTEGER, intensity_estimate TEXT)")
        con.executemany(f"INSERT INTO {element}_{stage} VALUES (?,?,?,?,?,?,?)",
                        [line for line in LINES if (line[1], line[2]) == (element, stage)])
    con.commit()
    con.close()
    return path
