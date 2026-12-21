"""The Markdown renderers in the browser: only images uploaded to the site load (Wiki, and the SIGs copy of it).

Any other address on the site as an image would make every reader's browser call it in their name, which writes
snoop and audit log entries for them. These tests render with Node and the site's front-end packages, and are skipped
where those aren't installed.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
FRONTEND = ROOT / "frontend"
RENDERERS = [ROOT / "plugins/conduit-wiki/frontend/src/markdown.tsx", ROOT / "plugins/conduit-sigs/frontend/src/markdown.tsx"]
ORIGIN = "https://conduit.example"
IMAGE = "/api/core/images/" + "0123456789abcdef" * 2

pytestmark = pytest.mark.skipif(
    not shutil.which("node") or not (FRONTEND / "node_modules/vite").is_dir() or not (FRONTEND / "node_modules/react-dom").is_dir(),
    reason="needs Node.js and the front end's node_modules",
)


def render(renderer: Path, text: str) -> str:
    proc = subprocess.run(
        ["node", str(Path(__file__).with_name("render_markdown.mjs")), str(FRONTEND), str(renderer), ORIGIN, text],
        capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_NO_WARNINGS": "1"},
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


@pytest.mark.parametrize("renderer", RENDERERS, ids=["wiki", "sigs"])
def test_only_uploaded_site_images_load(renderer):
    html = render(renderer, f"![one]({IMAGE}) ![two]({ORIGIN}{IMAGE})")
    assert html.count(f'<img src="{IMAGE}"') == 2


@pytest.mark.parametrize("renderer", RENDERERS, ids=["wiki", "sigs"])
@pytest.mark.parametrize("src", [
    f"{ORIGIN}/api/sheet/90000001/overview",  # a snooped sheet: the reader would be logged as looking at it
    f"{ORIGIN}/api/p/tickets/tickets/1",
    "/api/sheet/90000001/overview",
    f"{ORIGIN}{IMAGE}?x=1",
    f"{ORIGIN}/api/core/images/{'0' * 31}",
    "https://elsewhere.example/pixel.png",
    "//elsewhere.example/pixel.png",
])
def test_other_addresses_are_not_loaded_as_images(renderer, src):
    html = render(renderer, f"![look]({src})")
    assert "<img" not in html
    assert ">look<" in html  # shown as a link or as the text


@pytest.mark.parametrize("renderer", RENDERERS, ids=["wiki", "sigs"])
def test_other_site_addresses_become_links(renderer):
    html = render(renderer, f"![sheet]({ORIGIN}/api/sheet/1/overview) ![out](https://elsewhere.example/a.png)")
    assert f'<a href="{ORIGIN}/api/sheet/1/overview"' in html
    assert '<a href="https://elsewhere.example/a.png"' in html
