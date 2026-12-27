#!/usr/bin/env bash
set -euo pipefail

if (($# < 1)); then
  echo "Usage: $0 <bench-or-script.pl> [args...]" >&2
  exit 2
fi

target="$1"
shift

mkdir -p perf/nytprof
export NYTPROF="file=perf/nytprof.out"
perl -Ilib -d:NYTProf "$target" "$@"
nytprofhtml --file perf/nytprof.out --out perf/nytprof
echo "NYTProf report written to perf/nytprof/index.html"
