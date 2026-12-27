#!/usr/bin/env bash
set -euo pipefail

export PERL_HASH_SEED=0
export PERL_PERTURB_KEYS=0
export LC_ALL=C

out_dir="perf"
tree="."
only_bench=""

while (($# > 0)); do
  case "$1" in
  --out-dir)
    out_dir="$2"
    shift 2
    ;;
  --tree)
    tree="$2"
    shift 2
    ;;
  --bench)
    only_bench="$2"
    shift 2
    ;;
  -h | --help)
    echo "Usage: $0 [--out-dir DIR] [--tree DIR] [--bench NAME]"
    exit 0
    ;;
  *)
    echo "Unknown argument: $1" >&2
    exit 2
    ;;
  esac
done

mkdir -p "$out_dir"
out_dir_abs="$(cd "$out_dir" && pwd)"

shopt -s nullglob
benches=("$tree"/bench/*.pl)
if ((${#benches[@]} == 0)); then
  exit 0
fi

pin_cmd=()
if command -v taskset >/dev/null 2>&1; then
  pin_cmd=(taskset -c "${PERF_CPU:-0}")
fi

trials_args=()
if [[ -n ${PERF_TRIALS:-} ]]; then
  trials_args+=(--trials "$PERF_TRIALS")
fi
if [[ -n ${PERF_MIN_TIME:-} ]]; then
  trials_args+=(--min-time "$PERF_MIN_TIME")
fi

for bench in "${benches[@]}"; do
  name="$(basename "$bench" .pl)"
  if [[ -n $only_bench && $name != "$only_bench" ]]; then
    continue
  fi
  (
    cd "$tree"
    "${pin_cmd[@]}" perl -Ilib "bench/${name}.pl" "${trials_args[@]}" \
      --json "${out_dir_abs}/bench-${name}.json"
  ) || {
    echo "Benchmark failed: $bench" >&2
    exit 1
  }
done
