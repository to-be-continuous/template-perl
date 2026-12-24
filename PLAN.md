# Plan d'implémentation — `template-perl`

> Basé sur l'état de l'art [docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md), sur le socle de *harness engineering* (`template-base`) et sur les conventions établies par `template-ansible` et `nix-template`.

## 1. Objectif et contrat d'héritage (3 couches)

`template-perl` est un template Copier strict pour tout projet **Perl moderne (v5.40+ / Nix Perl 5.42)** (`distribution` CPAN/module ou `script` CLI) :

- **Hérite de `template-base`** par superposition Copier sans submodule et avec **zéro conflit de fichiers**.
- **Est héritable par des templates spécialisés** (`template-mojolicious-perl`, `template-dancer2-perl`, `template-catalyst-perl`, etc.) via des points d'extension additifs dédiés.

| Couche | Fichier de réponses Copier | Rôle |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Harness générique (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-perl` | `.copier-answers.perl.yml` | Perl 5.42 Nix `flake-parts`, `perltidy`, `Perl::Critic`, `Test2::V0`, `Devel::Cover`, `cpan-audit` |
| 3. `template-<techno>-perl` | `.copier-answers.<techno>-perl.yml` | Extensions framework (Mojolicious, Dancer2, DBIx::Class, règles politiques dédiées) |

### Mécanismes d'héritabilité garantis
1. **Nix `flake-parts` modulaire + injection CPAN (`nix/parts/`)** :
   - `nix/parts/00-harness.nix` définit les options `perSystem.harness.*`.
   - `nix/parts/10-perl.nix` expose `perSystem.harness.perl.extraPackages` (fonction `ps: [ ... ]`) afin qu'un enfant (`nix/parts/20-mojolicious.nix`) injecte simplement `ps.Mojolicious` et ses modules CPAN dans l'interpréteur unique `perl.withPackages` sans dupliquer Perl ni créer de conflit de `PATH`.
2. **Hooks de vérification additifs (`scripts/verify.d/{lint,unit,security,deep}/*.sh`)** : `scripts/verify-perl.sh` exécute ses propres portes puis chaque hook enfant exécutable.
3. **Politiques & SAST extensibles (`policy/`)** : `conftest` charge tous les `policy/*.rego`, `semgrep` charge tous les `policy/semgrep-*.yml`.
4. **Configurations Perl extensibles** : `.perlcriticrc` documente `equivalent_modules` / `extra_importers` pour les frameworks enfants (`Mojo::Base`, `Dancer2`) ; `cpanfile` sert de contrat de dépendances pour `cpan-audit` et `cdxgen`.
5. **Règles agent & ignore sans collision** : `.agents/stack-perl.md` et `.gitignore.d/10-perl.ignore` (synchronisé dans `.git/info/exclude`).
6. **Option `include_starter_code`** (`bool`, défaut `true`) : permet à un template enfant de poser son propre squelette applicatif sans écrasement dans `lib/`, `script/` ou `t/`.

## 2. Variables Copier (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.perl.yml`
- `project_type`: `distribution` | `script` (défaut `distribution`)
- `project_name`: `str` validé `^[a-z][a-z0-9_-]*$`
- `module_name`: `str` validé `^[A-Z][A-Za-z0-9_]*(::[A-Z][A-Za-z0-9_]*)*$` (ex. `App::Demo`)
- `project_description`: `str`
- `author`: `str` (défaut `Pythonpoison48`)
- `license`: `str` (défaut `MIT`)
- `default_branch`: `str` (défaut `main`)
- `min_perl_version`: `"v5.40"` | `"v5.42"` (défaut `"v5.40"`)
- `min_coverage_stmt`: `int` (défaut `85`)
- `min_coverage_branch`: `int` (défaut `70`)
- `include_starter_code`: `bool` (défaut `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (défaut `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (défaut `cachix`)

## 3. Arborescence du dépôt et des fichiers générés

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
    ├── Build.PL.jinja                            (si project_type == distribution)
    ├── META.json.jinja                           (si project_type == distribution)
    ├── cpanfile.jinja
    ├── LICENSE.jinja
    ├── README.md.jinja
    ├── statix.toml
    ├── flake.nix.jinja
    ├── nix/parts/
    │   ├── 00-harness.nix
    │   └── 10-perl.nix.jinja
    ├── lib/{{ module_path }}.pm.jinja            (si include_starter_code)
    ├── script/{{ project_name }}.pl.jinja        (si include_starter_code && script)
    ├── t/
    │   ├── 00-compile.t.jinja                    (si include_starter_code)
    │   ├── 01-basic.t.jinja                      (si include_starter_code, Test2::V0 + Type::Tiny)
    │   └── 02-property.t.jinja                   (si include_starter_code, PBT déterministe amorcé)
    ├── xt/
    │   ├── author-pod.t                          (si distribution)
    │   ├── author-pod-coverage.t                 (si distribution)
    │   └── author-vars.t                         (Test::Vars)
    ├── policy/
    │   ├── perl.rego.jinja
    │   └── semgrep-perl.yml
    ├── scripts/
    │   ├── check-coverage.pl.jinja
    │   ├── check-nixf.sh
    │   ├── verify-perl.sh.jinja
    │   └── verify.d/{lint,unit,security,deep}/.gitkeep
    ├── .github/                                  (si ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-perl/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep}-perl.yml.jinja
    └── .gitlab-ci.yml + .gitlab/ci/perl-*.yml    (si ci_provider in [gitlab, both])
```

## 4. Couches de *quality gates* (`./scripts/verify-perl.sh`)

Toutes les portes appliquent la règle du **succès silencieux** et `NIX_ABORT_ON_WARN=true`.

1. **`--lint`** :
   - Socle Nix/Shell/YAML/CI (`nix fmt -- --fail-on-change` incluant `perltidy`, `statix`, `deadnix --fail`, `check-nixf.sh`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir . --redact`, `gitlab-ci` schema, `actionlint`, `zizmor --persona=pedantic`).
   - Statique Perl : `perl -Ilib -wc` sur tous les `.pm`, `.pl`, `.t`, `perlcritic --profile .perlcriticrc` (sévérité 3 + politiques `Community` et `Pulp`, compatible `use v5.40;`, signatures et `module_true`), `podchecker -warnings` (en mode `distribution`), tests auteur `xt/` (`Test::Pod`, `Test::Pod::Coverage`, `Test::Vars`).
   - Hooks `scripts/verify.d/lint/*.sh`.
2. **`--unit`** :
   - Exécution de la suite `t/` via `yath test -Ilib -q` (`Test2::Harness` + `Test2::V0`, avec repli `prove -lr` si nécessaire), incluant les tests de propriétés déterministes (`t/02-property.t`) et les assertions de contrat `Type::Tiny` / `Type::Params`.
   - Hooks `scripts/verify.d/unit/*.sh`.
3. **`--security`** :
   - `perlcritic --profile .perlcriticrc --theme security --severity 5` (CERT Perl : interdiction `eval "$str"`, `open` à 2 arguments, backticks, `no strict`, appels système non vérifiés).
   - `semgrep` sur `policy/semgrep-*.yml` (règles `generic`/regex ciblant les motifs dangereux Perl, `Taint::Runtime`, `eval`, `open` 2-arg, `system` en chaîne).
   - `cpan-audit deps .` (audit CVE sur `cpanfile` via `CPANSA::DB`).
   - `conftest test --policy policy` sur `META.json` (si distribution) et configurations.
   - Génération SBOM CycloneDX (`cdxgen -t perl -o sbom-perl.cdx.json .` ou `trivy fs --format cyclonedx`) + `trivy fs` (secrets, vulnérabilités, misconfig).
   - Hooks `scripts/verify.d/security/*.sh`.
4. **`--deep`** (alias `--coverage`) :
   - Mesure de couverture via `Devel::Cover` (`HARNESS_PERL_SWITCHES=-MDevel::Cover=-silent,1,+ignore,^t/,+ignore,^xt/ prove -lr t`) + `cover -report json` + vérification stricte des seuils via `scripts/check-coverage.pl` (statement ≥ `min_coverage_stmt` %, branch ≥ `min_coverage_branch` %).
   - Vérification `Perl::MinimumVersion` sur `lib/` et `script/`.
   - Hooks `scripts/verify.d/deep/*.sh`.
5. **`--all`** : exécute `--lint`, `--unit`, `--security`, `--deep`.

## 5. Paquets Nix vérifiés (`nixos-unstable`)

- `00-harness.nix` : socle commun (18 outils vérifiés).
- `10-perl.nix` : `pkgs.perl.withPackages (ps: [ ps.PerlTidy ps.PerlCritic ps.PerlCriticCommunity ps.PerlCriticPulp ps.Test2Suite ps.Test2Harness ps.DevelCover ps.CPANAudit ps.PerlMinimumVersion ps.TestMinimumVersion ps.TestPod ps.TestPodCoverage ps.TestVars ps.TestWarnings ps.TestFatal ps.TestDeep ps.TypeTiny ps.ModuleBuildTiny ps.ModuleCPANfile ps.DevelNYTProf ] ++ lib.optionals (ps ? PerlCriticTooMuchCode) [ ps.PerlCriticTooMuchCode ] ++ cfg.perl.extraPackages ps)` + `pkgs.perlnavigator`, `pkgs.cdxgen`.
- `treefmt` : `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, `programs.perltidy` (configuré avec `--profile=.perltidyrc`).

## 6. Plan de tests et validation (`tests/test_template.py`)

1. Rendu `distribution` (`ci_provider=both`, `module_name=Demo::Core`) et vérification complète (`Build.PL`, `META.json`, `lib/Demo/Core.pm`, `xt/`).
2. Rendu `script` (`ci_provider=none`) et vérification de `script/*.pl`, absence de `Build.PL` / `META.json` / CI.
3. Rendu `include_starter_code=false`.
4. **Test de superposition 2 couches** (`template-base` + `template-perl`, zéro conflit).
5. **Test d'héritage 3 couches** : ajout simulé d'un enfant (`nix/parts/20-mojo.nix` ajoutant un module CPAN via `harness.perl.extraPackages`, `scripts/verify.d/lint/50-mojo.sh`, `policy/mojo.rego`, `.agents/stack-mojo.md`, `.gitignore.d/20-mojo.ignore`) + exécution réelle `nix flake update`, `nix flake check`, `./scripts/verify-perl.sh --lint`, `--unit`, `--security`, `--deep`.
