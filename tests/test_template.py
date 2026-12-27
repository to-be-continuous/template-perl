#!/usr/bin/env python3
"""Render template-perl variants and validate 2-layer and 3-layer inheritance."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_BASE_ROOT = TEMPLATE_ROOT.parent / "template-base"

TEMPLATE_BASE_OWNED_FILES = {
    ".agents/goal-template.md",
    ".agents/subagent-common.md",
    ".copier-answers.yml",
    ".githooks/pre-commit",
    ".githooks/pre-push",
    ".gitignore",
    ".worktreeinclude",
    "AGENTS.md",
    "agent-state/issues.json",
    "lefthook.yml",
    "scripts/new-worktree.sh",
    "scripts/verify.sh",
}

BINARY_CACHES = ("cachix", "attic", "harmonia", "niks3", "none")


def clean_env_for(cmd: list[str]) -> dict[str, str]:
    """Strip Guix host LD_LIBRARY_PATH when invoking Nix binaries."""
    env = os.environ.copy()
    if cmd and cmd[0] == "nix" and "/gnu/store/" in env.get("LD_LIBRARY_PATH", ""):
        env.pop("LD_LIBRARY_PATH", None)
    return env


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and raise with stdout/stderr on failure."""
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        env=clean_env_for(cmd),
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}) in {cwd}: {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def snapshot_hashes(root: Path) -> dict[str, str]:
    """Return relative paths and SHA-256 digests of all non-.git files under root."""
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def render_template(
    src: Path, dest: Path, data: dict[str, str], *, force: bool = True
) -> None:
    """Copy a Copier template from src into dest using explicit answers."""
    cmd = ["copier", "copy", "--defaults", "--vcs-ref=HEAD"]
    if force:
        cmd.append("--force")
    for key, val in data.items():
        cmd.extend(["-d", f"{key}={val}"])
    cmd.extend([str(src), str(dest)])
    run(cmd, cwd=src)


def assert_no_template_base_collisions(root: Path) -> None:
    """Ensure template-perl alone never creates any template-base owned file."""
    rendered = set(snapshot_hashes(root))
    collisions = rendered & TEMPLATE_BASE_OWNED_FILES
    assert not collisions, (
        f"template-perl collided with template-base files: {sorted(collisions)}"
    )


def assert_distribution_both_layout(root: Path) -> None:
    """Verify Variant 1: distribution + Demo::Core + ci_provider=both."""
    required = [
        ".agents/stack-perl.md",
        ".copier-answers.perl.yml",
        ".envrc",
        ".github/actions/setup-nix-perl/action.yml",
        ".github/workflows/ci-perl.yml",
        ".github/workflows/deep-perl.yml",
        ".github/workflows/lint-perl.yml",
        ".github/workflows/perf-perl.yml",
        ".github/workflows/security-perl.yml",
        ".github/workflows/unit-perl.yml",
        ".github/zizmor.yml",
        ".gitignore.d/10-perl.ignore",
        ".gitlab-ci.yml",
        ".gitlab/ci/perl-base.yml",
        ".gitlab/ci/perl-deep.yml",
        ".gitlab/ci/perl-lint.yml",
        ".gitlab/ci/perl-perf.yml",
        ".gitlab/ci/perl-security.yml",
        ".gitlab/ci/perl-unit.yml",
        ".perlcriticrc",
        ".perltidyrc",
        ".yamllint.yml",
        "Build.PL",
        "LICENSE",
        "META.json",
        "README.md",
        "bench/01-core.pl",
        "bench/lib/Local/Bench.pm",
        "bench/lib/Local/BenchStats.pm",
        "bench/lib/Local/PerfPolicy.pm",
        "bench/records.json",
        "cpanfile",
        "docs/PERFORMANCE_WORKFLOW.md",
        "flake.nix",
        "lib/Demo/Core.pm",
        "nix/parts/00-harness.nix",
        "nix/parts/10-perl.nix",
        "nix/parts/15-perl-perf.nix",
        "policy/perl.rego",
        "policy/semgrep-perl.yml",
        "scripts/check-coverage.pl",
        "scripts/check-nixf.sh",
        "scripts/perf/ab-compare.sh",
        "scripts/perf/check-records.pl",
        "scripts/perf/compare-bench.pl",
        "scripts/perf/count-cycles.sh",
        "scripts/perf/new-function.pl",
        "scripts/perf/new-waiver.pl",
        "scripts/perf/parse-cachegrind.pl",
        "scripts/perf/profile.sh",
        "scripts/perf/record-history.pl",
        "scripts/perf/run-bench.sh",
        "scripts/perf/startup.sh",
        "scripts/perf/verify-waivers.pl",
        "scripts/verify-perl.sh",
        "scripts/verify.d/deep/.gitkeep",
        "scripts/verify.d/lint/.gitkeep",
        "scripts/verify.d/perf/.gitkeep",
        "scripts/verify.d/security/.gitkeep",
        "scripts/verify.d/unit/.gitkeep",
        "statix.toml",
        "t/00-compile.t",
        "t/01-basic.t",
        "t/02-property.t",
        "xt/author-pod.t",
        "xt/author-pod-coverage.t",
        "xt/author-vars.t",
        "xt/fuzz/00-normalize-port.t",
        "xt/lib/Local/Fuzz.pm",
        "xt/perf/01-leaks.t",
        "xt/perf/02-regex-invariants.t",
        "xt/perf/03-footprint.t",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing distribution file: {rel}"
    assert not (root / "script").exists(), "script/ must not exist for distribution"
    for exe in (
        "scripts/verify-perl.sh",
        "scripts/check-nixf.sh",
        "scripts/check-coverage.pl",
        "scripts/perf/ab-compare.sh",
        "scripts/perf/check-records.pl",
        "scripts/perf/compare-bench.pl",
        "scripts/perf/count-cycles.sh",
        "scripts/perf/new-function.pl",
        "scripts/perf/new-waiver.pl",
        "scripts/perf/parse-cachegrind.pl",
        "scripts/perf/profile.sh",
        "scripts/perf/record-history.pl",
        "scripts/perf/run-bench.sh",
        "scripts/perf/startup.sh",
        "scripts/perf/verify-waivers.pl",
    ):
        assert os.access(root / exe, os.X_OK), f"{exe} is not executable"
    assert_no_template_base_collisions(root)


def assert_script_none_layout(root: Path) -> None:
    """Verify Variant 2: script + Demo::Tool + ci_provider=none."""
    required = [
        ".agents/stack-perl.md",
        ".copier-answers.perl.yml",
        ".gitignore.d/10-perl.ignore",
        ".perlcriticrc",
        ".perltidyrc",
        "cpanfile",
        "bench/01-core.pl",
        "bench/lib/Local/Bench.pm",
        "bench/lib/Local/BenchStats.pm",
        "bench/lib/Local/PerfPolicy.pm",
        "bench/records.json",
        "docs/PERFORMANCE_WORKFLOW.md",
        "flake.nix",
        "lib/Demo/Tool.pm",
        "nix/parts/00-harness.nix",
        "nix/parts/10-perl.nix",
        "nix/parts/15-perl-perf.nix",
        "policy/perl.rego",
        "policy/semgrep-perl.yml",
        "script/demo-tool.pl",
        "scripts/check-coverage.pl",
        "scripts/check-nixf.sh",
        "scripts/perf/ab-compare.sh",
        "scripts/perf/check-records.pl",
        "scripts/perf/compare-bench.pl",
        "scripts/perf/count-cycles.sh",
        "scripts/perf/new-function.pl",
        "scripts/perf/new-waiver.pl",
        "scripts/perf/parse-cachegrind.pl",
        "scripts/perf/profile.sh",
        "scripts/perf/record-history.pl",
        "scripts/perf/run-bench.sh",
        "scripts/perf/startup.sh",
        "scripts/perf/verify-waivers.pl",
        "scripts/verify-perl.sh",
        "scripts/verify.d/perf/.gitkeep",
        "t/00-compile.t",
        "t/01-basic.t",
        "t/02-property.t",
        "xt/author-vars.t",
        "xt/fuzz/00-normalize-port.t",
        "xt/lib/Local/Fuzz.pm",
        "xt/perf/01-leaks.t",
        "xt/perf/02-regex-invariants.t",
        "xt/perf/03-footprint.t",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing script file: {rel}"
    assert os.access(root / "script/demo-tool.pl", os.X_OK), (
        "script/demo-tool.pl is not executable"
    )
    assert not (root / "Build.PL").exists(), "Build.PL must not exist for script"
    assert not (root / "META.json").exists(), "META.json must not exist for script"
    assert not (root / "xt/author-pod.t").exists(), (
        "xt/author-pod.t must not exist for script"
    )
    assert not (root / "xt/author-pod-coverage.t").exists(), (
        "xt/author-pod-coverage.t must not exist for script"
    )
    assert not (root / ".github").exists(), ".github/ must not exist for ci_provider=none"
    assert not (root / ".gitlab").exists(), ".gitlab/ must not exist for ci_provider=none"
    assert not (root / ".gitlab-ci.yml").exists(), (
        ".gitlab-ci.yml must not exist for ci_provider=none"
    )
    assert_no_template_base_collisions(root)


def assert_distribution_no_starter_gitlab_layout(root: Path) -> None:
    """Verify Variant 3: distribution + include_starter_code=false + ci_provider=gitlab."""
    required = [
        ".agents/stack-perl.md",
        ".copier-answers.perl.yml",
        ".gitlab-ci.yml",
        ".gitlab/ci/perl-base.yml",
        ".gitlab/ci/perl-deep.yml",
        ".gitlab/ci/perl-lint.yml",
        ".gitlab/ci/perl-perf.yml",
        ".gitlab/ci/perl-security.yml",
        ".gitlab/ci/perl-unit.yml",
        ".perlcriticrc",
        ".perltidyrc",
        "Build.PL",
        "META.json",
        "bench/lib/Local/Bench.pm",
        "bench/lib/Local/BenchStats.pm",
        "bench/lib/Local/PerfPolicy.pm",
        "bench/records.json",
        "cpanfile",
        "docs/PERFORMANCE_WORKFLOW.md",
        "flake.nix",
        "nix/parts/00-harness.nix",
        "nix/parts/10-perl.nix",
        "nix/parts/15-perl-perf.nix",
        "policy/perl.rego",
        "policy/semgrep-perl.yml",
        "scripts/perf/ab-compare.sh",
        "scripts/perf/check-records.pl",
        "scripts/perf/new-function.pl",
        "scripts/perf/new-waiver.pl",
        "scripts/perf/record-history.pl",
        "scripts/perf/verify-waivers.pl",
        "scripts/verify-perl.sh",
        "xt/author-pod.t",
        "xt/author-pod-coverage.t",
        "xt/author-vars.t",
        "xt/lib/Local/Fuzz.pm",
        "xt/perf/02-regex-invariants.t",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing no-starter file: {rel}"
    assert not (root / "bench/01-core.pl").exists(), (
        "bench/01-core.pl must not exist when include_starter_code=false"
    )
    assert not (root / "xt/fuzz/00-normalize-port.t").exists(), (
        "xt/fuzz/00-normalize-port.t must not exist when include_starter_code=false"
    )
    assert not (root / "xt/perf/01-leaks.t").exists(), (
        "xt/perf/01-leaks.t must not exist when include_starter_code=false"
    )
    assert not (root / "xt/perf/03-footprint.t").exists(), (
        "xt/perf/03-footprint.t must not exist when include_starter_code=false"
    )
    assert not (root / "lib").exists(), "lib/ must not exist when include_starter_code=false"
    assert not (root / "script").exists(), (
        "script/ must not exist when include_starter_code=false"
    )
    assert not (root / "t").exists(), "t/ must not exist when include_starter_code=false"
    assert not (root / ".github").exists(), (
        ".github/ must not exist when ci_provider=gitlab"
    )
    assert_no_template_base_collisions(root)


def assert_no_benchmarks_layout(root: Path) -> None:
    """Verify Variant 4: distribution + include_benchmarks=false."""
    for absent in (
        "bench",
        "xt/fuzz",
        "xt/lib",
        "xt/perf",
        "scripts/perf",
        "docs/PERFORMANCE_WORKFLOW.md",
        "nix/parts/15-perl-perf.nix",
        ".github/workflows/perf-perl.yml",
        ".gitlab/ci/perl-perf.yml",
    ):
        assert not (root / absent).exists(), (
            f"{absent} must not exist when include_benchmarks=false"
        )
    assert (root / "scripts/verify.d/perf/.gitkeep").is_file(), (
        "scripts/verify.d/perf/.gitkeep should remain as an extension point"
    )
    assert_no_template_base_collisions(root)


def run_compare_bench_fixtures(nix_project_dir: Path, tmp_path: Path) -> None:
    """Test compare-bench.pl exit codes on synthetic cycle regression fixtures."""
    base_dir = tmp_path / "fixture-base"
    head_same = tmp_path / "fixture-same"
    head_reg = tmp_path / "fixture-reg"
    out_dir = tmp_path / "fixture-out"
    for d in (base_dir, head_same, head_reg, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    base_cycles = {"01-core/normalize_port": {"Ir": 1000, "est_cycles": 1000}}
    reg_cycles = {"01-core/normalize_port": {"Ir": 1100, "est_cycles": 1100}}
    (base_dir / "cycles.json").write_text(json.dumps(base_cycles), encoding="utf-8")
    (head_same / "cycles.json").write_text(json.dumps(base_cycles), encoding="utf-8")
    (head_reg / "cycles.json").write_text(json.dumps(reg_cycles), encoding="utf-8")

    compare = "./scripts/perf/compare-bench.pl"
    env = clean_env_for(["nix"])

    # (a) +10% est_cycles with gate=both -> must exit 1
    proc_reg = subprocess.run(
        [
            "nix", "develop", "--command", compare,
            str(base_dir), str(head_reg),
            "--gate", "both", "--max-cycles-pct", "3", "--out-dir", str(out_dir),
        ],
        cwd=nix_project_dir, env=env, text=True, capture_output=True, check=False,
    )
    assert proc_reg.returncode == 1, f"Expected exit 1 on +10% regression, got {proc_reg.returncode}\n{proc_reg.stdout}\n{proc_reg.stderr}"
    assert "REGRESSION" in (out_dir / "REPORT.md").read_text(encoding="utf-8")

    # (b) identical data with gate=both -> must exit 0
    run(
        [
            "nix", "develop", "--command", compare,
            str(base_dir), str(head_same),
            "--gate", "both", "--max-cycles-pct", "3", "--out-dir", str(out_dir),
        ],
        cwd=nix_project_dir,
    )

    # (c) +10% est_cycles with gate=report -> must exit 0
    run(
        [
            "nix", "develop", "--command", compare,
            str(base_dir), str(head_reg),
            "--gate", "report", "--max-cycles-pct", "3", "--out-dir", str(out_dir),
        ],
        cwd=nix_project_dir,
    )


def run_record_history_fixtures(nix_project_dir: Path, tmp_path: Path) -> None:
    """Test record-history.pl append and trend report generation."""
    perf_dir = tmp_path / "hist-perf"
    perf_dir.mkdir(parents=True, exist_ok=True)
    history = perf_dir / "history.jsonl"
    report = perf_dir / "REPORT.md"
    (perf_dir / "cycles.json").write_text(
        json.dumps({"01-core/normalize_port": {"Ir": 1000, "est_cycles": 1200}}),
        encoding="utf-8",
    )
    (perf_dir / "bench-core.json").write_text(
        json.dumps({"suite": "core", "cases": {"normalize_port/typed": {"median_ns": 500.0}}}),
        encoding="utf-8",
    )
    for _ in range(2):
        run(
            [
                "nix", "develop", "--command", "./scripts/perf/record-history.pl",
                "--history", str(history), "--append", "--perf-dir", str(perf_dir),
            ],
            cwd=nix_project_dir,
        )
    lines = [ln for ln in history.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 2, f"Expected 2 history lines, got {len(lines)}"
    run(
        [
            "nix", "develop", "--command", "./scripts/perf/record-history.pl",
            "--history", str(history), "--report", str(report), "--perf-dir", str(perf_dir),
        ],
        cwd=nix_project_dir,
    )
    assert "Trend" in report.read_text(encoding="utf-8")


def run_records_and_waiver_e2e(layered_dir: Path, tmp_path: Path) -> None:
    """Test check-records.pl, new-function.pl, and RAM waiver pass/fail e2e."""
    work = tmp_path / "demo-waiver-e2e"
    shutil.copytree(layered_dir, work)
    env = clean_env_for(["nix"])

    def call_nix(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["nix", "develop", "--command", *args],
            cwd=work, env=env, text=True, capture_output=True, check=False,
        )

    # (a) Missing record for newly exported slugify -> fail, then new-function.pl -> pass
    core_pm = work / "lib/Demo/Core.pm"
    core_text = core_pm.read_text(encoding="utf-8")
    core_text = core_text.replace(
        "qw(clamp_score format_greeting normalize_port);",
        "qw(clamp_score format_greeting normalize_port slugify);",
    )
    core_text = core_text.replace(
        "__END__",
        "sub slugify ($text) {\n    return lc $text;\n}\n\n__END__",
    )
    core_pm.write_text(core_text, encoding="utf-8")
    proc_missing = call_nix(["./scripts/perf/check-records.pl"])
    assert proc_missing.returncode == 1, proc_missing.stdout + proc_missing.stderr
    assert "new-function.pl" in proc_missing.stdout, proc_missing.stdout
    run(["nix", "develop", "--command", "./scripts/perf/new-function.pl", "Demo::Core", "slugify"], cwd=work)
    run(["nix", "develop", "--command", "./scripts/perf/check-records.pl"], cwd=work)

    # (b) Non-waivable policy annotation -> check-records.pl must fail
    bad_pm = work / "lib/Demo/BadWaiver.pm"
    bad_pm.write_text(
        "package Demo::BadWaiver;\nuse v5.40;\nuse utf8;\n"
        "# PERF-WAIVER(PW-999): testing rejection of non-waivable security policy\n"
        "my $x = 1;  ## no critic (TestingAndDebugging::RequireUseStrict) PERF-WAIVER(PW-999)\n"
        "1;\n",
        encoding="utf-8",
    )
    proc_bad = call_nix(["./scripts/perf/check-records.pl"])
    assert proc_bad.returncode == 1, proc_bad.stdout + proc_bad.stderr
    assert "non-waivable" in proc_bad.stdout, proc_bad.stdout
    bad_pm.unlink()

    # (c) RAM waiver positive (packed string vs arrayref) and negative (both arrayref)
    packed_pm = work / "lib/Demo/Packed.pm"
    packed_pm.write_text(
        "package Demo::Packed;\nuse v5.40;\nuse utf8;\nuse Exporter qw(import);\n"
        "our $VERSION = '0.1.0';\nour @EXPORT_OK = qw(pack_ids);\n"
        "# PERF-WAIVER(PW-001): packed N* buffer shrinks 1000 ids by >10x RAM\n"
        "sub pack_ids ( $a, $b, $c, $d, $e, $f ) {  ## no critic (Subroutines::ProhibitManyArgs) PERF-WAIVER(PW-001)\n"
        "    return pack 'N*', 1 .. 1000;\n}\n1;\n",
        encoding="utf-8",
    )
    bench_packed = work / "bench/02-packed.pl"
    bench_packed.write_text(
        "#!/usr/bin/env perl\n# perf:module Demo::Packed\nuse v5.40;\nuse utf8;\n"
        "use Cwd qw(abs_path);\nuse File::Basename qw(dirname);\nuse File::Spec;\n"
        "use lib File::Spec->catdir( dirname( abs_path(__FILE__) ), 'lib' ),\n"
        "    File::Spec->catdir( dirname( abs_path(__FILE__) ), q{..}, 'lib' );\n"
        "use Local::Bench qw(run_suite);\nuse Demo::Packed qw(pack_ids);\n"
        "exit run_suite(\n    name => 'packed',\n    cases => {\n        pack_ids => {\n"
        "            check => 0,\n            variants => {\n"
        "                baseline  => sub { return [ 1 .. 1000 ]; },\n"
        "                optimized => sub { return pack_ids( 1, 2, 3, 4, 5, 6 ); },\n"
        "            },\n        },\n    },\n);\n",
        encoding="utf-8",
    )
    fuzz_dir = work / "xt/fuzz"
    fuzz_dir.mkdir(parents=True, exist_ok=True)
    fuzz_file = fuzz_dir / "PW-001-pack-ids.t"
    fuzz_file.write_text(
        "#!/usr/bin/env perl\n# Waiver PW-001\nuse v5.40;\nuse utf8;\n"
        "use Cwd qw(abs_path);\nuse File::Basename qw(dirname);\nuse File::Spec;\nuse Test2::V0;\n"
        "use lib File::Spec->catdir( dirname( abs_path(__FILE__) ), q{..}, 'lib' );\n"
        "use Local::Fuzz qw(fuzz_differential);\nuse Demo::Packed qw(pack_ids);\n"
        "fuzz_differential(\n    name => 'PW-001 pack_ids', iterations => 5,\n"
        "    reference => sub ($i) { return [ 1 .. 1000 ]; },\n"
        "    candidate => sub ($i) { return [ unpack 'N*', pack_ids( 1, 2, 3, 4, 5, 6 ) ]; },\n"
        "    generator => sub ($i) { return $i; },\n);\ndone_testing;\n",
        encoding="utf-8",
    )
    records_path = work / "bench/records.json"
    records = json.loads(records_path.read_text(encoding="utf-8"))
    records["functions"]["Demo::Packed::pack_ids"] = {
        "status": "tracked",
        "bench": ["02-packed/pack_ids"],
        "fuzz": ["xt/fuzz/PW-001-pack-ids.t"],
        "notes": "",
    }
    records["waivers"].append(
        {
            "id": "PW-001",
            "file": "lib/Demo/Packed.pm",
            "function": "Demo::Packed::pack_ids",
            "rules": ["Subroutines::ProhibitManyArgs"],
            "reason": "Packed N* buffer shrinks 1000 ids by over 10x RAM",
            "metric": "ram",
            "bench_case": "02-packed/pack_ids",
            "fuzz_test": "xt/fuzz/PW-001-pack-ids.t",
            "created": "2026-12-27",
        }
    )
    records_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    run(["nix", "develop", "--command", "./scripts/perf/check-records.pl"], cwd=work)
    run(["nix", "develop", "--command", "./scripts/perf/verify-waivers.pl"], cwd=work)

    # Flip optimized to also return an arrayref -> ratio 1.0x < 1.5x -> must fail
    packed_pm.write_text(
        packed_pm.read_text(encoding="utf-8").replace(
            "return pack 'N*', 1 .. 1000;", "return [ 1 .. 1000 ];"
        ),
        encoding="utf-8",
    )
    proc_ram_fail = call_nix(["./scripts/perf/verify-waivers.pl"])
    assert proc_ram_fail.returncode == 1, proc_ram_fail.stdout + proc_ram_fail.stderr
    assert "remove the waiver" in proc_ram_fail.stdout, proc_ram_fail.stdout


def apply_simulated_mojo_child(root: Path) -> None:
    """Overlay a simulated 3rd-layer template-mojolicious-perl child with zero conflicts."""
    (root / "nix/parts/20-mojo.nix").write_text(
        "{\n"
        "  perSystem = {\n"
        "    harness = {\n"
        "      perl.extraPackages = [ (ps: [ ps.JSONMaybeXS ]) ];\n"
        "      env = {\n"
        '        MOJO_MODE = "testing";\n'
        "      };\n"
        "    };\n"
        "  };\n"
        "}\n",
        encoding="utf-8",
    )

    hook_path = root / "scripts/verify.d/lint/50-mojo.sh"
    hook_path.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "\n"
        'if [[ ${MOJO_MODE:-} != "testing" ]]; then\n'
        '  echo "Missing MOJO_MODE from nix/parts/20-mojo.nix"\n'
        "  exit 1\n"
        "fi\n"
        "perl -MJSON::MaybeXS -e 'my $j = JSON::MaybeXS->new->encode({ ok => 1 }); die unless $j =~ /ok/'\n"
        'echo "mojo-hook-ok"\n',
        encoding="utf-8",
    )
    hook_path.chmod(
        hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
    )

    (root / "policy/mojo.rego").write_text(
        "package main\n"
        "\n"
        "import rego.v1\n"
        "\n"
        "deny contains msg if {\n"
        '\tinput["meta-spec"]\n'
        "\tnot input.prereqs.runtime.requires.perl\n"
        '\tmsg := "Mojo child requires parent Perl runtime prerequisite in META.json."\n'
        "}\n",
        encoding="utf-8",
    )

    (root / "policy/semgrep-mojo.yml").write_text(
        "rules:\n"
        "  - id: mojo-no-hardcoded-secrets\n"
        "    languages: [generic]\n"
        "    severity: ERROR\n"
        "    message: Do not hardcode Mojolicious app->secrets literals in source code.\n"
        "    pattern-regex: '->secrets\\s*\\(\\s*\\[\\s*[''\"]'\n"
        "    paths:\n"
        "      include:\n"
        '        - "*.pm"\n'
        '        - "*.pl"\n'
        "      exclude:\n"
        '        - ".direnv/"\n'
        '        - "cover_db/"\n'
        '        - "policy/"\n',
        encoding="utf-8",
    )

    (root / ".agents/stack-mojo.md").write_text(
        "# Stack Rules — Mojolicious Child Layer\n\n"
        "- Never weaken parent Perl rules in `.agents/stack-perl.md`.\n"
        "- Inject CPAN framework dependencies through `harness.perl.extraPackages`.\n",
        encoding="utf-8",
    )

    (root / ".gitignore.d/20-mojo.ignore").write_text(
        "# Managed by simulated template-mojolicious-perl\nlog/\npublic/assets/\n",
        encoding="utf-8",
    )


def init_git_and_nix(target: Path) -> None:
    """Initialize git repo, generate flake.lock, and validate nix flake check."""
    run(["git", "init", "-b", "main"], cwd=target)
    run(["git", "config", "user.name", "CI"], cwd=target)
    run(["git", "config", "user.email", "ci@example.invalid"], cwd=target)
    run(["git", "add", "."], cwd=target)
    run(["nix", "flake", "update"], cwd=target)
    run(["git", "add", "flake.lock"], cwd=target)
    run(["nix", "flake", "check"], cwd=target)


def audit_ci_directory(nix_flake_dir: Path, target_dir: Path, *, check_gitlab: bool) -> None:
    """Run actionlint, zizmor --persona=pedantic, yamllint, and gitlab-ci schema checks."""
    cmd_parts = [
        f"cd {target_dir}",
        "actionlint",
        "zizmor --persona=pedantic .github",
        "yamllint -s .github",
    ]
    if check_gitlab:
        cmd_parts.append("yamllint -s .gitlab-ci.yml .gitlab")
        cmd_parts.append(
            "check-jsonschema --builtin-schema gitlab-ci .gitlab-ci.yml .gitlab/ci/*.yml"
        )
    shell_cmd = " && ".join(cmd_parts)
    run(["nix", "develop", "--command", "bash", "-euo", "pipefail", "-c", shell_cmd], cwd=nix_flake_dir)


def main() -> int:
    """Render and validate all variants, 2-layer/3-layer inheritance, and CI audits."""
    with tempfile.TemporaryDirectory(prefix="template-perl-test-") as tmp:
        tmp_path = Path(tmp)

        # 1. Variant 1: distribution + module_name=Demo::Core + ci_provider=both
        dist_dir = tmp_path / "demo-core"
        render_template(
            TEMPLATE_ROOT,
            dist_dir,
            {
                "project_type": "distribution",
                "project_name": "demo-core",
                "module_name": "Demo::Core",
                "project_description": "Demo strict Perl distribution",
                "ci_provider": "both",
            },
        )
        assert_distribution_both_layout(dist_dir)
        print("PASS [render-variant-1-distribution-Demo::Core-both]")

        # Nested 3-segment module_name check (App::Demo::Core -> lib/App/Demo/Core.pm)
        nested_dir = tmp_path / "demo-nested"
        render_template(
            TEMPLATE_ROOT,
            nested_dir,
            {
                "project_type": "distribution",
                "project_name": "demo-nested",
                "module_name": "App::Demo::Core",
                "ci_provider": "none",
            },
        )
        assert (nested_dir / "lib/App/Demo/Core.pm").is_file(), (
            "Nested module path lib/App/Demo/Core.pm not created"
        )
        print("PASS [render-nested-module-App::Demo::Core]")

        # 2. Variant 2: script + module_name=Demo::Tool + ci_provider=none
        script_dir = tmp_path / "demo-tool"
        render_template(
            TEMPLATE_ROOT,
            script_dir,
            {
                "project_type": "script",
                "project_name": "demo-tool",
                "module_name": "Demo::Tool",
                "project_description": "Demo strict Perl CLI script",
                "ci_provider": "none",
            },
        )
        assert_script_none_layout(script_dir)
        print("PASS [render-variant-2-script-Demo::Tool-none]")

        # 3. Variant 3: distribution + include_starter_code=false + ci_provider=gitlab
        nostarter_dir = tmp_path / "demo-nostarter"
        render_template(
            TEMPLATE_ROOT,
            nostarter_dir,
            {
                "project_type": "distribution",
                "project_name": "demo-nostarter",
                "module_name": "Demo::Empty",
                "project_description": "Demo strict Perl distribution without starter code",
                "include_starter_code": "false",
                "ci_provider": "gitlab",
            },
        )
        assert_distribution_no_starter_gitlab_layout(nostarter_dir)
        print("PASS [render-variant-3-distribution-no-starter-gitlab]")

        # 3b. Variant 4: distribution + include_benchmarks=false + ci_provider=both
        nobench_dir = tmp_path / "demo-nobench"
        render_template(
            TEMPLATE_ROOT,
            nobench_dir,
            {
                "project_type": "distribution",
                "project_name": "demo-nobench",
                "module_name": "Demo::NoBench",
                "include_benchmarks": "false",
                "ci_provider": "both",
            },
        )
        assert_no_benchmarks_layout(nobench_dir)
        print("PASS [render-variant-4-no-benchmarks]")

        # 4. 2-layer overlay test (template-base + template-perl, zero conflicts)
        layered_dir = tmp_path / "demo-layered"
        if TEMPLATE_BASE_ROOT.is_dir():
            render_template(
                TEMPLATE_BASE_ROOT,
                layered_dir,
                {
                    "project_name": "demo-core",
                    "project_description": "Demo 3-layer strict Perl project",
                    "lint_command": "./scripts/verify-perl.sh --lint",
                    "test_command": "./scripts/verify-perl.sh --unit",
                },
            )
            base_hashes = snapshot_hashes(layered_dir)
            render_template(
                TEMPLATE_ROOT,
                layered_dir,
                {
                    "project_type": "distribution",
                    "project_name": "demo-core",
                    "module_name": "Demo::Core",
                    "project_description": "Demo 3-layer strict Perl project",
                    "ci_provider": "both",
                },
                force=False,
            )
            after_hashes = snapshot_hashes(layered_dir)
            for rel, digest in base_hashes.items():
                assert after_hashes.get(rel) == digest, (
                    f"2-layer conflict: template-perl modified template-base file {rel}"
                )
            assert (layered_dir / "AGENTS.md").is_file()
            assert (layered_dir / "scripts/verify.sh").is_file()
            assert (layered_dir / ".gitignore").is_file()
            assert (layered_dir / ".copier-answers.perl.yml").is_file()
            assert (layered_dir / ".agents/stack-perl.md").is_file()
            print("PASS [overlay-2-layer-zero-conflict-sha256]")
        else:
            shutil.copytree(dist_dir, layered_dir)
            print("PASS [overlay-2-layer-static-check-only]")

        # 5. 3-layer simulated template-mojolicious-perl child inheritance
        apply_simulated_mojo_child(layered_dir)
        print("PASS [overlay-3-layer-simulated-mojo-child]")

        if shutil.which("nix"):
            # Real Nix + verify-perl.sh on 3-layer distribution overlay
            init_git_and_nix(layered_dir)

            # Verify child CPAN module injected via harness.perl.extraPackages is loadable
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "perl",
                    "-MJSON::MaybeXS",
                    "-e",
                    'my $out = JSON::MaybeXS->new->encode({ ok => 1 }); die unless $out =~ /ok/;',
                ],
                cwd=layered_dir,
            )
            print("PASS [extraPackages-JSON-MaybeXS-loadable]")

            # Verify shellHook synced both .gitignore.d fragments into .git/info/exclude
            exclude_text = (layered_dir / ".git/info/exclude").read_text(
                encoding="utf-8"
            )
            assert "# from .gitignore.d/10-perl.ignore" in exclude_text
            assert "# from .gitignore.d/20-mojo.ignore" in exclude_text
            assert "public/assets/" in exclude_text
            print("PASS [gitignore-d-sync-idempotent]")

            lint_proc = run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--lint"],
                cwd=layered_dir,
            )
            assert "PASS [hook:lint:50-mojo]" in lint_proc.stdout, lint_proc.stdout
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--unit"],
                cwd=layered_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-perl.sh",
                    "--security",
                ],
                cwd=layered_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--deep"],
                cwd=layered_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-perl.sh",
                    "--coverage",
                ],
                cwd=layered_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--perf"],
                cwd=layered_dir,
            )
            assert (layered_dir / "perf/REPORT.md").is_file()
            assert (layered_dir / "perf/summary.json").is_file()
            run_compare_bench_fixtures(layered_dir, tmp_path)
            print("PASS [compare-bench-fixtures]")
            run_record_history_fixtures(layered_dir, tmp_path)
            print("PASS [record-history-fixtures]")
            run_records_and_waiver_e2e(layered_dir, tmp_path)
            print("PASS [records-and-waivers-e2e]")
            if (layered_dir / "scripts/verify.sh").is_file():
                run(
                    ["nix", "develop", "--command", "./scripts/verify.sh"],
                    cwd=layered_dir,
                )
            print("PASS [gates-3-layer-distribution]")

            # Real Nix + verify-perl.sh on Variant 2 (script + Demo::Tool + ci_provider=none)
            init_git_and_nix(script_dir)
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--lint"],
                cwd=script_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--unit"],
                cwd=script_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-perl.sh",
                    "--security",
                ],
                cwd=script_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--deep"],
                cwd=script_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--perf"],
                cwd=script_dir,
            )
            print("PASS [gates-variant-2-script]")

            # Real Nix + verify-perl.sh on Variant 4 (include_benchmarks=false)
            init_git_and_nix(nobench_dir)
            nobench_perf = run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--perf"],
                cwd=nobench_dir,
            )
            assert "benchmarks disabled" in nobench_perf.stdout, nobench_perf.stdout
            print("PASS [gates-variant-4-no-benchmarks]")

            # Real Nix + verify-perl.sh on Variant 3 (distribution + no-starter + gitlab)
            init_git_and_nix(nostarter_dir)
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--lint"],
                cwd=nostarter_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--unit"],
                cwd=nostarter_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-perl.sh",
                    "--security",
                ],
                cwd=nostarter_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-perl.sh", "--deep"],
                cwd=nostarter_dir,
            )
            print("PASS [gates-variant-3-no-starter-gitlab]")

            # 6. Audit root .github + all 5 binary_cache variants
            audit_ci_directory(layered_dir, TEMPLATE_ROOT, check_gitlab=False)
            print("PASS [audit-root-github]")

            for cache in BINARY_CACHES:
                cache_dir = tmp_path / f"cache-{cache}"
                render_template(
                    TEMPLATE_ROOT,
                    cache_dir,
                    {
                        "project_type": "distribution",
                        "project_name": f"demo-{cache}",
                        "module_name": "Demo::Cache",
                        "ci_provider": "both",
                        "binary_cache": cache,
                    },
                )
                run(["git", "init", "-q", "-b", "main"], cwd=cache_dir)
                audit_ci_directory(layered_dir, cache_dir, check_gitlab=True)
                print(f"PASS [audit-binary-cache-{cache}]")

    return 0


if __name__ == "__main__":
    sys.exit(main())
