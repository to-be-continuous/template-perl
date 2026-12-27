# template-perl

Strict, reproducible, and inheritable Copier template for modern **Perl (v5.40 / v5.42 on Nix Perl 5.42)** projects (`distribution` or `script`). Designed to overlay cleanly on top of `template-base` with zero file conflicts and to act as a composable parent layer for framework-specific child templates (`template-mojolicious-perl`, `template-dancer2-perl`, `template-catalyst-perl`).

## 3-Layer Zero-Conflict Architecture

| Layer | Answers File | Ownership |
| :--- | :--- | :--- |
| 1. `template-base` | `.copier-answers.yml` | Generic harness (`AGENTS.md`, `.gitignore`, `.githooks/`, `lefthook.yml`, `scripts/verify.sh`, worktrees) |
| 2. `template-perl` | `.copier-answers.perl.yml` | Modular Nix `flake-parts` + unified `perl.withPackages`, `perltidy`, `Perl::Critic` (`Community` + `Pulp`), `Test2::V0` + `yath`, `Devel::Cover`, `cpan-audit`, `cdxgen` + `trivy`, OPA/Semgrep |
| 3. Child template (e.g. `template-mojolicious-perl`) | `.copier-answers.mojolicious-perl.yml` | `nix/parts/20-*.nix` (injects CPAN packages via `harness.perl.extraPackages`), `scripts/verify.d/*/*.sh`, `policy/*.rego`, `policy/semgrep-*.yml`, `.agents/stack-*.md`, `.gitignore.d/20-*.ignore` |

### Inheritability Mechanisms

- **Auto-discovered `flake-parts` modules (`nix/parts/*.nix`)**: `00-harness.nix` defines composable `perSystem.harness.*` options; `10-perl.nix` exposes `perSystem.harness.perl.extraPackages` (`listOf (ps: [ ... ])`) so multiple child layers inject CPAN modules into the single unified `perl.withPackages` interpreter with zero `PATH` conflicts.
- **Idempotent ignore fragments (`.gitignore.d/*.ignore`)**: synced into `.git/info/exclude` inside the `00-harness.nix` shell hook so layers never collide on `.gitignore`.
- **Additive verification hooks (`scripts/verify.d/{lint,unit,security,deep,perf}/*.sh`)** and **additive policies (`policy/*.rego`, `policy/semgrep-*.yml`)**.
- **Extensible Perl configurations**: `.perlcriticrc` documents `equivalent_modules` and `extra_importers` for child frameworks (`Mojo::Base`, `Dancer2`); `cpanfile` declares the portable CPAN contract.
- **`include_starter_code: false`**: lets child framework templates skip starter `lib/`, `script/`, and `t/` files cleanly.

## Quality Gates (`./scripts/verify-perl.sh`)

All gates enforce silent-on-success (`PASS`/`FAIL`) output and `NIX_ABORT_ON_WARN=true`.

1. **`--lint`**: `treefmt` (`nixfmt --strict`, `shfmt`, `taplo`, `perltidy`), `statix`, `deadnix --fail`, `nixf-tidy`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir`, `gitlab-ci` schema, `actionlint`, `zizmor --persona=pedantic`, `perl -Ilib -wc`, `perlcritic --profile .perlcriticrc`, `podchecker -warnings` (distribution), author tests in `xt/` (`Test::Pod`, `Test::Pod::Coverage`, `Test::Vars`), `bench/records.json` & waiver policy check (`scripts/perf/check-records.pl`), plus `scripts/verify.d/lint/*.sh`.
2. **`--unit`**: `yath test -Ilib -q` (`Test2::V0` + `Type::Tiny` + seeded property tests), plus `scripts/verify.d/unit/*.sh`.
3. **`--security`**: `perlcritic --force --theme security --severity 5` (ignores all annotations), `semgrep` over all `policy/semgrep-*.yml`, `cpan-audit deps .`, CycloneDX SBOM (`cdxgen` / `trivy`), `conftest` over all `policy/*.rego`, `trivy fs` (SARIF), plus `scripts/verify.d/security/*.sh`.
4. **`--deep`** (alias `--coverage`): `Devel::Cover` statement (`>= min_coverage_stmt%`) and branch (`>= min_coverage_branch%`) threshold check via `scripts/check-coverage.pl`, `Perl::MinimumVersion` syntax audit (`perlver`), differential fuzzing (`xt/fuzz/`, `10000` iterations, `100000` on scheduled CI), plus `scripts/verify.d/deep/*.sh`.
5. **`--perf`**: `xt/perf/` invariants (`Test::LeakTrace`, `re=debug` bytecode + ReDoS, `%INC` and `Devel::Size` budgets), `hyperfine` startup report, same-job A/B benchmark comparison (Cachegrind estimated cycles + Mann-Whitney U / Cliff's delta wall time), measured lint-waiver re-verification (`verify-waivers.pl`), default-branch trend history (`record-history.pl`), plus `scripts/verify.d/perf/*.sh`. Set `PERF_BASE_SHA` to enable regression gating; otherwise it runs in report mode. Local profiling uses `./scripts/perf/profile.sh` (`Devel::NYTProf`).
6. **`--all`**: runs `--lint`, `--unit`, `--security`, and `--deep` in order (`--perf` runs separately).

## Usage with `template-base`

```bash
# 1. Apply the base agent harness
copier copy gh:to-be-continuous/template-base ./my-project \
  -d lint_command="./scripts/verify-perl.sh --lint" \
  -d test_command="./scripts/verify-perl.sh --unit"

# 2. Overlay template-perl (zero file conflicts)
copier copy gh:to-be-continuous/template-perl ./my-project

# 3. Initialize Git, flake.lock, and hooks
cd ./my-project
git init && git add .
nix flake update
nix develop --command lefthook install

# 4. Run quality gates
nix develop --command ./scripts/verify-perl.sh --lint
nix develop --command ./scripts/verify-perl.sh --unit
nix develop --command ./scripts/verify-perl.sh --security
nix develop --command ./scripts/verify-perl.sh --deep
```

## Independent Layer Updates

```bash
copier update -a .copier-answers.yml
copier update -a .copier-answers.perl.yml
```
