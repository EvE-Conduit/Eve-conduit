"""The hashed locks the installers use (scripts/lock-deps.sh) must still satisfy pyproject.toml."""

import re
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

BACKEND = Path(__file__).resolve().parents[1]
PIN = re.compile(r"^([A-Za-z0-9._-]+)==([^\s;\\]+)")


def locked(name: str) -> dict[str, str]:
    """name -> version of every package in a lock, with a check that each has at least one hash."""
    text = (BACKEND / name).read_text()
    out = {}
    for block in re.split(r"\n(?=[A-Za-z0-9])", text):
        m = PIN.match(block)
        if m:
            assert "--hash=sha256:" in block, f"{m[1]} in {name} has no hash"
            out[canonicalize_name(m[1])] = m[2]
    return out


def project() -> dict:
    return tomllib.loads((BACKEND / "pyproject.toml").read_text())


def check(requirements: list[str], lock: dict[str, str]) -> None:
    for line in requirements:
        req = Requirement(line)
        name = canonicalize_name(req.name)
        assert name in lock, f"{req.name} is missing from the lock: run scripts/lock-deps.sh"
        assert req.specifier.contains(lock[name], prereleases=True), (
            f"the lock has {req.name}=={lock[name]}, pyproject.toml asks for {req.specifier}: run scripts/lock-deps.sh")


def test_the_lock_satisfies_pyproject():
    p = project()
    check(p["project"]["dependencies"] + p["build-system"]["requires"], locked("requirements.lock"))


def test_the_extra_locks_satisfy_pyproject():
    extras = project()["project"]["optional-dependencies"]
    check(extras["mysql"], locked("requirements-mysql.lock"))
    check(extras["windows"], locked("requirements-windows.lock"))


def test_every_locked_package_has_a_hash():
    for name in ("requirements.lock", "requirements-mysql.lock", "requirements-windows.lock"):
        assert locked(name)


def test_docker_images_are_pinned_by_digest():
    root = BACKEND.parent
    refs = re.findall(r"(?:FROM|image:) +([a-z0-9-]+:[^\s]+)",
                      "".join((root / f).read_text() for f in ("backend/Dockerfile", "frontend/Dockerfile", "docker-compose.yml")))
    assert refs
    for ref in refs:
        assert re.search(r"@sha256:[0-9a-f]{64}$", ref), f"{ref} isn't pinned by digest: run scripts/lock-deps.sh --images"
