# State of the Art (SOTA) 2025–2026: Quality, Security, and Harness Engineering for Modern Perl (`template-perl`)

> **Scope**: Modern Perl (`5.38`, `5.40`, `5.42`, `5.44`) — CLI scripts, business applications, and CPAN distributions.
> **Goal**: Design a strict, inheritable Copier template (`template-perl`). It overlays `template-base` and supports child templates (`template-mojolicious-perl`, `template-dancer2-perl`, and others).
> **Evaluation baseline**: Reproducible open-source toolchain in Nixpkgs (`flake-parts`), checked in 2025–2026. This document separates production-ready tools from legacy, niche, or academic tools.

---

## 1. Executive Summary

The Perl ecosystem modernized rapidly between 2023 and 2026. Major releases **Perl 5.38** (July 2023), **Perl 5.40** (June 2024), **Perl 5.42** (July 2025), and **Perl 5.44** (July 2026) sharply cut legacy syntax debt. A single pragma (`use v5.40;` or `use v5.42;`) now replaces a full block of manual guards and third-party CPAN modules.

At the same time, tool maturity for quality and security varies widely by discipline. Formatting (`Perl::Tidy`), unit tests (`Test2::V0`, `yath`), code coverage (`Devel::Cover`), and supply chain audits (`CPAN::Audit`, CPANSec, CycloneDX) reach solid production quality. By contrast, dataflow static security analysis (SAST), static typing, mutation testing, and coverage-guided fuzzing have structural blind spots. The `template-perl` design must compensate for these gaps.

### 1.1 Maturity by Discipline in 2026

| Discipline | Maturity Level | Reference Tools (Production) | Major Limits in 2026 |
| :--- | :--- | :--- | :--- |
| **Pragmas & modern language** | High | `use v5.40;` / `use v5.42;`, `autodie`, `feature 'class'` (Corinna), `Object::Pad` | `class` is still in progress (roles and MOP are still incomplete). |
| **Packaging & reproducibility** | Medium to High | `cpanfile`, `Module::Build::Tiny`, `Carton`, `App::cpm`, Nix `perl.withPackages` | CPAN has no universal native lockfile outside `Carton` and `Carmel`. |
| **Formatting & imports** | High | `Perl::Tidy` (`perltidy --assert-tidy`), `App::perlimports`, `treefmt-nix` | `perlimports` has no native `treefmt-nix` module yet (needs custom config). |
| **Static linting & POD** | High (with friction) | `perl -wc`, `Perl::Critic` + `Community` + `TooMuchCode`, `Pod::Checker`, `PerlNavigator` | `PPI` lags behind `class`/`field`/`method` syntax; no native SARIF output. |
| **Types & metrics** | Medium | `Type::Tiny` / `Type::Params` (runtime), `Perl::Metrics::Lite`, `Test::Vars` | No reliable compile-time static type checker exists. |
| **SAST, Taint & Supply Chain** | Medium (weak SAST, solid SCA) | `Perl::Critic` (`security` theme), `perl -T`, `CPAN::Audit`, `cdxgen` + `Trivy`, `betterleaks`, `Conftest` | **CodeQL does not support Perl**; **Semgrep has no Perl AST parser** (`generic` only). |
| **Unit tests & coverage** | Very High | `Test2::V0`, `yath` (`Test2::Harness`), `Devel::Cover`, `Devel::NYTProf` | `cover` has no native `--fail-under` option (CI needs a threshold script). |
| **PBT, Fuzzing & Mutation** | Very Low | Randomized loops with `Test2::V0` + `Faker`, `AFL++` (XS/CLI only) | `Devel::Mutator` and `Test::LectroTest` are abandoned; no coverage-guided pure-Perl fuzzer exists. |

### 1.2 Structural Changes in 2025–2026

Four changes shape the technical base of a modern Perl template:

1. **Baseline `use v5.40;` / `use v5.42;`**:
   - `use v5.36;` made subroutine signatures stable (`sub foo ($x, $y = 1)`). It also turned on `strict` and `warnings` implicitly, and turned off dangerous `indirect` and `multidimensional` features.
   - `use v5.38;` turned off `bareword_filehandles`, turned on `module_true` (removes the technical need for a trailing `1;` in `.pm` files), and added `use feature 'class'` (Corinna).
   - **Perl 5.40 (June 2024)** moved `try`/`catch` and the `builtin` namespace (`true`, `false`, `is_bool`, `blessed`, `weaken`, `trim`, `indexed`, and more) out of experimental status. It also added `__CLASS__` and the `:reader` attribute to Corinna.
   - **Perl 5.42 (July 2025)** added `:writer` and private lexical methods (`my method`) to Corinna. It also turned off the apostrophe package separator (`Foo'Bar`) and added experimental `any` and `all` operators.
   - **Perl 5.44 (July 2026)** adds experimental named parameters in signatures (`sub f ($x, :$alpha)`). It also improves signature error messages on methods and updates to Unicode 17.0.
