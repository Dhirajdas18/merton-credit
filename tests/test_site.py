import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from mdd.reports import dd_from_market
from mdd.site import build_html


def _html():
    return build_html({"model": json.loads(Path("docs/data/model.json").read_text()),
         "test": json.loads(Path("docs/data/test.json").read_text()),
         "lead": json.loads(Path("docs/data/lead.json").read_text()),
         "variants": json.loads(Path("docs/data/variants.json").read_text()),
         "filter": json.loads(Path("docs/data/filter.json").read_text())})


def test_site_builds():
    html = _html()
    assert "Credit lab" in html and "Distance to default calculator" in html
    assert "warn earlier than prices" in html and "Warnings before the fall" in html
    assert "By kind of collapse" in html and "A crash filter" in html
    assert "What to use" in html
    assert ("quant" + "-lab") not in html.lower() and "$mcz" not in html


def test_calculator_matches_python_in_node(tmp_path):
    if not shutil.which("node"):
        pytest.skip("node not installed")
    rng = np.random.default_rng(0)
    cases = []
    for _ in range(20):
        E, sE = float(rng.uniform(100, 1e5)), float(rng.uniform(0.15, 1.2))
        D, r = float(E * rng.uniform(0.02, 6)), float(rng.uniform(0.02, 0.1))
        cases.append({"E": E, "sE": sE, "D": D, "r": r, **dd_from_market(E, sE, D, r, 1.0)})
    js = re.search(r'<script id="mdd-math">(.*?)</script>', _html(), re.S).group(1)
    f = tmp_path / "check.js"
    f.write_text("globalThis.window = globalThis;\n" + js + f"\nconst C = {json.dumps(cases)};\n"
                 "console.log(JSON.stringify(C.map((c) => mddSolve(c.E, c.sE, c.D, c.r))));")
    got = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True,
                                    check=True).stdout)
    for c, g in zip(cases, got, strict=True):
        assert g["dd"] == pytest.approx(c["dd"], abs=1e-6)
        assert g["V"] == pytest.approx(c["V"], rel=1e-8)
