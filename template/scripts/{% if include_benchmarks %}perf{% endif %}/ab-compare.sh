#!/usr/bin/env bash
set -euo pipefail

export PERL_HASH_SEED=0
export PERL_PERTURB_KEYS=0
export LC_ALL=C

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out_dir="perf"
gate="${PERF_GATE:-both}"
max_cycles_pct="${PERF_MAX_CYCLES_PCT:-3}"
max_wall_pct="${PERF_MAX_WALL_PCT:-10}"
base_sha="${PERF_BASE_SHA:-}"

mkdir -p "$out_dir"

head_sha="$(git rev-parse HEAD 2>/dev/null || echo '')"
if [[ -z $base_sha ]] || [[ -n $head_sha && $base_sha == "$head_sha" ]]; then
  echo "No distinct PERF_BASE_SHA set; running head benchmarks in report mode."
  "${script_dir}/run-bench.sh" --out-dir "$out_dir" --tree .
  "${script_dir}/count-cycles.sh" --out-dir "$out_dir" --tree .
  empty_base="$(mktemp -d)"
  trap 'rm -rf "$empty_base"' EXIT
  "${script_dir}/compare-bench.pl" "$empty_base" "$out_dir" \
    --gate report \
    --max-cycles-pct "$max_cycles_pct" \
    --max-wall-pct "$max_wall_pct" \
    --out-dir "$out_dir"
  exit 0
fi

tmp_root="$(mktemp -d)"
base_wt="${tmp_root}/base"
base_out="${tmp_root}/base-out"
head_out="${tmp_root}/head-out"
mkdir -p "$base_out" "$head_out"

cleanup() {
  git worktree remove --force "$base_wt" >/dev/null 2>&1 || true
  rm -rf "$tmp_root"
}
trap cleanup EXIT

git worktree add --detach "$base_wt" "$base_sha" >/dev/null

shopt -s nullglob
head_benches=(bench/*.pl)
idx=0
for bench in "${head_benches[@]}"; do
  name="$(basename "$bench" .pl)"
  has_base=0
  if [[ -f "${base_wt}/bench/${name}.pl" ]]; then
    has_base=1
  fi

  # Alternate base/head execution order per benchmark file to reduce drift.
  if ((idx % 2 == 0)); then
    if ((has_base == 1)); then
      "${script_dir}/run-bench.sh" --out-dir "$base_out" --tree "$base_wt" --bench "$name"
      "${script_dir}/count-cycles.sh" --out-dir "$base_out" --tree "$base_wt" --bench "$name"
    fi
    "${script_dir}/run-bench.sh" --out-dir "$head_out" --tree . --bench "$name"
    "${script_dir}/count-cycles.sh" --out-dir "$head_out" --tree . --bench "$name"
  else
    "${script_dir}/run-bench.sh" --out-dir "$head_out" --tree . --bench "$name"
    "${script_dir}/count-cycles.sh" --out-dir "$head_out" --tree . --bench "$name"
    if ((has_base == 1)); then
      "${script_dir}/run-bench.sh" --out-dir "$base_out" --tree "$base_wt" --bench "$name"
      "${script_dir}/count-cycles.sh" --out-dir "$base_out" --tree "$base_wt" --bench "$name"
    fi
  fi
  idx=$((idx + 1))
done

cp -f "$head_out"/bench-*.json "$out_dir"/ 2>/dev/null || true
cp -f "$head_out"/cycles.json "$out_dir"/ 2>/dev/null || true

"${script_dir}/compare-bench.pl" "$base_out" "$head_out" \
  --gate "$gate" \
  --max-cycles-pct "$max_cycles_pct" \
  --max-wall-pct "$max_wall_pct" \
  --out-dir "$out_dir"