2. **Corinna and `Object::Pad`**: The native object system (`use feature 'class';`) works well for simple components starting in 5.40/5.42. For advanced needs (roles, complex inheritance, metaprogramming), use `Object::Pad` (Paul Evans's testbed for Corinna) or `Moo` + `Type::Tiny`.
3. **Supply Chain Security Maturity (CPANSec)**: The **CPANSec** group now operates as an official MITRE CVE Numbering Authority (CNA) for Perl and CPAN. It maintains `CPANSA::DB` for `cpan-audit` and standardizes CycloneDX SBOM creation through `SBOM::CycloneDX` and `cdxgen`.
4. **Modern Test Harness and IDE**: **`Test2::V0` + `yath`** replaces `Test::More` + `prove` for new repositories. **`PerlNavigator`** (`pkgs.perlnavigator`) is now the primary LSP server.

> **Baseline choice for `template-perl`**: Target **`Perl 5.42`** (or **`5.40`** minimum) in Nixpkgs (`pkgs.perl542` / `pkgs.perl540`). Put `use v5.40;` at the top of every Perl file, and wrap every check in silent-on-success gates.

---

## 2. Detailed Taxonomy (8 Categories)

### Category 1 — Packaging, Dependency Management, Nix Reproducibility, and Formatting

#### 1.1 Dependency Declaration and Resolution: `cpanfile`, `Carton`, `cpanm`, `cpm` vs Nix

A modern repository has two goals. First, it needs **CPAN portability** (standard metadata for non-Nix users and SCA tools). Second, it needs **bit-for-bit reproducibility** (an isolated Nix environment with no network access in CI).

* **`cpanfile`** *(Production — Recommended)*: Standard format to declare dependencies by phase (`runtime`, `test`, `configure`, `develop`). It serves as the single source of truth for `Carton`, `cpm`, `cpanm`, `Module::Build::Tiny`, `cpan-audit`, and `cdxgen`.
* **`Carton`** *(Production — Non-Nix application deployments)*: Equivalent to Bundler or Poetry. It creates a `cpanfile.snapshot` file that locks the exact dependency tree in a `local/` folder. Use it when you deploy web apps (`Mojolicious`, `Dancer2`) in containers without Nix.
* **`App::cpm` (`cpm`)** *(Production — Non-Nix CI)*: Fast pure-Perl concurrent CPAN client. It installs `cpanfile` dependencies in parallel, much faster than `cpanm` (`App::cpanminus`).
* **Nix `perl.withPackages` / `pkgs.perl542Packages` (or `pkgs.perl540Packages` / `pkgs.perlPackages`)** *(Production — `template-perl` base)*: Nixpkgs supplies an isolated interpreter and compiled modules in `/nix/store`. This includes XS extensions such as `Type::Tiny::XS`, `Devel::Cover`, and `Devel::NYTProf`. Versioned sets (`perl540Packages`, `perl542Packages`) keep exact ABI alignment between the interpreter and XS modules. For the rare CPAN modules missing from Nixpkgs, add `buildPerlPackage` or `buildPerlModule` (created with `nix-generate-from-cpan`) in an overlay.

**Recommended hybrid strategy for `template-perl`**: Nix drives the `devShell` and CI in a 100% hermetic way through `perl.withPackages`. Keep `cpanfile` at the repository root to document the CPAN contract, feed `cpan-audit deps .`, and support CycloneDX SBOM creation with `cdxgen`.

#### 1.2 CPAN Distribution Build Tools

| Tool | Complexity | Author Dependencies | XS Support | Copier Inheritance | `template-perl` Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Module::Build::Tiny`** | Very low (~200 lines) | Minimal | Limited (pure Perl recommended) | Excellent (one-line `Build.PL`) | **Recommended default** (`project_type: distribution`) |
| **`ExtUtils::MakeMaker`** | Medium (`Makefile.PL`) | Perl core (zero external deps) | Full (C/XS) | Good, but verbose | Optional (only if you need XS code) |
| **`Minilla`** | Low (convention over config) | Moderate | Through `Module::Build::Tiny` or `EUMM` | Good for releases (`minil release`) | Optional for CPAN releases |
| **`Dist::Zilla` (`dzil`)** | High (`dist.ini`, plugins) | Very heavy (dozens of modules) | Through plugins | Poor (author dependency hell risk) | **Exclude from base template** |

For an inheritable template aimed at developers and AI agents, **`Module::Build::Tiny`** with an explicit `cpanfile` removes opaque file generation (`dist.ini` rewriting code on the fly). You can run and test the source repository directly without a hidden pre-build step.

#### 1.3 Formatting and Import Management

* **`Perl::Tidy` (`perltidy` v20260826)** *(Production — Mandatory)*: Reference formatter for Perl.
  - Fix mode: `perltidy -b -bext='/' <files>` (rewrites files in place with no `.bak` files).
  - Read-only CI check mode: **`perltidy --assert-tidy`** (or `-ast`). This flag compares the MD5 hashes of the input and formatted streams. It writes no `.tdy` file and exits non-zero if a file does not match. Do not combine `--assert-tidy` with `--quiet` (`-q`) if you want error diagnostics.
  - 5.40/5.42 support: Use a recent version (`>= 2025`) to indent `class`, `field`, `method`, `try`/`catch`, and `:reader`/`:writer`/`:param` attributes correctly.
* **`App::perlimports` (`perlimports`)** *(Production — Recommended)*: Like `goimports`, it cleans, sorts, and makes import lists explicit (`use Scalar::Util qw(blessed);`). It also removes unused imports and stops namespace pollution.
  - Fix mode: `perlimports -i lib t`.
  - CI check mode: `perlimports --lint lib t`.
  - Configuration: Put `perlimports.toml` (or `.perlimports.toml`) at the repository root. Use explicit TOML booleans (with no `no_` prefix).
* **`treefmt-nix` integration**:
  - `treefmt-nix` includes a native **`programs.perltidy.enable = true;`** module (using `pkgs.perlPackages.PerlTidy` or the configured package).
  - `perlimports` has no native `programs.perlimports` module in `treefmt-nix` in 2026. Add it as a custom formatter through `settings.formatter.perlimports` (when available in Nixpkgs or an overlay).

---

### Category 2 — Static Compilation, Strict Pragmas, and Semantic Linting

#### 2.1 Native Syntax Check: `perl -wc`

The command `perl -Ilib -wc <file>` compiles the file with all warnings on, without running the main body.

> **Security and side-effect warning**: Unlike a pure lexical parser, `perl -c` **runs all `BEGIN` blocks and `use` statements** during compilation. Never run it on untrusted code outside a sandbox. In CI on trusted repository code, `perl -wc` stays the essential first gate because only the Perl interpreter checks the exact 5.40/5.42 grammar.

#### 2.2 Modern Strict Pragmas (`use v5.40;`, `autodie` vs `FATAL warnings`)

In Perl 5.40+, the standard header replaces a full stack of legacy pragmas:

| Effect | Perl < 5.36 (Legacy) | Perl 5.40 (`use v5.40;`) | Perl 5.42 (`use v5.42;`) |
| :--- | :--- | :--- | :--- |
| `strict` & `warnings` | Manual (`use strict; use warnings;`) | **Implicit** | **Implicit** |
| Subroutine signatures | Experimental | **Stable and active** | **Stable and active** |
| `indirect` & `multidimensional` | CPAN modules (`no indirect;`) | **Off natively** | **Off natively** |
| `bareword_filehandles` | CPAN module (`no bareword::filehandles;`) | **Off natively** | **Off natively** |
| `module_true` (no trailing `1;`) | Absent | **Active** | **Active** |
| `try` / `catch` & `builtin` | CPAN modules (`Try::Tiny`, `Scalar::Util`) | **Stable and active** | **Stable and active** |
| `'` separator (`Foo'Bar`) | Active | Active | **Off natively** |

**Why avoid `use warnings FATAL => 'all';` in production?**
Making all warnings fatal globally is a known anti-pattern in modern Perl:
1. A minor Perl update can add a new warning category and crash working production code.
2. Fatal warnings can spread into third-party dependencies that do not expect a `warn` call to throw an exception.

**Strict alternative in `template-perl`**:
* In production code: Use `use v5.40;` and `use autodie;` (or `use autodie qw(:all);` when `IPC::System::Simple` is present to cover `system()` and `exec()`). This turns failed system calls (`open`, `close`, `mkdir`, and others) into typed `autodie::exception` objects.
* In CI tests: Keep zero tolerance for warnings with `Test::Warnings` or `Test2::V0` (`no_warnings { ... }`), plus `perl -wc`.

#### 2.3 `Perl::Critic` and Its Policy Ecosystem

**`Perl::Critic` (v1.156)** is the main semantic static analyzer for Perl. It uses `PPI` and groups rules into 5 severity levels: `5` (*gentle*), `4` (*stern*), `3` (*harsh*), `2` (*cruel*), and `1` (*brutal*).

* **Severity choice (1 vs 2 vs 3)**:
  - **Raw severity 1 (*brutal*)**: Not practical as a default in 2026. It turns on dated *Perl Best Practices* (2005) style rules that clash with modern idioms. For example, it can reject `use v5.40`, force strict POD on private subs, or block idiomatic post-conditions. It creates heavy false positives and pushes AI agents to add `## no critic` comments.
  - **Curated severity 3 (*harsh*) or 2 (*cruel*)**: **Recommended choice**. Start at `severity = 3` (or `2`). Turn on important severity 1 and 2 rules explicitly (security, complexity, bugs), and turn off the few rules that conflict with Perl 5.40+.
* **Essential extensions in 2026**:
  - **`Perl::Critic::Community` (v1.0.4)** *(Production — Mandatory)*: Official successor to **`Perl::Critic::Freenode`** (old deprecated name). It gives 18 modern policies for real bugs: `AmpersandSubCalls`, `ArrayAssignAref`, `BarewordFilehandles`, `ConditionalDeclarations`, `ConditionalImplicitReturn`, `DeprecatedFeatures`, `DiscouragedModules`, `DollarAB`, `Each`, `EmptyReturn`, `IndirectObjectNotation`, `LexicalForeachIterator`, `POSIXImports`, `PreferredAlternatives`, `Prototypes`, `SplitQuotedPattern`, `StrictWarnings`, and `Threads`.
  - **`Perl::Critic::TooMuchCode` (v0.19)** *(Production — Recommended)*: Finds dead code and redundancy: `ProhibitUnusedImport`, `ProhibitUnusedInclude`, `ProhibitUnusedConstant`, `ProhibitDuplicateLiteral`, `ProhibitDuplicateSub`, `ProhibitLargeTryBlock`, `ProhibitLargeBlock`, `ProhibitExtraStricture`, `ProhibitUnnecessaryScalarKeyword`, `ProhibitUnnecessaryUTF8Pragma`, and `ExcessiveColons`.
  - **`Perl::Critic::StricterSubs` (v0.08)** *(Production — Optional)*: Checks that called subroutines exist and that imports match declarations. It helps on procedural code, but can create noise with metaprogramming and dynamic methods.
  - **`Perl::Critic::Pulp`**, **`Perl::Critic::Bangs`**, and **`Perl::Critic::Moose`** *(Targeted)*: `Pulp` adds strong compatibility and subtle-bug checks (for example `ProhibitDuplicateHashLiteralKeys`, `ProhibitUseQuotedVersion`). `Bangs` improves variable and comment clarity (`ProhibitVagueNames`, `ProhibitBitwiseOperators`). Turn on `Moose` only in child templates that use Moose.
* **Known friction between `PPI` (v1.292) / `Perl::Critic` and Perl 5.40/5.42**:
  - `Modules::RequireEndWithOne` clashes with `module_true` (`use v5.38+`) if you omit the trailing `1;`. Either turn off `[-Modules::RequireEndWithOne]` under `v5.40+`, or keep `1;` for universal tool compatibility.
  - `Subroutines::RequireArgUnpacking` can report false positives on native signatures (`sub foo ($a, $b)`). Turn off `[-Subroutines::RequireArgUnpacking]` when you use native signatures.
  - `Subroutines::RequireFinalReturn` can report false positives on native `try`/`catch` blocks without a trailing semicolon.
  - `Modules::ProhibitExcessMainComplexity` sometimes counts `class`/`field`/`ADJUST` declarations outside `sub` blocks toward main complexity.
* **SARIF output**: `perlcritic` has **no native SARIF output**. Format output with `--verbose "%f:%l:%c:%s:%p:%m\n"` and convert it to SARIF 2.1.0 with a small Perl/jq script in CI, or use an external aggregator (for example MegaLinter).

#### 2.4 Minimum Version, POD, and Language Servers (LSP)

* **`Perl::MinimumVersion` (v1.44)** and **`Perl::MinimumVersion::Fast` (v0.22)** + **`Test::MinimumVersion`** *(Production — Recommended)*: Check that code syntax does not exceed the declared version (`use v5.40;` and `cpanfile`). `Perl::MinimumVersion::Fast` uses `Compiler::Lexer`, runs much faster, and tracks syntax up to Perl 5.42/5.44.
* **`Pod::Checker` (`podchecker`)**, **`Test::Pod`**, and **`Test::Pod::Coverage`** *(Production — Recommended for `distribution`)*: `podchecker` ships in Perl core and checks POD syntax from the CLI with zero dependencies. Run `Test::Pod` and `Test::Pod::Coverage` in author tests (`xt/`) to make sure every public subroutine in a CPAN distribution has POD docs.
* **LSP (`PerlNavigator` vs `PLS`)**:
  - **`PerlNavigator`** (`pkgs.perlnavigator`) *(Production — Main standard)*: Maintainers update it actively, and Nixpkgs, Debian, and Ubuntu package it. It runs `perl -c`, `perlcritic`, `perltidy`, and multi-directory `@INC` resolution with minimal setup.
  - **`PLS` (`FractalBoy/PLS`)** *(Slow maintenance)*: Lightweight pure-Perl server. It works, but gets fewer updates than `PerlNavigator` in 2025–2026.

---

### Category 3 — Advanced Static Analysis, Bug Detection, Types, and Metrics

The dynamic nature of Perl limits advanced static analysis (see Category 7). Reliable tools combine PDOM parsing (`PPI`), compiled opcode inspection (`B::*`), and runtime type contracts.

* **`Perl::Critic::TooMuchCode`** *(Production)*: First dead-code filter. It catches unused `qw(...)` imports, unreferenced `use` modules, dead constants, and duplicate subroutines.
* **`Test::Vars` (`App::perlvars`) vs `Test::UnusedVars`** *(Production with 5.40+ caveat)*: `Test::Vars` checks symbol tables and compiled lexicals to find unused `my` variables. Note that `perl -w` does not always report them. `Test::UnusedVars` is only a legacy `Dist::Zilla` alias. Use `Test::Vars` or the `perlvars` CLI directly. *Caveat*: watch for possible false positives on Corinna 5.40+ `field` declarations.
* **`Test::Compile`** *(Production)*: Checks isolated compilation of all `.pm` modules and `.pl` scripts in clean `$^X -c` subprocesses. It is 100% compatible with Perl 5.40, 5.42, and 5.44 because it calls the current Perl binary.
* **`B::Lint`** *(Legacy / Abandoned — Exclude)*: Perl core removed it in 5.20, and CPAN maintainers no longer update it. Its direct opcode-tree inspection breaks on modern syntax. Do not include it in `template-perl`.
* **Runtime type validation: `Type::Tiny` + `Types::Standard` / `Types::Common` + `Type::Params`** *(Production — Recommended)*:
  - Main standard to compensate for the lack of static typing. `Type::Tiny` compiles constraints into fast Perl code (and accelerates them in C when `Type::Tiny::XS` is present).
  - Works with all OO styles (`Corinna`, `Object::Pad`, `Moo`, `Moose`) and procedural functions through `Type::Params` (`signature_for` / `signature`).
* **AST parsers, lexers, and alternative compilers**:
  - **`PPI` (v1.292)**: Standard document-level static parser. `Perl::Critic` and `Perl::Metrics::Lite` use it.
  - **`Compiler::Lexer`**: Fast XS lexer. `Perl::MinimumVersion::Fast` uses it.
  - **`RPerl`** *(Niche / Experimental — Exclude)*: Compiles a strictly typed subset of Perl 5 to C++. It has very low industry adoption, rigid syntax, and poor compatibility with modern CPAN.
* **Complexity metrics**:
  - **`Perl::Metrics::Lite`** *(Production — Recommended for separate reporting)*: Lightweight successor to older **`Perl::Metrics::Simple`**. It computes lines of code, subroutine counts, and McCabe cyclomatic complexity with `PPI`.
  - In `template-perl`, built-in `Perl::Critic` policies (`Subroutines::ProhibitExcessComplexity` with `max_mccabe = 15` and `Modules::ProhibitExcessMainComplexity`) usually work well as blocking gates without adding more tools.

---

### Category 4 — Security SAST, Taint Mode, Policy-as-Code, Secrets, and Supply Chain

#### 4.1 Perl Taint Mode (`perl -T` / `Taint::Runtime`)

* **Native Taint Mode (`perl -T` / `perl -t`)** *(Targeted Production)*: Built-in dynamic taint tracking in the Perl interpreter. It marks all external data (`@ARGV`, `%ENV`, file and network input) as tainted. It blocks sensitive operations (`system`, `exec`, write `open`, `eval`, `unlink`) until a capturing regex validates the data.
  - **Status in 5.38–5.42**: Still active by default in standard binaries (including Nixpkgs). Only custom builds with `-DNO_TAINT_SUPPORT` or `-DSILENT_NO_TAINT_SUPPORT` (a 3–5% speed gain) turn it off.
  - **Real limits**: It does not stop SQL injection (`DBI` does not check the taint flag on raw queries) or naive untainting (`$x =~ /(.*)/s; my $clean = $1;`). It also conflicts often with modern web frameworks and dynamic `@INC` loading. Use it mostly for privileged CLI scripts or exposed parsers.
* **`Taint::Runtime`** *(Abandoned — Forbidden)*: Last version `0.03` dates from 2007. It manipulates internal `PL_tainted` XS symbols that break or segfault on Perl 5.38–5.42. Never use it.

#### 4.2 SAST: `Perl::Critic` Security, `Semgrep`, and `CodeQL`

You must stay realistic about multi-language SAST for Perl in 2026:

1. **`CodeQL` (GitHub)**: **No Perl support**. Perl is not in the official extractors, and no reliable community extractor exists because of Perl's dynamic grammar.
2. **`Semgrep`**: **No native Perl AST parser**. Semgrep can only scan Perl in **`language: generic`** mode (whitespace- and block-aware pattern matching, with metavariables limited to simple `[A-Za-z0-9_]+` identifiers) or `regex` mode. It does **no dataflow taint analysis** in Perl.
   - *Practical value despite this limit*: Custom Semgrep `generic`/`regex` rules add value in `template-perl` as a fast guardrail with **native SARIF output**. They catch risky patterns that `Perl::Critic` misses by default. Examples include unsafe deserialization (`Storable::thaw`, `YAML::Load` instead of `YAML::PP`) and direct `DBI` interpolation (`->do("... $var")`, `->prepare("... $var")`). They also catch interpolated single-argument `system()`, weak password hashes (`Digest::MD5`, `Digest::SHA1`), and obvious ReDoS patterns.
3. **`Perl::Critic` — Security Policies (CERT Perl Secure Coding)** *(Production — Mandatory)*: The real syntactic SAST foundation for Perl. Set these critical policies to maximum severity (`severity = 5`):
   - `BuiltinFunctions::ProhibitStringyEval` (blocks arbitrary code execution through `eval "$str"`).
   - `InputOutput::ProhibitTwoArgOpen` (blocks command injection through `open my $fh, $user_file`).
   - `InputOutput::ProhibitBacktickOperators` (blocks `` `...` `` and `qx{}`; forces list-form `IPC::Open3` or `IPC::Run3`).
   - `TestingAndDebugging::ProhibitNoStrict` and `TestingAndDebugging::ProhibitNoWarnings` (blocks symbolic references).
   - `InputOutput::RequireCheckedSyscalls` and `InputOutput::RequireCheckedOpen` (prevents silent errors; compatible with `use autodie;`).
   - `Community::BarewordFilehandles`, `Community::IndirectObjectNotation`, `Community::DiscouragedModules`, `Community::StrictWarnings`, and `Community::Prototypes`.
   - `RegularExpressions::ProhibitComplexRegexes` (lowers ReDoS risk and stops unreadable regexes).

#### 4.3 Supply Chain, Vulnerabilities, SBOM, Secrets, and Policy-as-Code

* **`CPAN::Audit` (`cpan-audit`)** *(Production — Mandatory)*: Scans dependencies (`cpan-audit deps .`, reading `cpanfile`, `cpanfile.snapshot`, or `META.json`) and installed modules (`cpan-audit installed`) against **`CPANSA::DB`**, which **CPANSec** (official MITRE CNA) maintains.
  - CI exit code: Since v1.001, it returns `0` when clean, or `64 + N` when it finds `N` security advisories. Use `--exit-zero` for non-blocking audits.
  - Structured output: Supports JSON format (but no native SARIF).
  - *Hermetic Nix limit*: The Nix `CPAN::Audit` package embeds the advisory database (pinned in `flake.lock`). Update `flake.lock` regularly to keep the CVE database current.
* **CycloneDX SBOM and Trivy (`cdxgen` + `SBOM::CycloneDX` + `trivy sbom`)** *(Production — Recommended)*:
  - **`cdxgen`** (`cdxgen -t perl --output sbom.cdx.json .`) reads `cpanfile`, `cpanfile.snapshot`, and `META.json` natively. It creates a standard CycloneDX SBOM with `pkg:cpan/...` Package URLs.
  - **`SBOM::CycloneDX`** (CPAN, ECMA-424) gives a native Perl option to create or edit CycloneDX SBOMs and VEX/VDR documents in code.
  - **`trivy sbom --scanners vuln,license --format sarif --output trivy.sarif sbom.cdx.json`** reads the CycloneDX SBOM to audit CVEs and licenses with **native SARIF output**.
* **Secret detection: `betterleaks`** *(Production — Mandatory, inherited from `template-base`)*: Active successor to Gitleaks (now feature-frozen). Zach Rice created it, and Nixpkgs packages it (`pkgs.betterleaks`). It improves BPE entropy detection and supports filesystem scans (`betterleaks fs .`) and Git history scans (`betterleaks git .`) with SARIF output.
* **Policy-as-Code: `OPA` / `Conftest`** *(Production — Recommended)*: `conftest test` checks declarative repository artifacts (`META.json`, `sbom.cdx.json`, CI workflows, `flake.lock`) against versioned Rego rules in `policy/`:
  - Checks the license in `META.json` against an SPDX allowlist.
  - Checks that `META.json` declares `perl >= 5.40.0`.
  - Blocks forbidden or unpinned dependencies in the CycloneDX SBOM or JSON-exported `cpanfile`.

---

### Category 5 — Unit Tests, Mocking, Coverage, and Integration Tests

Testing is both the historical and current strength of the Perl ecosystem.

#### 5.1 Assertion Framework: `Test2::V0` vs `Test::More`

* **`Test2::V0`** (`Test2::Suite` distribution) *(Production — Mandatory)*: Modern standard that replaces `Test::More`, `Test::Deep`, `Test::Fatal`, `Test::Warnings`, and `Test::MockModule` with one consistent API:
  - Turns on `strict` and `warnings` automatically.
  - `is()` and `like()` compare nested data structures natively with declarative combinators (`hash { ... }`, `array { ... }`, `bag { ... }`, `object { ... }`, `D()`, `T()`, `F()`, `match(qr/...)`).
  - Checks exceptions (`dies { ... }`, `lives { ... }`) and warnings (`warnings { ... }`, `no_warnings { ... }`) natively.
  - Includes lexical mocking through `Test2::Tools::Mock` (`mock $class => (...)`), which restores behavior automatically when the lexical scope ends.
* **`Test::More`** *(Maintained Legacy)*: Still in Perl core, but verbose and fragmented. It forces you to combine `Test::More`, `Test::Deep`, `Test::Fatal`, `Test::Warnings`, and `Test::MockModule`. Keep it only for strict zero-CPAN dependencies.
* **Notes on older modules**: Avoid `Test::Exception`; use `Test::Fatal` or `Test2::V0::dies` instead (because of subtle `$@` and destructor bugs). Avoid `Test::MockObject`; it is heavy and outdated next to `Test2::Tools::Mock` or `Test::MockModule`.

#### 5.2 Test Runners: `yath` (`Test2::Harness`) vs `prove` (`Test::Harness`)

* **`yath` (`Test2::Harness` v1.000184)** *(Production — Recommended)*: Built specifically for `Test2`.
  - Fast parallel runs (`-j`), module preloading (`-P`), accurate timing (`-T`), and compressed JSONL event logs that you can replay (`yath replay`).
  - Native structured reports: `--summary=summary.json` and JUnit XML export with `--renderer=Formatter --renderer=JUnit` (`Test2::Harness::Renderer::JUnit` module, `JUNIT_TEST_FILE` variable).
  - Silent mode built for AI agents: `-q` captures output on success and shows full details only on failure.
* **`prove` (`Test::Harness`)** *(Production — Universal fallback)*: Ships in every standard Perl install. Keep it as a lightweight fallback (`prove -lrf t`). It is also more reliable with `Devel::Cover` when `yath` parallelism complicates opcode instrumentation.

#### 5.3 Code Coverage and Profiling

* **`Devel::Cover` (v1.52)** *(Production — Mandatory)*: Opcode-instrumentation coverage tool. It measures **statement**, **branch**, **condition**, **path**, **subroutine**, and **pod** coverage.
  - Clean run: `HARNESS_PERL_SWITCHES="-MDevel::Cover=-db,cover_db,+ignore,^t/" prove -lr t` (or `yath test --no-fork` to prevent `cover_db` database collisions across forked processes).
  - Report formats: `text`, `html_basic`, `json` (`cover_db/cover.json`), `compilation` (IDE format), plus `Devel::Cover::Report::Clover` and `Cobertura` plugins.
  - **Critical CI point**: The `cover` command **has no native minimum-threshold flag** (such as `--fail-under=80`). The `template-perl` `--coverage` gate must parse `cover -report json` (`cover_db/cover.json`) or the text summary and exit non-zero below the set threshold (for example `>= 80%` statement, `>= 70%` branch).
* **`Test2::Plugin::Cover`** *(Fast complement)*: XS plugin for `yath` (`--cover-write=coverage.json`) that records which files and subroutines each test touches (useful for incremental test selection). It does not replace `Devel::Cover` because it does not measure branches or conditions.
* **`Devel::NYTProf`** *(Production — Non-blocking profiling)*: World-class profiler (line-by-line, block-by-block, call graphs, HTML flamegraphs). Include it in the Nix `devShell` for optimization, but do not run it in blocking CI gates.

---

### Category 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing, and Chaos

This category is the **biggest technology gap** in the Perl ecosystem in 2026. An honest template design must document these gaps instead of promoting dead tools.

* **Property-Based Testing (PBT)** *(Major gap)*:
  - **`Test::LectroTest`**: Early QuickCheck-inspired tool, but **unmaintained and dormant** for many years.
  - **`Test::QuickCheck` / `Test::RandomCheck` / `Test2::Tools::QuickCheck`**: Missing or abandoned. CPAN in 2026 has no maintained modern equivalent with built-in shrinking like Hypothesis (Python) or proptest (Rust).
  - **`Test::Routine`**: Tool for reusable Moose-based test suites, not a generative PBT engine.
  - **Practical workaround**: Run seeded deterministic loops (`srand($seed)`) in `Test2::V0`, and print the seed on failure. Use **`Faker`**, **`Data::Faker`**, or custom generators to test parser and serializer invariants.
* **Fuzzing** *(Pure-Perl gap; mature only for XS / CLI)*:
  - No maintained native coverage-guided fuzzer exists for pure Perl (like `cargo-fuzz` or `Atheris`). `Perl::Fuzz` is not a viable standard.
  - **Usable options**:
    1. If the project includes C/XS code, fuzz the underlying C library directly with **`AFL++`** or **`libFuzzer`**.
    2. For pure-Perl CLI tools, run black-box fuzzing with **`radamsa`** or non-instrumented `AFL++`. Interpreter startup cost is high, so run these only in nightly jobs and never in the fast loop.
* **Mutation Testing** *(Critical gap)*:
  - **`Devel::Mutator`**: **Abandoned/dormant** CPAN prototype. It cannot safely mutate modern Perl ASTs (signatures, Corinna, `try`/`catch`).
  - Perl has no maintained equivalent to `Mutant` (Ruby), `Stryker` (JS/TS), or `mutmut` (Python). Isolated projects such as `App::Test::Generator` remain experimental.
  - **Mitigation**: Set strict **branch** and **condition** coverage thresholds in `Devel::Cover` (far stricter than line coverage alone) and write explicit error tests (`dies`, `warnings`).
* **Chaos & Fault Injection** *(Practical approach)*:
  - At the unit level: Inject network failures, delays, and I/O errors with `Test2::Tools::Mock` on clients (`HTTP::Tiny`, `Mojo::UserAgent`, `DBI`).
  - At the integration level: Use language-agnostic tools (for example `Toxiproxy` to simulate TCP latency and disconnects).

---

### Category 7 — Formal Verification, Gradual Typing, and Research (2022–2026)

* **Undecidability of Perl parsing ("Only Perl can parse Perl")**:
  - Perl 5 grammar is Turing-complete at compile time. `BEGIN` blocks, prototypes, and keyword plugins (`PL_keyword_plugin`) can change how Perl parses following tokens.
  - Adam Kennedy proved that complete static parsing of Perl reduces to the **Halting Problem**. No static analyzer can parse 100% of valid Perl programs accurately without running code.
  - **Architectural impact**: `PPI` works around this limit by parsing Perl as a *document* (PDOM) instead of compiled code. As a result, its heuristics can fail on newer syntax.
* **`Guacamole` and "Standard Perl"** *(Research / Niche)*:
  - Sawyer X and Vickenty Fesunov built `Guacamole` on the Marpa parser. It defines a statically parseable BNF subset called *Standard Perl* that removes ambiguous constructs. The project stays niche and has not replaced `PPI` in daily tools (`Perl::Critic`, `Perl::Tidy`, `PerlNavigator`).
* **Gradual typing and syntax extensions**:
  - **`Type::Tiny` + `Types::Common` + `Type::Params`**: Dominant model for *runtime* gradual typing. It gives fast signature contracts without changing the language parser.
  - **`Function::Parameters` and `Kavorka`**: Older keyword plugins that add typed signatures (`fun foo (Int $x)`). Native Perl 5.36+ signatures with `Type::Params` (or `Object::Pad`) largely replaced them, though older Moo/Moose codebases still use them.
  - **`Syntax::Keyword::Dynamically`** (Paul Evans): Adds lexically safe dynamic assignment (`dynamically $var = ...;`), a clean companion to `local` for objects and lexical variables.
* **Corinna roadmap (RFC 2022–2026)**:
  - Paul Evans (`leonerd`) and Curtis "Ovid" Poe lead the Corinna specification. It brings a modern object system into Perl core (`5.38` → `5.44`), using `Object::Pad` as an industrial prototype. Open next steps include **roles** (`role`), an official **meta-object protocol (MOP)**, and possible native type constraints on fields (`field`).
* **Academic research (2022–2026)**:
  - Recent static analysis, gradual typing, and formal verification work focuses almost only on other dynamic languages. Main targets are Python (Mypy, Pyright, Pyrefly), JavaScript/TypeScript, Ruby (Sorbet, RBS), and PHP (PHPStan, Psalm). Perl 5 gets almost no academic or industry investment in a static type checker. Gradual typing work in the Perl family moved to **Raku**.

---

### Category 8 — Harness Engineering for AI Agents & Inheritable Architecture (`template-perl` -> `template-<techno>-perl`)

Large language models (LLMs) often produce outdated Perl from their training data (1995–2012 style: `open(FH, $file)`, `my ($a, $b) = @_;`, `eval "$code"`, `Test::More`, missing `strict`, vulnerable regexes). An effective agentic template must combine **short prescriptive rules** (`.agents/stack-perl.md`) with **layered, deterministic, silent-on-success verification gates**.

#### 8.1 Layered Verification Gates (*Silent-on-Success*)

To save AI agent context while keeping fast feedback (*fail-fast*), `scripts/verify-perl.sh` (called by `verify.sh` from `template-base`) splits checks into four cost-ordered layers:

| Gate | Command | Tools Run | Target Time | Behavior on Success |
| :--- | :--- | :--- | :--- | :--- |
| **`--lint`** | `verify-perl.sh --lint` | 1. `perltidy --assert-tidy`<br>2. `perlimports --lint` (if active)<br>3. `perl -Ilib -wc` on all `.pm`/`.pl`/`.t` files<br>4. `perlcritic --profile .perlcriticrc`<br>5. `podchecker -warnings` (if `distribution`)<br>6. `perlver --blame` (optional) | 1–5 s | Zero noise; 1 line `OK [lint]` |
| **`--unit`** | `verify-perl.sh --unit` | `yath test -q -j$(nproc) t/` (or `prove -lrfq t/`) | 1–10 s | 1 line `OK [unit]` (details only on failure) |
| **`--security`** | `verify-perl.sh --security` | 1. `perlcritic --theme security --severity 5`<br>2. `semgrep --config policy/semgrep-perl.yml --error`<br>3. `cpan-audit deps .`<br>4. `betterleaks fs --no-banner .`<br>5. `conftest test META.json` (if `distribution`) | 3–15 s | 1 line `OK [security]` |
| **`--coverage`** | `verify-perl.sh --coverage` | `HARNESS_PERL_SWITCHES="-MDevel::Cover=..." prove -lrq t/` + `cover -report json` + strict threshold check (statement ≥ 80%, branch ≥ 70%) | 5–30 s | 1 line `OK [coverage: stmt=XX% branch=YY%]` |
| **`--all`** | `verify-perl.sh --all` | Sequential run `--lint` → `--unit` → `--security` → `--coverage` + `scripts/verify.d/*.sh` hooks | 10–60 s | Compact 1-line summary per gate |

#### 8.2 Classic LLM Traps in Perl (Block in `.agents/stack-perl.md` and Gates)

1. **Missing `use v5.40;`**: LLMs often write `use strict; use warnings;` without a version, or forget `warnings`.
2. **Two-argument `open`** (`open(FH, ">$file")`) and **bareword filehandles** (`FH`): Create command-injection and global-collision risks. Use `open my $fh, '<:encoding(UTF-8)', $path;`.
3. **Unchecked system calls** (`open`, `close`, `system`, `mkdir`): Use `use autodie;` (or explicit checks).
4. **Shell interpolation in `system()` or backticks** (`` `cmd $arg` ``, `system("cmd $arg")`): Use list-form `system($cmd, @args)` or `IPC::Run3` / `IPC::Open3`.
5. **String `eval`** (`eval "$code"`): Forbidden (RCE risk). Use native Perl 5.40 `try { ... } catch ($e) { ... }`.
6. **Confusion between legacy prototypes and signatures**: LLMs write `sub add ($$)` thinking it types arguments or mixes prototypes with signatures. Use native signatures `sub add ($left, $right)` and block prototypes (`Community::Prototypes`).
7. **Implicit `$_` clobbering**: `while (<$fh>)` loops call a subroutine that overwrites global `$_`. Always bind an explicit lexical variable (`while (my $line = <$fh>)`).
8. **Indirect object notation** (`my $obj = new My::Class @args;`) and `each %hash` (shared global iterator breaks on early exit): `use v5.40;` and `Perl::Critic::Community` block both.
9. **Catastrophic regexes (ReDoS) and naive untainting**: Nested quantifiers `(a+)+` and `/(.*)/` regexes defeat `-T`.
10. **`1;` vs `module_true` conflict**: LLMs omit `1;` on `< v5.38` code or trigger `Modules::RequireEndWithOne` under `v5.40`. Make the rule explicit in `.perlcriticrc` and `.agents/stack-perl.md`.
11. **Outdated `Test::More` / `Try::Tiny` / `Moose` code**: LLMs default to 2010-era modules instead of `Test2::V0`, native `try`/`catch`, and `class` / `Object::Pad` / `Moo`.
12. **Missing UTF-8 encodings**: Opening text files without `:encoding(UTF-8)` or using Unicode literals without `use utf8;`.

#### 8.3 Inheritance Mechanisms (`template-base` → `template-perl` → `template-<techno>-perl`)

Child templates (for example `template-mojolicious-perl`, `template-dancer2-perl`, `template-dbix-perl`) extend `template-perl` without duplicating or breaking the base setup through **six explicit extension points**:

1. **Copier variable `project_type` (`distribution` | `script`)**:
   - `distribution`: Creates `Build.PL` (`Module::Build::Tiny`), `lib/<Namespace>.pm`, `Changes`, `META.json`, `t/`, and `xt/` (`Test::Pod`, `Test::Pod::Coverage`, `Test::MinimumVersion`). It also turns on POD checks and `conftest` checks on `META.json`.
   - `script`: Creates `bin/<app>.pl`, `lib/<App>/`, `t/`, and `cpanfile` without forcing `Build.PL` or `Test::Pod::Coverage`.
2. **Composable Nix module `nix/parts/perl.nix`**:
   - Exposes a `perlSelector` option (defaults to `pkgs.perl542`, with fallback to `pkgs.perl540` / `pkgs.perl`) and an **`extraPerlPackages = ps: [ ... ]`** option.
   - A child template `template-mojolicious-perl` simply adds `nix/parts/mojolicious.nix` to extend `extraPerlPackages` (`ps: [ ps.Mojolicious ps.MojoPg ]`) without editing `nix/parts/perl.nix`.
   - Turns on `programs.perltidy.enable = true;` in `treefmt-nix`.
3. **Extensible `cpanfile` dependencies**:
   - `cpanfile` holds the base dependencies (test, lint). A child can load `cpanfile.local` (`do './cpanfile.framework' if -f './cpanfile.framework';`), but check `cdxgen` and `cpan-audit` compatibility first. Prefer direct Copier injection into `cpanfile` so `cpanfile` stays 100% static and parseable by `cdxgen` and `cpan-audit`.
4. **Verification hooks in `scripts/verify.d/`**:
   - `scripts/verify-perl.sh` automatically runs executable scripts in `scripts/verify.d/<gate>/*.sh` (or prefixed scripts such as `35-mojo-routes.sh`, `45-dancer2-security.sh`).
   - Child templates add their own gates (for example Mojolicious route checks, EP/TT template lint, SQL migration tests) without editing `scripts/verify-perl.sh`.
5. **Extensible lint profiles (`.perlcriticrc`, `.perltidyrc`, `perlimports.toml`)**:
   - `.perlcriticrc` includes a clear section for `equivalent_modules` (for example `Mojo::Base`, `Dancer2`, `Moo`, `Moose` in `[Community::StrictWarnings]` and `[TestingAndDebugging::RequireUseStrict]`) and framework-specific policies.
6. **Modular Rego and Semgrep policies (`policy/`)**:
   - `policy/perl/` holds base Conftest/OPA rules (`meta.rego`, `sbom.rego`), and `policy/semgrep-perl.yml` holds generic Perl security rules.
   - Child templates add `policy/<framework>/*.rego` and `policy/semgrep-<framework>.yml` (for example Mojolicious or Dancer2 CSRF and session-secret checks). The `--security` gate loads them automatically.

---

## 3. Summary Comparison Matrix

> **Nixpkgs legend**: Attribute names show the typical path in `nixpkgs`. CPAN packages live under `pkgs.perlPackages.<Attr>`, aliased by version under `pkgs.perl540Packages.<Attr>` and `pkgs.perl542Packages.<Attr>`. Packages marked *Overlay* or *Check channel* can need a local `buildPerlPackage` depending on the pinned Nixpkgs channel.

| Tool | Category | Maturity (2026) | Auto-fix | SARIF | Nixpkgs | Cost / License | Verdict for `template-perl` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`perl -wc`** | Compile / Lint | Very High (Core) | No | No | `pkgs.perl542` / `perl540` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** (`--lint`) |
| **`Perl::Tidy` (`perltidy`)** | Formatting | Very High (`20260826`) | Yes (`-b`) | No | `perlPackages.PerlTidy` (+ native `treefmt-nix`) | Free / GPL-2.0+ | **Mandatory** (`--lint` with `--assert-tidy`) |
| **`App::perlimports`** | Formatting / Imports | High | Yes (`-i`) | No | `perlPackages.Appperlimports` *(check channel / overlay)* | Free / Artistic-2.0 | **Recommended** (optional in base, custom `treefmt`) |
| **`Module::Build::Tiny`** | Packaging | Very High | No | No | `perlPackages.ModuleBuildTiny` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** if `project_type=distribution` |
| **`Carton`** | Dependencies | High | No | No | `perlPackages.Carton` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (non-Nix deployments) |
| **`App::cpm` (`cpm`)** | Dependencies | High | No | No | `perlPackages.Appcpm` *(check channel)* | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (non-Nix CI) |
| **`Minilla`** | Packaging | High | No | No | `perlPackages.Minilla` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (CPAN release) |
| **`Dist::Zilla`** | Packaging | High (heavy) | No | No | `perlPackages.DistZilla` | Free / Artistic-1.0 or GPL-1.0+ | **Excluded from base** (too heavy for inheritance) |
| **`Perl::Critic`** | Lint / SAST | Very High (`1.156`) | No | No *(with wrapper)* | `perlPackages.PerlCritic` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** (`--lint` & `--security`) |
| **`Perl::Critic::Community`** | Modern lint | High (`1.0.4`) | No | No | `perlPackages.PerlCriticCommunity` | Free / Artistic-2.0 | **Mandatory** (`--lint`) |
| **`Perl::Critic::TooMuchCode`** | Dead code | High (`0.19`) | No | No | `perlPackages.PerlCriticTooMuchCode` *(check channel)* | Free / MIT | **Recommended** (`--lint`) |
| **`Perl::Critic::Freenode`** | Lint | Deprecated | No | No | — | Free / Artistic-2.0 | **Excluded** (replaced by `Community`) |
| **`Perl::Critic::StricterSubs`** | Lint | Medium (`0.08`) | No | No | `perlPackages.PerlCriticStricterSubs` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (watch for OO false positives) |
| **`Perl::Critic::Pulp` / `Bangs`** | Lint | High | No | No | `perlPackages.PerlCriticPulp` / `PerlCriticBangs` | Free / GPL-3.0+ / Artistic-2.0 | **Optional** (pick specific rules) |
| **`Perl::MinimumVersion::Fast`** | Compatibility | High (`0.22`) | No | No | `perlPackages.PerlMinimumVersionFast` *(or `PerlMinimumVersion`)* | Free / Artistic-1.0 or GPL-1.0+ | **Recommended** (`xt/` or `--lint`) |
| **`Pod::Checker` / `Test::Pod`** | POD docs | Very High | No | No | Core / `perlPackages.TestPod` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** if `project_type=distribution` |
| **`Test::Pod::Coverage`** | POD docs | High | No | No | `perlPackages.TestPodCoverage` | Free / Artistic-2.0 | **Recommended** (`xt/`, `distribution`) |
| **`PerlNavigator`** | LSP | High | Through `perltidy` | No | `pkgs.perlnavigator` | Free / MIT | **Recommended** (Nix `devShell`) |
| **`PLS`** | LSP | Medium (slow) | Through `perltidy` | No | `perlPackages.PLS` *(check channel)* | Free / Artistic-1.0 or GPL-1.0+ | **Not selected** (`PerlNavigator` preferred) |
| **`Test::Vars`** | Bugs / Dead vars | Medium to High | No | No | `perlPackages.TestVars` | Free / Artistic-1.0 or GPL-1.0+ | **Recommended** (`xt/`, watch Corinna) |
| **`Test::Compile`** | Compilation | High | No | No | `perlPackages.TestCompile` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (`perl -wc` already covers this) |
| **`B::Lint`** | Static analysis | Abandoned | No | No | — | Free / Artistic-1.0 | **Excluded** (obsolete, breaks on modern Perl) |
| **`Type::Tiny` / `Type::Params`** | Runtime types | Very High | No | No | `perlPackages.TypeTiny` | Free / Artistic-1.0 or GPL-1.0+ | **Recommended** (API contracts) |
| **`Object::Pad`** | Modern OO | High | No | No | `perlPackages.ObjectPad` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (advanced Corinna bridge) |
| **`Perl::Metrics::Lite`** | Metrics | Medium | No | No | `perlPackages.PerlMetricsLite` | Free / Artistic-1.0 or GPL-1.0+ | **Optional** (`Perl::Critic` covers McCabe) |
| **`perl -T` (Taint Mode)** | Runtime security | High (Core) | No | No | `pkgs.perl542` / `perl540` | Free / Core | **Targeted** (privileged CLI scripts / parsers) |
| **`Taint::Runtime`** | Runtime security | Abandoned (`0.03`, 2007) | No | No | — | Free / Artistic-1.0 | **Forbidden** (broken on 5.38–5.42) |
| **`Semgrep` (`generic`/`regex`)** | Light SAST | Medium on Perl | Partial | **Yes** | `pkgs.semgrep` | Free (OSS) / LGPL-2.1 | **Recommended** alongside `Perl::Critic` |
| **`CodeQL`** | Dataflow SAST | **None (Perl)** | No | Yes | — | Free OSS / Proprietary | **Not applicable** (no Perl support) |
| **`CPAN::Audit` (`cpan-audit`)** | SCA / CVE | High (CPANSec) | No | No *(JSON)* | `perlPackages.CPANAudit` | Free / Artistic-2.0 | **Mandatory** (`--security`) |
| **`cdxgen` + `Trivy`** | SBOM + SCA | High | No | **Yes** (`trivy`) | `pkgs.cdxgen`, `pkgs.trivy` | Free / Apache-2.0 | **Recommended** (`--security` / release CI) |
| **`SBOM::CycloneDX`** | Perl SBOM | Medium to High | No | No | CPAN overlay *(check channel)* | Free / Artistic-2.0 | **Optional** (programmatic creation) |
| **`betterleaks`** | Secrets | High (2025–2026) | No | **Yes** | `pkgs.betterleaks` | Free / MIT | **Mandatory** (`--security`, from `template-base`) |
| **`OPA` / `Conftest`** | Policy-as-Code | Very High | No | No *(JSON/TAP)* | `pkgs.conftest` / `pkgs.opa` | Free / Apache-2.0 | **Recommended** (`META.json`, SBOM, CI) |
| **`Test2::V0` (`Test2::Suite`)** | Tests + Mock | Very High | No | No | `perlPackages.Test2Suite` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** (`--unit`) |
| **`yath` (`Test2::Harness`)** | Test runner | Very High (`1.000184`) | No | No *(JUnit/JSON)* | `perlPackages.Test2Harness` | Free / Artistic-1.0 or GPL-1.0+ | **Recommended** (`--unit`, `prove` fallback) |
| **`Devel::Cover`** | Coverage | Very High (`1.52`) | No | No *(JSON/HTML)* | `perlPackages.DevelCover` | Free / Artistic-1.0 or GPL-1.0+ | **Mandatory** (`--coverage` + threshold script) |
| **`Devel::NYTProf`** | Profiling | Very High | No | No | `perlPackages.DevelNYTProf` | Free / Artistic-1.0 or GPL-1.0+ | **Recommended** (`devShell` only) |
| **`Test::LectroTest`** | PBT | Abandoned | No | No | `perlPackages.TestLectroTest` *(legacy)* | Free / Artistic-1.0 | **Excluded** (unmaintained) |
| **`Devel::Mutator`** | Mutation | Abandoned | No | No | — | Free / Artistic-1.0 | **Excluded** (broken / unmaintained) |
| **`AFL++` / `radamsa`** | Fuzzing | High (C/XS/CLI) | No | No | `pkgs.aflplusplus`, `pkgs.radamsa` | Free / Apache-2.0 / MIT | **Optional** (XS projects or critical CLI parsers) |

---

## 4. Major Blind Spots of the Perl Ecosystem in 2026

An honest engineering design must name platform weaknesses instead of hiding them behind dead tools. Seven blind spots dominate the Perl ecosystem in 2026:

1. **No compile-time static typing**: Unlike Python (Mypy/Pyright), Ruby (Sorbet), PHP (PHPStan), or TypeScript, Perl 5 has no production static type checker.
   - *`template-perl` mitigation*: Use mandatory native signatures (`use v5.40;`), strict public boundary checks with `Type::Tiny` + `Type::Params`, and high unit test coverage.
2. **Major gap in interprocedural SAST and static taint analysis**: **CodeQL does not support Perl** and **Semgrep has no Perl AST parser**. No open-source static analyzer tracks tainted data from an HTTP request to an SQL query or system call across files.
   - *`template-perl` mitigation*: Use defense in depth. Combine `Perl::Critic` security rules (`severity = 5`), `Semgrep` `generic`/`regex` rules on dangerous sinks (`DBI`, `system`, `Storable`, `YAML`), `perl -T` on sensitive CLIs, and Conftest policy checks.
3. **Lag between language updates (5.40–5.44) and the `PPI` static parser**: `PPI`, `Perl::Critic`, and `App::perlimports` lag behind new syntax. Affected features include `class`, `field`, `method`, `:reader`/`:writer`, `try`/`catch`, and 5.44 named parameters. Pure Corinna code can trigger false positives or parse errors.
   - *`template-perl` mitigation*: Always run `perl -wc` before `perlcritic`. Pin recent versions of `PPI` (`>= 1.292`), `Perl::Tidy` (`>= 2025`), and `Perl::Critic` (`>= 1.156`) in Nix, and document targeted exceptions in `.perlcriticrc`.
4. **No maintained mutation testing or property-based testing**: `Devel::Mutator` and `Test::LectroTest` are abandoned. No modern tool checks whether tests kill mutants or shrinks random counterexamples automatically.
   - *`template-perl` mitigation*: Set strict thresholds on **branch** and **condition** coverage in `Devel::Cover` (not only statements), and write seeded (`srand`) invariant tests in `Test2::V0`.
5. **No coverage-guided fuzzer for pure Perl**: Pure Perl has no equivalent to `Atheris` or `cargo-fuzz`. You can fuzz only C/XS extensions or black-box CLI inputs effectively (`AFL++`, `radamsa`).
   - *`template-perl` mitigation*: For critical parsers, use proven C libraries exposed through XS (`Cpanel::JSON::XS`, `XML::LibXML`) or run a dedicated `radamsa` job outside the fast loop.
6. **No native SARIF output or CLI threshold flag in legacy tools**: Neither `perlcritic`, `cpan-audit`, nor `Devel::Cover` emits native SARIF. Also, `cover` cannot fail a CI command below a minimum percentage.
   - *`template-perl` mitigation*: Put the `Devel::Cover` threshold check directly in `scripts/verify-perl.sh` (reading `cover_db/cover.json`). Centralize SARIF output through `trivy sbom --format sarif`, `semgrep --sarif`, `betterleaks --report-format sarif`, and a small converter for `perlcritic`.
7. **Fragmented dependency locking**: `cpanfile` declares loose constraints, but `Carton` (`cpanfile.snapshot`) and Nix (`flake.lock`) lock two separate worlds. Also, the `cpan-audit` advisory database stays frozen at the Nix package build date unless you update `flake.lock` regularly.
   - *`template-perl` mitigation*: Use Nix (`flake.lock`) as the main reproducible lock with automated updates (Renovate, Dependabot, or weekly `nix flake update`). Keep `cpanfile` in sync for `cpan-audit` and `cdxgen`.

---

## 5. Reference Architecture and Configuration Snippets

> This document and all comments in the code snippets below follow **ASD-STE100** (Simplified Technical English: short sentences in active voice).

### 5.1 Target Directory Tree of `template-perl`

```text
.
├── .agents/
│   └── stack-perl.md                # Prescriptive rules for AI agents
├── .perlcriticrc                    # Curated Perl 5.40+ + Community + Security profile
├── .perltidyrc                      # Strict formatting rules for perltidy & treefmt
├── perlimports.toml                 # Explicit import cleanup configuration
├── cpanfile                         # Portable CPAN dependency contract
├── Build.PL                         # Generated when project_type == "distribution"
├── bin/                             # CLI entrypoints (executable scripts)
├── lib/                             # Perl modules and Corinna classes
├── t/                               # Fast Test2::V0 unit tests
├── xt/                              # Author/release tests (POD, vars, min version)
├── nix/
│   └── parts/
│       └── perl.nix                 # Inheritable flake-parts module
├── policy/
│   ├── perl/
│   │   └── meta.rego                # Conftest OPA rules for META.json & SBOM
│   └── semgrep-perl.yml             # Generic/regex SAST guardrails for Perl
└── scripts/
    ├── verify-perl.sh               # Silent-on-success layered gate runner
    └── verify.d/                    # Drop-in extension directory for child templates
```

### 5.2 `.perlcriticrc` (Perl 5.40+ / 5.42 + Security)

```ini
# Set base severity to harsh (3) to keep signal high on modern Perl 5.40+ code.
severity = 3
verbose  = %f:%l:%c: [%p] %m (severity %s)\n
theme    = (core || community || security || bugs || maintenance)

# Enforce critical security rules at maximum severity (5).
[BuiltinFunctions::ProhibitStringyEval]
severity = 5

[InputOutput::ProhibitTwoArgOpen]
severity = 5

[InputOutput::ProhibitBacktickOperators]
severity = 5

[TestingAndDebugging::ProhibitNoStrict]
severity = 5

[TestingAndDebugging::ProhibitNoWarnings]
severity = 5

[InputOutput::RequireCheckedSyscalls]
functions = :builtins
exclude_functions = print say
severity = 4

# Enforce modern community rules (Perl::Critic::Community).
[Community::StrictWarnings]
severity = 5
# Child templates add framework imports here (for example: Mojo::Base Dancer2).
extra_importers = Test2::V0 Object::Pad

[Community::BarewordFilehandles]
severity = 5

[Community::IndirectObjectNotation]
severity = 5

[Community::Prototypes]
severity = 5

[Community::DeprecatedFeatures]
severity = 5

[Community::DiscouragedModules]
severity = 4

[Community::Each]
severity = 4

[Community::ConditionalDeclarations]
severity = 5

# Enforce dead code detection (Perl::Critic::TooMuchCode).
[TooMuchCode::ProhibitUnusedImport]
severity = 4

[TooMuchCode::ProhibitUnusedInclude]
severity = 4

[TooMuchCode::ProhibitUnusedConstant]
severity = 4

[TooMuchCode::ProhibitDuplicateSub]
severity = 5

[TooMuchCode::ProhibitLargeTryBlock]
severity = 3

# Enforce cyclomatic complexity limits.
[Subroutines::ProhibitExcessComplexity]
max_mccabe = 15
severity = 4

[Modules::ProhibitExcessMainComplexity]
max_mccabe = 25
severity = 3

# Disable legacy PBP rules that conflict with native Perl 5.40+ syntax.
# Native subroutine signatures replace manual @_ unpacking.
[-Subroutines::RequireArgUnpacking]

# Perl 5.38+ module_true removes the technical need for a trailing 1; statement.
[-Modules::RequireEndWithOne]

# Native Perl 5.40+ try/catch triggers false positives in this legacy rule.
[-Subroutines::RequireFinalReturn]

# Allow explicit modern feature bundles instead of redundant pragmas.
[TestingAndDebugging::RequireUseStrict]
equivalent_modules = Test2::V0 Object::Pad

[TestingAndDebugging::RequireUseWarnings]
equivalent_modules = Test2::V0 Object::Pad
```

### 5.3 `.perltidyrc` and `perlimports.toml`

```ini
# .perltidyrc
# Use 4-space indentation and a 100-column line limit.
--indent-columns=4
--maximum-line-length=100
--continuation-indentation=4
--nooutdent-long-quotes

# Keep braces tight and consistent (K&R style).
--opening-brace-on-new-line=0
--cuddled-else
--space-for-semicolon

# Format containers cleanly without visual vertical alignment drift.
--paren-tightness=1
--square-bracket-tightness=1
--brace-tightness=1
--block-brace-tightness=0
--novertical-tightness

# Keep output deterministic for CI checks.
--nostandard-output
--noblanks-before-comments
```

```toml
# perlimports.toml
# Configure explicit import management for modern Perl code.
libs = ["lib", "t/lib"]
ignore_modules = ["Test2::V0", "autodie", "utf8", "builtin", "feature"]
preserve_duplicates = false
preserve_unused = false
tidy_whitespace = true
```

### 5.4 `cpanfile` (Dual `distribution` / `script` Use)

```perl
# Declare minimum Perl runtime version.
requires 'perl', '5.040000';

# Declare runtime dependencies here.
requires 'Type::Tiny', '2.004000';

on 'configure' => sub {
    # Use Module::Build::Tiny for pure-Perl distributions.
    requires 'Module::Build::Tiny', '0.047';
};

on 'test' => sub {
    requires 'Test2::V0',      '0.000159';
    requires 'Test2::Harness', '1.000184';
};

on 'develop' => sub {
    requires 'CPAN::Audit',                 '20240101.001';
    requires 'Devel::Cover',                '1.44';
    requires 'Perl::Critic',                '1.156';
    requires 'Perl::Critic::Community',     '1.0.4';
    requires 'Perl::Critic::TooMuchCode',   '0.19';
    requires 'Perl::MinimumVersion::Fast',  '0.22';
    requires 'Perl::Tidy',                  '20250105';
    requires 'Test::Pod',                   '1.52';
    requires 'Test::Pod::Coverage',         '1.10';
    requires 'Test::Vars',                  '0.015';
};
```

### 5.5 `nix/parts/perl.nix` (Inheritable `flake-parts` Module)

```nix
{ lib, config, ... }:
let
  cfg = config.template.perl;
in
{
  options.template.perl = {
    perlSelector = lib.mkOption {
      type = lib.types.functionTo lib.types.package;
      default = pkgs: pkgs.perl542 or pkgs.perl540 or pkgs.perl;
      description = "Function that selects the Perl interpreter package from pkgs.";
    };

    extraPerlPackages = lib.mkOption {
      type = lib.types.functionTo (lib.types.listOf lib.types.package);
      default = _ps: [ ];
      description = "Extra CPAN packages injected by child templates (for example Mojolicious or Dancer2).";
    };
  };

  config = {
    perSystem = { pkgs, ... }:
      let
        basePerl = cfg.perlSelector pkgs;

        perlEnv = basePerl.withPackages (ps:
          [
            ps.CPANAudit
            ps.DevelCover
            ps.DevelNYTProf
            ps.ModuleBuildTiny
            ps.PerlCritic
            ps.PerlCriticCommunity
            ps.PerlTidy
            ps.Test2Harness
            ps.Test2Suite
            ps.TestPod
            ps.TestPodCoverage
            ps.TestVars
            ps.TypeTiny
          ]
          ++ lib.optionals (ps ? PerlCriticTooMuchCode) [ ps.PerlCriticTooMuchCode ]
          ++ lib.optionals (ps ? PerlMinimumVersionFast) [ ps.PerlMinimumVersionFast ]
          ++ lib.optionals (ps ? Appperlimports) [ ps.Appperlimports ]
          ++ (cfg.extraPerlPackages ps)
        );
      in
      {
        # Configure perltidy natively in treefmt-nix.
        treefmt.programs.perltidy = {
          enable = true;
          package = basePerl.pkgs.PerlTidy;
        };

        devShells.default = pkgs.mkShell {
          packages = [
            perlEnv
            pkgs.perlnavigator
            pkgs.betterleaks
            pkgs.conftest
            pkgs.semgrep
            pkgs.cdxgen
            pkgs.trivy
            pkgs.jq
          ];
        };
      };
  };
}
```

### 5.6 Modern Unit Test (`t/01-example.t` with `Test2::V0`)

```perl
use v5.40;
use utf8;
use Test2::V0;

# Test a sample module with strict assertions, exception checks, and lexical mocking.
subtest 'normalize_port validates boundaries' => sub {
    my $normalize = sub ($port) {
        die 'port must be an integer between 1 and 65535'
            if !defined $port || $port !~ /\A[0-9]+\z/ || $port < 1 || $port > 65535;
        return 0 + $port;
    };

    is( $normalize->('8080'), 8080, 'returns numeric port for valid string' );

    like(
        dies { $normalize->(0) },
        qr/between 1 and 65535/,
        'dies when port is zero'
    );

    is(
        warnings { $normalize->(443) },
        [],
        'emits no warnings for valid input'
    );
};

subtest 'lexical mock restores original behavior automatically' => sub {
    package Local::Clock {
        sub now { return time() }
    }

    {
        my $mock = mock 'Local::Clock' => (
            override => [ now => sub { return 1_700_000_000 } ],
        );
        is( Local::Clock::now(), 1_700_000_000, 'returns mocked timestamp inside scope' );
    }

    ok( Local::Clock::now() > 1_700_000_000, 'restores real clock outside scope' );
};

done_testing;
```

### 5.7 Silent Verification Gate (`scripts/verify-perl.sh`)

```bash
#!/usr/bin/env bash
# Run layered Perl verification gates with silent-on-success output.
set -euo pipefail

readonly MIN_STMT_COVERAGE="${MIN_STMT_COVERAGE:-80}"
readonly MIN_BRANCH_COVERAGE="${MIN_BRANCH_COVERAGE:-70}"
readonly PROJECT_TYPE="${PROJECT_TYPE:-distribution}"

fail_gate() {
    local gate="$1"
    local log_file="$2"
    printf 'FAIL [%s]\n' "$gate" >&2
    cat "$log_file" >&2
    rm -f "$log_file"
    exit 1
}

collect_perl_files() {
    find bin lib t xt -type f \( -name '*.pl' -o -name '*.pm' -o -name '*.t' \) 2>/dev/null | sort || true
}

run_lint() {
    local log_file
    log_file="$(mktemp)"
    local files
    files="$(collect_perl_files)"

    if [[ -z "$files" ]]; then
        rm -f "$log_file"
        printf 'OK [lint: no perl files]\n'
        return 0
    fi

    {
        # 1. Check code formatting in read-only mode.
        echo "$files" | xargs -r perltidy --assert-tidy

        # 2. Check explicit imports when perlimports is available.
        if command -v perlimports >/dev/null 2>&1; then
            perlimports --lint $(find bin lib t -maxdepth 0 2>/dev/null)
        fi

        # 3. Compile each file with warnings enabled.
        while IFS= read -r file; do
            perl -Ilib -wc "$file"
        done <<< "$files"

        # 4. Run semantic linting with Perl::Critic.
        echo "$files" | xargs -r perlcritic --profile .perlcriticrc

        # 5. Validate POD syntax for CPAN distributions.
        if [[ "$PROJECT_TYPE" == "distribution" ]] && [[ -d lib ]]; then
            find lib -type f \( -name '*.pm' -o -name '*.pod' \) -print0 \
                | xargs -0 -r podchecker -warnings
        fi
    } >"$log_file" 2>&1 || fail_gate "lint" "$log_file"

    rm -f "$log_file"
    printf 'OK [lint]\n'
}

run_unit() {
    local log_file
    log_file="$(mktemp)"

    {
        if command -v yath >/dev/null 2>&1; then
            yath test -Ilib -q t
        else
            prove -lrfq t
        fi
    } >"$log_file" 2>&1 || fail_gate "unit" "$log_file"

    rm -f "$log_file"
    printf 'OK [unit]\n'
}

run_security() {
    local log_file
    log_file="$(mktemp)"
    local files
    files="$(collect_perl_files)"

    {
        # 1. Enforce security-only Perl::Critic policies at severity 5.
        if [[ -n "$files" ]]; then
            echo "$files" | xargs -r perlcritic --profile .perlcriticrc --theme security --severity 5
        fi

        # 2. Run custom Semgrep rules for Perl sink patterns.
        if [[ -f policy/semgrep-perl.yml ]] && command -v semgrep >/dev/null 2>&1; then
            semgrep --config policy/semgrep-perl.yml --error --quiet .
        fi

        # 3. Audit CPAN dependencies against CPANSec advisories.
        if [[ -f cpanfile ]] && command -v cpan-audit >/dev/null 2>&1; then
            cpan-audit deps .
        fi

        # 4. Scan repository for hardcoded secrets.
        if command -v betterleaks >/dev/null 2>&1; then
            betterleaks fs --no-banner .
        fi

        # 5. Validate META.json against OPA policies when present.
        if [[ -f META.json ]] && [[ -d policy/perl ]] && command -v conftest >/dev/null 2>&1; then
            conftest test --policy policy/perl META.json
        fi
    } >"$log_file" 2>&1 || fail_gate "security" "$log_file"

    rm -f "$log_file"
    printf 'OK [security]\n'
}

run_coverage() {
    local log_file
    log_file="$(mktemp)"

    {
        rm -rf cover_db
        HARNESS_PERL_SWITCHES="-MDevel::Cover=-db,cover_db,-silent,1,+ignore,^t/,+ignore,^xt/" \
            prove -lrq t
        cover -silent -report json cover_db

        # Enforce statement and branch thresholds because cover has no native threshold flag.
        perl -MJSON::PP=decode_json -e '
            use v5.40;
            my ($min_stmt, $min_branch) = @ARGV;
            open my $fh, "<:raw", "cover_db/cover.json" or die "Cannot read cover.json: $!";
            local $/;
            my $data   = decode_json(<$fh>);
            my $total  = $data->{summary}{Total} // die "Missing Total summary in cover.json\n";
            my $stmt   = $total->{statement}{percentage} // 0;
            my $branch = $total->{branch}{percentage}    // 100;
            if ($stmt < $min_stmt || $branch < $min_branch) {
                die sprintf(
                    "Coverage below threshold: statement=%.1f%% (min %s%%), branch=%.1f%% (min %s%%)\n",
                    $stmt, $min_stmt, $branch, $min_branch
                );
            }
            printf "COVERAGE stmt=%.1f%% branch=%.1f%%\n", $stmt, $branch;
        ' "$MIN_STMT_COVERAGE" "$MIN_BRANCH_COVERAGE"
    } >"$log_file" 2>&1 || fail_gate "coverage" "$log_file"

    local summary
    summary="$(grep '^COVERAGE ' "$log_file" || echo 'COVERAGE ok')"
    rm -f "$log_file"
    printf 'OK [%s]\n' "$summary"
}

run_child_hooks() {
    local gate="$1"
    local hook_dir="scripts/verify.d/${gate}"
    [[ -d "$hook_dir" ]] || return 0

    local hook
    for hook in "$hook_dir"/*.sh; do
        [[ -x "$hook" ]] || continue
        local log_file
        log_file="$(mktemp)"
        "$hook" >"$log_file" 2>&1 || fail_gate "hook:$(basename "$hook")" "$log_file"
        rm -f "$log_file"
    done
}

main() {
    local mode="${1:---all}"
    case "$mode" in
        --lint)     run_lint; run_child_hooks lint ;;
        --unit)     run_unit; run_child_hooks unit ;;
        --security) run_security; run_child_hooks security ;;
        --coverage) run_coverage; run_child_hooks coverage ;;
        --all)
            run_lint;     run_child_hooks lint
            run_unit;     run_child_hooks unit
            run_security; run_child_hooks security
            run_coverage; run_child_hooks coverage
            ;;
        *)
            printf 'Usage: %s [--lint|--unit|--security|--coverage|--all]\n' "$0" >&2
            exit 2
            ;;
    esac
}

main "$@"
```

### 5.8 AI Agent Guardrails (`.agents/stack-perl.md`)

```markdown
# Perl Stack Rules (Perl 5.40+ / 5.42)

## Mandatory Code Header
- Start every `.pl`, `.pm`, and `.t` file with `use v5.40;` and `use utf8;`.
- Add `use autodie;` in every file that performs file or directory I/O.
- Do NOT write `use strict;`, `use warnings;`, or `no indirect;` manually when `use v5.40;` is present.
- Do NOT use `use warnings FATAL => 'all';` in production code.

## Forbidden Constructs
- Never use two-argument `open` or bareword filehandles. Always use `open my $fh, '<:encoding(UTF-8)', $path;`.
- Never use string `eval "$code"`. Use native `try { ... } catch ($e) { ... }`.
- Never use backticks or `qx{}` with interpolated variables. Use list-form `system($cmd, @args)` or `IPC::Run3`.
- Never use Perl prototypes (`sub foo ($$)`). Use native subroutine signatures (`sub foo ($x, $y)`).
- Never use `each %hash`, indirect object syntax (`new Class`), or `Taint::Runtime`.
- Never clobber implicit `$_` across loop calls. Always bind lexical loop variables (`for my $item (@items)`).

## Types, OO, and Testing
- Validate public API inputs with `Type::Tiny` and `Type::Params`.
- Prefer native Corinna `use feature 'class';` (or `Object::Pad` / `Moo` when roles are required).
- Write all tests with `Test2::V0` (including `dies`, `warnings`, and lexical `mock`). Do NOT use `Test::More` or `Test::Exception`.

## Verification Workflow
- Format with `perltidy -b -bext='/'` before running gates.
- Run `./scripts/verify-perl.sh --lint` and `--unit` after each edit.
- Run `./scripts/verify-perl.sh --all` before reporting completion.
```
