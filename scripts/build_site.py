"""Build site/index.html from the committed derived data in docs/data."""

import json
from pathlib import Path

from mdd.site import build_html


def main() -> None:
    d = {"model": json.loads(Path("docs/data/model.json").read_text()),
         "test": json.loads(Path("docs/data/test.json").read_text()),
         "lead": json.loads(Path("docs/data/lead.json").read_text()),
         "variants": json.loads(Path("docs/data/variants.json").read_text()),
         "filter": json.loads(Path("docs/data/filter.json").read_text())}
    out = Path("site/index.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(build_html(d), encoding="utf-8")
    print(f"{out} ({out.stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
