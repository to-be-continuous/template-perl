#!/usr/bin/env bash
set -euo pipefail

export PERL_HASH_SEED=0
export PERL_PERTURB_KEYS=0
export LC_ALL=C

out_dir="perf"
tree="."
only_bench=""
fixed_iters="${PERF_FIXED_ITERS:-2000}"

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
  --fixed)
    fixed_iters="$2"
    shift 2
    ;;
  -h | --help)
    echo "Usage: $0 [--out-dir DIR] [--tree DIR] [--bench NAME] [--fixed N]"
    exit 0
    ;;
  *)
    echo "Unknown argument: $1" >&2
    exit 2
    ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
parser="${script_dir}/parse-cachegrind.pl"

mkdir -p "$out_dir"
out_dir_abs="$(cd "$out_dir" && pwd)"

shopt -s nullglob
benches=("$tree"/bench/*.pl)
if ((${#benches[@]} == 0)); then
  printf '{}\n' >"${out_dir_abs}/cycles.json"
  exit 0
fi

tmp_root="$(mktemp -d)"
trap 'rm -rf "$tmp_root"' EXIT

run_cg() {
  local run_dir="$1"
  local bench_rel="$2"
  local iters="$3"
  local case_name="$4"
  local tree_abs="$5"

  mkdir -p "$run_dir"
  (
    cd "$tree_abs"
    # Nix wraps perl.withPackages in a binary that execs the real interpreter,
    # so --trace-children=yes is required to capture the Perl process counts.
    valgrind --tool=cachegrind --cache-sim=yes --trace-children=yes \
      --cachegrind-out-file="${run_dir}/cg.%p.out" \
      perl -Ilib "$bench_rel" --fixed "$iters" --case "$case_name" >/dev/null 2>&1
  )
  local cg_files=("$run_dir"/cg.*.out)
  if ((${#cg_files[@]} == 0)); then
    echo "No cachegrind output produced for $bench_rel ($case_name)" >&2
    return 1
  fi
  "$parser" --pick-largest "${cg_files[@]}"
}

tree_abs="$(cd "$tree" && pwd)"
fragments=()
if [[ -s "${out_dir_abs}/cycles.json" ]]; then
  fragments+=("${out_dir_abs}/cycles.json")
fi

for bench in "${benches[@]}"; do
  name="$(basename "$bench" .pl)"
  if [[ -n $only_bench && $name != "$only_bench" ]]; then
    continue
  fi

  mapfile -t cases < <(cd "$tree_abs" && perl -Ilib "bench/${name}.pl" --list-cases)
  for case_name in "${cases[@]}"; do
    base_cg="$(run_cg "${tmp_root}/${name}-${case_name}-base" "bench/${name}.pl" 0 "$case_name" "$tree_abs")"
    head_cg="$(run_cg "${tmp_root}/${name}-${case_name}-head" "bench/${name}.pl" "$fixed_iters" "$case_name" "$tree_abs")"
    frag="${tmp_root}/${name}-${case_name}.json"
    "$parser" --diff --key "${name}/${case_name}" "$base_cg" "$head_cg" >"$frag"
    fragments+=("$frag")
  done
done

if ((${#fragments[@]} > 0)); then
  merged="${tmp_root}/merged.json"
  jq -s 'add // {}' "${fragments[@]}" >"$merged"
  mv "$merged" "${out_dir_abs}/cycles.json"
else
  printf '{}\n' >"${out_dir_abs}/cycles.json"
fi
