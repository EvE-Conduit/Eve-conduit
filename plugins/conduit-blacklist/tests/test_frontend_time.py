"""The edit dialog's expiry field (frontend/src/time.ts): it shows the local time on that date, and saving it unchanged
keeps the same moment, also across a daylight saving change. Run with Node; skipped where Node isn't installed."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

TIME_TS = Path(__file__).resolve().parents[1] / "frontend/src/time.ts"

SCRIPT = """
const { toLocal, fromLocal } = await import(process.argv[1]);
const out = {};
for (const iso of JSON.parse(process.argv[2])) {
  const shown = toLocal(iso);
  let again = iso;
  for (let i = 0; i < 3; i++) again = fromLocal(toLocal(again));
  out[iso] = { shown, again };
}
out.empty = [toLocal(null), fromLocal("")];
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
@pytest.mark.parametrize("tz, expected", [
    # One date in summer time and one in winter time: whatever today is, one of them is across a change from it.
    ("Europe/Berlin", {"2027-07-01T12:00:00.000Z": "2027-07-01T14:00", "2027-01-15T12:00:00.000Z": "2027-01-15T13:00"}),
    ("America/New_York", {"2027-07-01T12:00:00.000Z": "2027-07-01T08:00", "2027-01-15T12:00:00.000Z": "2027-01-15T07:00"}),
    ("UTC", {"2027-07-01T12:00:00.000Z": "2027-07-01T12:00"}),
])
def test_expiry_shows_local_time_and_saves_unchanged(tz, expected):
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, TIME_TS.as_uri(), json.dumps(list(expected))],
        capture_output=True, text=True, timeout=60, env={**os.environ, "TZ": tz, "NODE_NO_WARNINGS": "1"},
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    for iso, shown in expected.items():
        assert out[iso] == {"shown": shown, "again": iso}
    assert out["empty"] == ["", None]
