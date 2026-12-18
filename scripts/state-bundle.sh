#!/usr/bin/env bash
# Move the local lab state (Docker volumes, .secrets/, private vault notes) between
# machines as one passphrase-encrypted file. The bundle holds credentials, so it
# must never be committed; keep it in backups/ (ignored) or on private media.
#
#   scripts/state-bundle.sh export [OUTPUT.tar.gpg]
#   scripts/state-bundle.sh import BUNDLE.tar.gpg [--prefix TEST_] [--dest DIR]
#
# Set BUNDLE_PASSPHRASE_FILE to a file holding the passphrase for non-interactive use;
# otherwise gpg prompts for it.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HELPER_IMAGE="${HELPER_IMAGE:-alpine}"
VOLUMES=(
  agentic-d3_d1_pgdata
  agentic-d3_grafana_data
  agentic-d3_mlflow_artifacts
  agentic-d3_node_red_data
  agentic-d3_prometheus_data
  omniroute-local_omniroute_data
  agentic-trading-lab-d1_d1_pgdata
)

die() { echo "error: $*" >&2; exit 1; }

gpg_args() {
  local args=(--batch --yes)
  if [[ -n "${BUNDLE_PASSPHRASE_FILE:-}" ]]; then
    args+=(--pinentry-mode loopback --passphrase-file "$BUNDLE_PASSPHRASE_FILE")
  else
    args=(--yes)
  fi
  printf '%s\n' "${args[@]}"
}

make_staging() {
  local dir
  dir="$(mktemp -d "${TMPDIR:-/tmp}/lab-state.XXXXXXXX")"
  chmod 700 "$dir"
  echo "$dir"
}

cmd_export() {
  local out="${1:-$REPO_ROOT/backups/lab-state-$(date -u +%Y%m%dT%H%M%SZ).tar.gpg}"
  [[ -e "$out" ]] && die "$out already exists"
  mkdir -p "$(dirname "$out")"

  for v in "${VOLUMES[@]}"; do
    docker volume inspect "$v" >/dev/null 2>&1 || die "volume $v not found"
  done

  staging="$(make_staging)"
  stopped=()
  restart_stopped() {
    if ((${#stopped[@]})); then
      echo "restarting: ${stopped[*]}"
      docker start "${stopped[@]}" >/dev/null
      stopped=()
    fi
  }
  trap 'restart_stopped; rm -rf "$staging"' EXIT

  # Stop (not remove) running containers that use the volumes so PostgreSQL and
  # SQLite files are copied in a consistent state.
  mapfile -t stopped < <(for v in "${VOLUMES[@]}"; do
    docker ps --filter "volume=$v" --format '{{.Names}}'; done | sort -u)
  if ((${#stopped[@]})); then
    echo "stopping for a consistent copy: ${stopped[*]}"
    docker stop "${stopped[@]}" >/dev/null
  fi

  mkdir -p "$staging/volumes"
  {
    echo "created_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "git_commit=$(git -C "$REPO_ROOT" rev-parse HEAD)"
    echo "git_branch=$(git -C "$REPO_ROOT" rev-parse --abbrev-ref HEAD)"
    echo "git_dirty=$([[ -n "$(git -C "$REPO_ROOT" status --porcelain)" ]] && echo yes || echo no)"
    for v in "${VOLUMES[@]}"; do
      local project volume
      project="$(docker volume inspect "$v" --format '{{index .Labels "com.docker.compose.project"}}')"
      volume="$(docker volume inspect "$v" --format '{{index .Labels "com.docker.compose.volume"}}')"
      echo "volume=$v|$project|$volume"
    done
    for c in "${stopped[@]}"; do
      echo "image=$c|$(docker inspect "$c" --format '{{.Config.Image}}')"
    done
  } > "$staging/MANIFEST"

  for v in "${VOLUMES[@]}"; do
    echo "copying volume $v"
    docker run --rm -v "$v:/v:ro" -v "$staging/volumes:/out" "$HELPER_IMAGE" \
      tar -C /v --numeric-owner -cpf "/out/$v.tar" .
  done

  restart_stopped

  # Private notes are ignored by Git; tracked files are already in the repo.
  tar -C "$REPO_ROOT" -cpf "$staging/local-files.tar" .secrets \
    $(cd "$REPO_ROOT" && git ls-files --others --ignored --exclude-standard vault)
  (cd "$staging" && find . -type f ! -name SHA256SUMS -print0 | sort -z \
    | xargs -0 sha256sum > SHA256SUMS)

  local -a gargs; mapfile -t gargs < <(gpg_args)
  tar -C "$staging" -cf - . | gzip -6 \
    | gpg "${gargs[@]}" --symmetric --cipher-algo AES256 -o "$out"
  chmod 600 "$out"
  echo "wrote $out ($(du -h "$out" | cut -f1)); git commit $(grep '^git_commit=' "$staging/MANIFEST" | cut -d= -f2)"
}

cmd_import() {
  local bundle="" prefix="" dest="$REPO_ROOT"
  while (($#)); do
    case "$1" in
      --prefix) prefix="$2"; shift 2 ;;
      --dest) dest="$2"; shift 2 ;;
      *) [[ -z "$bundle" ]] || die "unexpected argument $1"; bundle="$1"; shift ;;
    esac
  done
  [[ -f "$bundle" ]] || die "bundle file required"

  staging="$(make_staging)"
  trap 'rm -rf "$staging"' EXIT
  local -a gargs; mapfile -t gargs < <(gpg_args)
  gpg "${gargs[@]}" --decrypt "$bundle" | gunzip | tar -C "$staging" -xf - \
    || die "could not decrypt bundle (wrong passphrase or damaged file)"
  (cd "$staging" && sha256sum --quiet -c SHA256SUMS) || die "bundle checksum mismatch"

  # Check every target first so a partial restore never overwrites existing state.
  local line name project volume target
  while IFS= read -r line; do
    IFS='|' read -r name project volume <<<"${line#volume=}"
    target="$prefix$name"
    docker volume inspect "$target" >/dev/null 2>&1 && die "volume $target already exists; refusing to overwrite"
  done < <(grep '^volume=' "$staging/MANIFEST")
  mkdir -p "$dest"
  [[ -e "$dest/.secrets" ]] && die "$dest/.secrets already exists; refusing to overwrite"

  while IFS= read -r line; do
    IFS='|' read -r name project volume <<<"${line#volume=}"
    target="$prefix$name"
    echo "restoring volume $target"
    docker volume create \
      --label "com.docker.compose.project=$prefix$project" \
      --label "com.docker.compose.volume=$volume" "$target" >/dev/null
    docker run --rm -v "$target:/v" -v "$staging/volumes:/in:ro" "$HELPER_IMAGE" \
      tar -C /v --numeric-owner -xpf "/in/$name.tar"
  done < <(grep '^volume=' "$staging/MANIFEST")

  tar -C "$dest" -xpf "$staging/local-files.tar"
  echo "restored into $dest"
  grep -E '^(created_utc|git_commit|git_branch|git_dirty)=' "$staging/MANIFEST"
  echo "next: git checkout <git_commit>, then start with the same Compose project names (prefix '$prefix')."
}

case "${1:-}" in
  export) shift; cmd_export "$@" ;;
  import) shift; cmd_import "$@" ;;
  *) sed -n '2,10p' "$0"; exit 2 ;;
esac
