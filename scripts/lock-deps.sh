#!/usr/bin/env bash
# Pin every Python dependency of the backend to an exact version and the SHA-256 of its files, and pin the Docker
# base images to their current digest. Run before each release and commit the result:
#
#   scripts/lock-deps.sh            refresh backend/requirements*.lock and the image digests
#   scripts/lock-deps.sh --images   only the image digests
#
# The installers (Linux, Windows, Docker) install exactly what the locks say and refuse any file whose hash differs,
# so a hijacked package release can't reach a server. The price: security releases of dependencies arrive with our
# releases only. CI audits the locks (the "dependencies" job) and fails once one of them has a known vulnerability.
# Needs uv (https://docs.astral.sh/uv/), curl and python3.
set -euo pipefail
cd "$(dirname "$0")/.."

lock() {
  local out=$1; shift
  # --universal: one lock for every platform and Python the backend supports (Linux, Windows; 3.12 and later).
  uv pip compile --quiet --universal --generate-hashes --python-version 3.12 --no-annotate \
    --custom-compile-command "scripts/lock-deps.sh" -o "$out" "$@"
}

python_locks() {
  local tmp
  tmp=$(mktemp -d "${TMPDIR:-/tmp}/lock.XXXXXX")
  trap 'rm -rf "$tmp"' RETURN
  # setuptools builds the backend itself (pyproject's build-system), so it's locked too: installs build with
  # --no-build-isolation from the locked copy instead of fetching one.
  python3 - "$tmp" <<'EOF'
import pathlib, sys, tomllib
tmp = pathlib.Path(sys.argv[1])
p = tomllib.loads(pathlib.Path("backend/pyproject.toml").read_text())
(tmp / "base.in").write_text("\n".join(p["project"]["dependencies"] + p["build-system"]["requires"]) + "\n")
for extra in ("mysql", "windows"):
    (tmp / f"{extra}.in").write_text("\n".join(p["project"]["optional-dependencies"][extra]) + "\n")
EOF
  lock backend/requirements.lock "$tmp/base.in"
  for extra in mysql windows; do
    lock "backend/requirements-$extra.lock" -c backend/requirements.lock "$tmp/$extra.in"
  done
  echo "Locked: backend/requirements.lock, backend/requirements-mysql.lock, backend/requirements-windows.lock"
}

digest() {  # digest of the multi-platform index of library/<name>:<tag> on Docker Hub
  local repo=$1 tag=$2 token
  token=$(curl -fsS "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/$repo:pull" |
    python3 -c "import json,sys;print(json.load(sys.stdin)['token'])")
  curl -fsSI -H "Authorization: Bearer $token" \
    -H "Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json" \
    "https://registry-1.docker.io/v2/library/$repo/manifests/$tag" |
    tr -d '\r' | awk -F': ' 'tolower($1)=="docker-content-digest"{print $2}'
}

pin_images() {
  # Every "name:tag" or "name:tag@sha256:..." of an official image, in FROM lines and compose image: lines.
  local files=(backend/Dockerfile frontend/Dockerfile docker-compose.yml) ref repo tag d
  for ref in $(grep -hoE '(FROM|image:) +[a-z0-9-]+:[A-Za-z0-9._-]+(@sha256:[0-9a-f]{64})?' "${files[@]}" | awk '{print $2}' | sed 's/@.*//' | sort -u); do
    repo=${ref%%:*} tag=${ref#*:}
    d=$(digest "$repo" "$tag")
    [[ "$d" == sha256:* ]] || { echo "Couldn't read the digest of $ref" >&2; exit 1; }
    sed -i -E "s#(FROM|image:)( +)$repo:$tag(@sha256:[0-9a-f]{64})?#\1\2$repo:$tag@$d#" "${files[@]}"
    echo "Pinned $ref@$d"
  done
}

case "${1:-}" in
  --images) pin_images ;;
  "") python_locks; pin_images ;;
  *) echo "usage: $0 [--images]" >&2; exit 2 ;;
esac
