"""Offline checks for the tools used in the CPU pipeline."""

import sqlite3
from contextlib import closing

import requests
from bs4 import BeautifulSoup


def test_parse_sample_listing():
    response = requests.Response()
    response.status_code = 200
    response._content = b'<a href="/cpu/5600">Ryzen 5 5600</a>'
    page = BeautifulSoup(response.content, "html.parser")
    assert page.select_one("a[href]").get_text(strip=True) == "Ryzen 5 5600"


def test_sqlite_available():
    with closing(sqlite3.connect(":memory:")) as db:
        assert db.execute("SELECT 1").fetchone() == (1,)
