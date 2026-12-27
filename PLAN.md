# Implementation Plan — `template-perl`

> Based on the state of the art ([docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md)), the harness engineering base (`template-base`), and the conventions from `template-ansible` and `nix-template`.

## 1. Goal and Inheritance Contract (3 Layers)

`template-perl` is a strict Copier template for **modern Perl (v5.40+ / Nix Perl 5.42)** projects. It supports CPAN/module `distribution` and CLI `script` projects:

- **Inherits from `template-base`** through Copier overlay with no Git submodule and **zero file conflicts**.
- **Supports child templates** (`template-mojolicious-perl`, `template-dancer2-perl`, `template-catalyst-perl`, and others) through additive extension points.

| Layer | Copier Answers File | Role |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Generic harness (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-perl` | `.copier-answers.perl.yml` | Perl 5.42 Nix `flake-parts`, `perltidy`, `Perl::Critic`, `Test2::V0`, `Devel::Cover`, `cpan-audit` |
| 3. `template-<techno>-perl` | `.copier-answers.<techno>-perl.yml` | Framework extensions (Mojolicious, Dancer2, DBIx::Class, custom policy rules) |

### Guaranteed Inheritance Mechanisms
1. **Modular Nix `flake-parts` and CPAN injection (`nix/parts/`)**:
   - `nix/parts/00-harness.nix` defines the `perSystem.harness.*` options.
   - `nix/parts/10-perl.nix` exposes `perSystem.harness.perl.extraPackages` (a `ps: [ ... ]` function). A child template (`nix/parts/20-mojolicious.nix`) adds `ps.Mojolicious` and its CPAN modules into the single `perl.withPackages` interpreter. This stops Perl duplication and `PATH` conflicts.
2. **Additive check hooks (`scripts/verify.d/{lint,unit,security,deep}/*.sh`)**: `scripts/verify-perl.sh` runs its own gates first, then runs each executable child hook.
3. **Extensible policies and SAST (`policy/`)**: `conftest` loads all `policy/*.rego` files. `semgrep` loads all `policy/semgrep-*.yml` files.
4. **Extensible Perl configurations**: `.perlcriticrc` documents `equivalent_modules` and `extra_importers` for child frameworks (`Mojo::Base`, `Dancer2`). `cpanfile` defines the dependency contract for `cpan-audit` and `cdxgen`.
5. **Collision-free agent rules and ignore files**: `.agents/stack-perl.md` and `.gitignore.d/10-perl.ignore` (synced into `.git/info/exclude`).
6. **`include_starter_code` option** (`bool`, default `true`): Lets a child template add its own starter code in `lib/`, `script/`, or `t/` without file overwrites.

## 2. Copier Variables (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.perl.yml`
- `project_type`: `distribution` | `script` (default `distribution`)
- `project_name`: `str`, matches `^[a-z][a-z0-9_-]*$`
- `module_name`: `str`, matches `^[A-Z][A-Za-z0-9_]*(::[A-Z][A-Za-z0-9_]*)*$` (for example `App::Demo`)
- `project_description`: `str`
- `author`: `str` (default `Pythonpoison48`)
- `license`: `str` (default `MIT`)
- `default_branch`: `str` (default `main`)
- `min_perl_version`: `"v5.40"` | `"v5.42"` (default `"v5.40"`)
- `min_coverage_stmt`: `int` (default `85`)
- `min_coverage_branch`: `int` (default `70`)
- `include_benchmarks`: `bool` (default `true`)
- `perf_gate`: `both` | `cycles` | `walltime` | `report` (default `both`)
- `perf_max_regression_pct`: `int` (default `3`)
- `perf_max_walltime_regression_pct`: `int` (default `10`)
- `perf_max_startup_modules`: `int` (default `50`)
- `perf_waiver_min_gain_pct`: `int` (default `5`)
- `perf_waiver_min_ram_ratio`: `float` (default `1.5`)
- `include_starter_code`: `bool` (default `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (default `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (default `cachix`)

## 3. Repository and Output File Tree

```text
template-perl/
├── copier.yml
├── LICENSE
├── PLAN.md
├── README.md
├── docs/STATE_OF_THE_ART.md
├── .gitignore
├── .github/
│   ├── workflows/test-template.yml
│   └── zizmor.yml
├── tests/test_template.py
└── template/
    ├── {{ _copier_conf.answers_file }}.jinja
    ├── .agents/stack-perl.md.jinja
    ├── .envrc
    ├── .gitignore.d/10-perl.ignore
    ├── .perlcriticrc.jinja
    ├── .perltidyrc
    ├── .yamllint.yml
    ├── Build.PL.jinja                            (if project_type == distribution)
    ├── META.json.jinja                           (if project_type == distribution)
    ├── cpanfile.jinja
    ├── LICENSE.jinja
    ├── README.md.jinja
    ├── statix.toml
    ├── flake.nix.jinja
    ├── nix/parts/
    │   ├── 00-harness.nix
    │   ├── 10-perl.nix.jinja
    │   └── 15-perl-perf.nix                      (if include_benchmarks)
    ├── bench/                                    (if include_benchmarks)
    │   ├── records.json.jinja
    │   ├── lib/Local/{Bench,BenchStats,PerfPolicy}.pm.jinja
    │   └── 01-core.pl.jinja                      (if include_starter_code)
    ├── docs/
    │   └── PERFORMANCE_WORKFLOW.md.jinja         (if include_benchmarks)
    ├── lib/{{ module_path }}.pm.jinja            (if include_starter_code)
    ├── script/{{ project_name }}.pl.jinja        (if include_starter_code && script)
    ├── t/
    │   ├── 00-compile.t.jinja                    (if include_starter_code)
    │   ├── 01-basic.t.jinja                      (if include_starter_code, Test2::V0 + Type::Tiny)
    │   └── 02-property.t.jinja                   (if include_starter_code, seeded deterministic PBT)
    ├── xt/
    │   ├── author-pod.t                          (if distribution)
    │   ├── author-pod-coverage.t                 (if distribution)
    │   ├── author-vars.t                         (Test::Vars)
    │   └── perf/                                 (if include_benchmarks)
    │       ├── 01-leaks.t.jinja                  (if include_starter_code)
    │       ├── 02-regex-invariants.t.jinja
    │       └── 03-footprint.t.jinja              (if include_starter_code)
    │   ├── lib/Local/Fuzz.pm.jinja               (if include_benchmarks)
    │   └── fuzz/00-normalize-port.t.jinja        (if include_benchmarks && include_starter_code)
    ├── policy/
    │   ├── perl.rego.jinja
    │   └── semgrep-perl.yml
    ├── scripts/
    │   ├── check-coverage.pl.jinja
    │   ├── check-nixf.sh
    │   ├── verify-perl.sh.jinja
    │   ├── perf/                                 (if include_benchmarks)
    │   │   ├── ab-compare.sh
    │   │   ├── check-records.pl.jinja
    │   │   ├── compare-bench.pl.jinja
    │   │   ├── count-cycles.sh
    │   │   ├── new-function.pl.jinja
    │   │   ├── new-waiver.pl.jinja
    │   │   ├── parse-cachegrind.pl.jinja
    │   │   ├── profile.sh
    │   │   ├── record-history.pl.jinja
    │   │   ├── run-bench.sh
    │   │   ├── startup.sh.jinja
    │   │   └── verify-waivers.pl.jinja
    │   └── verify.d/{lint,unit,security,deep,perf}/.gitkeep
    ├── .github/                                  (if ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-perl/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep,perf}-perl.yml
    └── .gitlab-ci.yml + .gitlab/ci/perl-*.yml    (if ci_provider in [gitlab, both])
```

## 4. Quality Gate Layers (`./scripts/verify-perl.sh`)

All gates use the **silent-on-success** rule and set `NIX_ABORT_ON_WARN=true`.

1. **`--lint`**:
   - Nix, Shell, YAML, and CI base checks: `nix fmt -- --fail-on-change` (with `perltidy`), `statix`, `deadnix --fail`, `check-nixf.sh`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir . --redact`, `gitlab-ci` schema, `actionlint`, and `zizmor --persona=pedantic`.
   - Static Perl checks: Run `perl -Ilib -wc` on all `.pm`, `.pl`, and `.t` files. Run `perlcritic --profile .perlcriticrc` at severity 3 with `Community` and `Pulp` policies (compatible with `use v5.40;`, signatures, and `module_true`). Run `podchecker -warnings` in `distribution` mode, plus `xt/` author tests (`Test::Pod`, `Test::Pod::Coverage`, `Test::Vars`).
   - Hooks in `scripts/verify.d/lint/*.sh`.
2. **`--unit`**:
   - Runs the `t/` test suite with `yath test -Ilib -q` (`Test2::Harness` + `Test2::V0`), and falls back to `prove -lr` if needed. This suite includes seeded deterministic property tests (`t/02-property.t`) and `Type::Tiny` / `Type::Params` contract assertions.
   - Hooks in `scripts/verify.d/unit/*.sh`.
3. **`--security`**:
   - `perlcritic --profile .perlcriticrc --theme security --severity 5` (CERT Perl rules: blocks `eval "$str"`, 2-argument `open`, backticks, `no strict`, and unchecked system calls).
   - `semgrep` with `policy/semgrep-*.yml` (`generic`/regex rules that catch dangerous Perl patterns, `Taint::Runtime`, `eval`, 2-arg `open`, and string-form `system`).
   - `cpan-audit deps .` (CVE audit on `cpanfile` through `CPANSA::DB`).
   - `conftest test --policy policy` on `META.json` (in `distribution` mode) and config files.
   - CycloneDX SBOM creation (`cdxgen -t perl -o sbom-perl.cdx.json .` or `trivy fs --format cyclonedx`) and `trivy fs` (secrets, vulnerabilities, misconfigurations).
   - Hooks in `scripts/verify.d/security/*.sh`.
4. **`--deep`** (alias `--coverage`):
   - Measures coverage with `Devel::Cover` (`HARNESS_PERL_SWITCHES=-MDevel::Cover=-silent,1,+ignore,^t/,+ignore,^xt/ prove -lr t`) and `cover -report json`. Then `scripts/check-coverage.pl` checks strict thresholds (statement ≥ `min_coverage_stmt`%, branch ≥ `min_coverage_branch`%).
   - Runs `Perl::MinimumVersion` on `lib/` and `script/`.
   - Hooks in `scripts/verify.d/deep/*.sh`.
5. **`--perf`**:
   - Runs `xt/perf/` invariants (`Test::LeakTrace`, `re=debug` bytecode + ReDoS, `%INC` and `Devel::Size` budgets).
   - Runs `hyperfine` startup measurement (report-only).
   - Runs same-job A/B benchmark comparison (`ab-compare.sh`): Valgrind Cachegrind estimated cycles (`--cache-sim=yes --trace-children=yes`) and `Local::Bench` wall time with Mann-Whitney U + Cliff's delta. Writes `perf/REPORT.md` and `perf/summary.json`.
   - Hooks in `scripts/verify.d/perf/*.sh`.
6. **`--all`**: Runs `--lint`, `--unit`, `--security`, and `--deep` (`--perf` runs separately).

## 5. Checked Nix Packages (`nixos-unstable`)

- `00-harness.nix`: Common base (18 checked tools).
- `10-perl.nix`: `pkgs.perl.withPackages (ps: [ ps.PerlTidy ps.PerlCritic ps.PerlCriticCommunity ps.PerlCriticPulp ps.Test2Suite ps.Test2Harness ps.DevelCover ps.CPANAudit ps.PerlMinimumVersion ps.TestMinimumVersion ps.TestPod ps.TestPodCoverage ps.TestVars ps.TestWarnings ps.TestFatal ps.TestDeep ps.TypeTiny ps.ModuleBuildTiny ps.ModuleCPANfile ps.DevelNYTProf ] ++ lib.optionals (ps ? PerlCriticTooMuchCode) [ ps.PerlCriticTooMuchCode ] ++ cfg.perl.extraPackages ps)`, plus `pkgs.perlnavigator` and `pkgs.cdxgen`.
- `treefmt`: `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, and `programs.perltidy` (with `--profile=.perltidyrc`).

## 6. Test and Validation Plan (`tests/test_template.py`)

1. Render `distribution` (`ci_provider=both`, `module_name=Demo::Core`) and check all outputs (`Build.PL`, `META.json`, `lib/Demo/Core.pm`, `xt/`).
2. Render `script` (`ci_provider=none`) and check `script/*.pl`, plus the absence of `Build.PL`, `META.json`, and CI files.
3. Render with `include_starter_code=false`.
4. **2-layer overlay test**: Apply `template-base` and `template-perl` with zero conflicts.
5. **3-layer inheritance test**: Add a simulated child layer (`nix/parts/20-mojo.nix` that adds a CPAN module through `harness.perl.extraPackages`, `scripts/verify.d/lint/50-mojo.sh`, `policy/mojo.rego`, `.agents/stack-mojo.md`, and `.gitignore.d/20-mojo.ignore`). Then run `nix flake update`, `nix flake check`, and `./scripts/verify-perl.sh` with `--lint`, `--unit`, `--security`, and `--deep`.
