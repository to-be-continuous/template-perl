# État de l'art (SOTA) 2025–2026 : Qualité, Sécurité et Harness Engineering pour Perl moderne (`template-perl`)

> **Portée** : Perl moderne (`5.38`, `5.40`, `5.42`, `5.44`) — scripts CLI, applications métier et distributions CPAN.
> **Objectif** : Concevoir un gabarit Copier strict et héritable (`template-perl`), superposé à `template-base` et extensible par des gabarits enfants (`template-mojolicious-perl`, `template-dancer2-perl`, etc.).
> **Référentiel d'évaluation** : Chaîne d'outils open source reproductible sous Nixpkgs (`flake-parts`), vérifiée en 2025–2026, avec séparation explicite entre outils prêts pour la production et outils historiques, de niche ou académiques.

---

## 1. Synthèse exécutive

L'écosystème Perl entre dans une phase de modernisation profonde entre 2023 et 2026. Les versions majeures **Perl 5.38** (juillet 2023), **Perl 5.40** (juin 2024), **Perl 5.42** (juillet 2025) et **Perl 5.44** (juillet 2026) réduisent fortement la dette syntaxique historique. Un seul pragma déclaratif — `use v5.40;` (ou `use v5.42;`) — remplace désormais un bloc complet de protections manuelles et de modules CPAN tiers.

En parallèle, la maturité de l'outillage de qualité et de sécurité reste très contrastée selon les disciplines. Le formatage (`Perl::Tidy`), les tests unitaires (`Test2::V0`, `yath`), la couverture (`Devel::Cover`) et l'audit de chaîne d'approvisionnement (`CPAN::Audit`, CPANSec, CycloneDX) atteignent un niveau de production solide. À l'inverse, l'analyse statique de sécurité (SAST) par flux de données, le typage statique, le *mutation testing* et le *fuzzing* guidé par couverture présentent des angles morts structurels que le gabarit `template-perl` doit compenser par conception.

### 1.1 Maturité par discipline en 2026

| Discipline | Niveau de maturité | Outils de référence (Production) | Limites majeures en 2026 |
| :--- | :--- | :--- | :--- |
| **Pragmas & langage moderne** | Élevée | `use v5.40;` / `use v5.42;`, `autodie`, `feature 'class'` (Corinna), `Object::Pad` | `class` reste partiellement en évolution (rôles et MOP encore incomplets). |
| **Packaging & reproductibilité** | Moyenne à élevée | `cpanfile`, `Module::Build::Tiny`, `Carton`, `App::cpm`, Nix `perl.withPackages` | Absence de fichier de verrouillage universel natif CPAN hors `Carton`/`Carmel`. |
| **Formatage & imports** | Élevée | `Perl::Tidy` (`perltidy --assert-tidy`), `App::perlimports`, `treefmt-nix` | `perlimports` n'a pas encore de module natif dans `treefmt-nix` (configuration personnalisée requise). |
| **Linting statique & POD** | Élevée (avec friction) | `perl -wc`, `Perl::Critic` + `Community` + `TooMuchCode`, `Pod::Checker`, `PerlNavigator` | `PPI` suit avec retard la syntaxe `class`/`field`/`method` ; pas de sortie SARIF native. |
| **Types & métriques** | Moyenne | `Type::Tiny` / `Type::Params` (runtime), `Perl::Metrics::Lite`, `Test::Vars` | Aucun vérificateur de types statique fiable à la compilation. |
| **SAST, Taint & Supply Chain** | Moyenne (SAST faible, SCA solide) | `Perl::Critic` (thème `security`), `perl -T`, `CPAN::Audit`, `cdxgen` + `Trivy`, `betterleaks`, `Conftest` | **CodeQL ne supporte pas Perl** ; **Semgrep n'a pas de parser AST Perl** (`generic` uniquement). |
| **Tests unitaires & couverture** | Très élevée | `Test2::V0`, `yath` (`Test2::Harness`), `Devel::Cover`, `Devel::NYTProf` | `cover` n'offre pas d'option native `--fail-under` (script de seuil obligatoire en CI). |
| **PBT, Fuzzing & Mutation** | Très faible | Boucles randomisées `Test2::V0` + `Faker`, `AFL++` (XS/CLI uniquement) | `Devel::Mutator` et `Test::LectroTest` sont abandonnés ; aucun fuzzer pur Perl guidé par couverture. |

### 1.2 Changements structurants 2025–2026

Quatre évolutions structurent le socle technique d'un gabarit Perl moderne :

1. **Ligne de base `use v5.40;` / `use v5.42;`** :
   - `use v5.36;` a stabilisé les signatures de sous-programmes (`sub foo ($x, $y = 1)`), activé implicitement `strict` et `warnings`, et désactivé les caractéristiques dangereuses `indirect` et `multidimensional`.
   - `use v5.38;` a désactivé `bareword_filehandles`, activé `module_true` (fin de l'obligation technique du `1;` final dans les `.pm`) et introduit `use feature 'class'` (Corinna).
   - **Perl 5.40 (juin 2024)** a sorti `try`/`catch` et l'espace de noms `builtin` (`true`, `false`, `is_bool`, `blessed`, `weaken`, `trim`, `indexed`, etc.) du statut expérimental, tout en ajoutant `__CLASS__` et l'attribut `:reader` à Corinna.
   - **Perl 5.42 (juillet 2025)** a ajouté `:writer` et les méthodes lexicales privées (`my method`) à Corinna, désactivé l'apostrophe comme séparateur de paquet (`Foo'Bar`), et introduit les opérateurs expérimentaux `any` et `all`.
   - **Perl 5.44 (juillet 2026)** ajoute les paramètres nommés expérimentaux dans les signatures (`sub f ($x, :$alpha)`), affine les messages d'erreur de signature sur les méthodes et met à jour Unicode 17.0.
2. **Corinna et `Object::Pad`** : Le système objet natif (`use feature 'class';`) devient utilisable pour des composants simples dès 5.40/5.42. Pour les besoins avancés (rôles, héritage complexe, métaprogrammation), `Object::Pad` — laboratoire officiel de Paul Evans pour Corinna — ou `Moo` + `Type::Tiny` restent les choix pragmatiques.
3. **Maturation de la sécurité Supply Chain (CPANSec)** : Le groupe **CPANSec** opère désormais comme *CVE Numbering Authority* (CNA) officiel du programme MITRE CVE pour Perl et CPAN. Il alimente la base `CPANSA::DB` consommée par `cpan-audit` et standardise la production de SBOM CycloneDX via `SBOM::CycloneDX` et `cdxgen`.
4. **Modernisation du *Harness* de test et de l'IDE** : Le duo **`Test2::V0` + `yath`** remplace définitivement `Test::More` + `prove` pour les nouveaux dépôts, et **`PerlNavigator`** (`pkgs.perlnavigator`) s'impose comme serveur LSP principal.

> **Choix de socle pour `template-perl`** : Cibler **`Perl 5.42`** (ou **`5.40`** minimum) comme version de référence dans Nixpkgs (`pkgs.perl542` / `pkgs.perl540`), imposer `use v5.40;` en en-tête de tout fichier Perl, et encapsuler chaque vérification dans des portes silencieuses en cas de succès.

---

## 2. Taxonomie détaillée (8 catégories)

### Catégorie 1 — Packaging, gestion des dépendances, reproductibilité Nix et formatage

#### 1.1 Déclaration et résolution des dépendances : `cpanfile`, `Carton`, `cpanm`, `cpm` vs Nix

Dans un dépôt moderne, deux exigences coexistent : la **portabilité CPAN** (métadonnées standard pour les utilisateurs hors Nix et les outils SCA) et la **reproductibilité bit-à-bit** (environnement Nix isolé sans accès réseau en CI).

* **`cpanfile`** *(Production — Recommandé)* : Format standard de déclaration des dépendances par phase (`runtime`, `test`, `configure`, `develop`). Il sert de source de vérité unique lue par `Carton`, `cpm`, `cpanm`, `Module::Build::Tiny`, `cpan-audit` et `cdxgen`.
* **`Carton`** *(Production — Applications déployées hors Nix)* : Équivalent de Bundler/Poetry. Il génère un fichier `cpanfile.snapshot` qui fige l'arbre exact des dépendances dans un dossier `local/`. Utile si le projet déploie des applications web (`Mojolicious`, `Dancer2`) en conteneur sans Nix.
* **`App::cpm` (`cpm`)** *(Production — CI hors Nix)* : Client CPAN concurrent écrit en Perl pur, nettement plus rapide que `cpanm` (`App::cpanminus`) pour installer les dépendances d'un `cpanfile` en parallèle.
* **Nix `perl.withPackages` / `pkgs.perl542Packages` (ou `pkgs.perl540Packages` / `pkgs.perlPackages`)** *(Production — Socle de `template-perl`)* : Nixpkgs fournit un interpréteur isolé et ses modules compilés (y compris les extensions XS comme `Type::Tiny::XS`, `Devel::Cover`, `Devel::NYTProf`) dans `/nix/store`. Les ensembles versionnés (`perl540Packages`, `perl542Packages`) garantissent l'alignement ABI exact entre l'interpréteur et les modules XS. Pour les rares modules CPAN absents de Nixpkgs, `buildPerlPackage` ou `buildPerlModule` (générés via `nix-generate-from-cpan`) comblent l'écart proprement dans un overlay.

**Stratégie hybride recommandée pour `template-perl`** : Nix pilote le `devShell` et la CI de façon 100 % hermétique via `perl.withPackages`, tandis que le `cpanfile` reste maintenu à la racine pour documenter le contrat CPAN, alimenter `cpan-audit deps .` et permettre la génération de SBOM CycloneDX via `cdxgen`.

#### 1.2 Outils de construction de distributions CPAN

| Outil | Complexité | Dépendances auteur | Support XS | Héritabilité Copier | Verdict `template-perl` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Module::Build::Tiny`** | Très faible (~200 lignes) | Minimales | Limité (Perl pur recommandé) | Excellente (`Build.PL` d'une ligne) | **Recommandé par défaut** (`project_type: distribution`) |
| **`ExtUtils::MakeMaker`** | Moyenne (`Makefile.PL`) | Core Perl (zéro dep externe) | Complet (C/XS) | Bonne, mais verbeux | Optionnel (uniquement si code XS requis) |
| **`Minilla`** | Faible (convention > config) | Modérées | Via `Module::Build::Tiny` ou `EUMM` | Bonne pour le cycle de release (`minil release`) | Optionnel pour la publication CPAN |
| **`Dist::Zilla` (`dzil`)** | Élevée (`dist.ini`, plugins) | Très lourdes (dizaines de modules) | Via plugins | Médiocre (risque d'enfer de dépendances auteur) | **À exclure du gabarit de base** |

Pour un gabarit héritable destiné aux développeurs et aux agents IA, **`Module::Build::Tiny`** associé à un `cpanfile` explicite élimine toute génération opaque de fichiers (`dist.ini` qui réécrit le code à la volée). Le dépôt source reste directement exécutable et testable sans étape de pré-build cachée.

#### 1.3 Formatage et gestion des imports

* **`Perl::Tidy` (`perltidy` v20260826)** *(Production — Obligatoire)* : Formateur de référence pour Perl.
  - Mode correction : `perltidy -b -bext='/' <fichiers>` (réécriture sur place sans fichier `.bak`).
  - Mode vérification CI en lecture seule : **`perltidy --assert-tidy`** (ou `-ast`). Cette option compare les empreintes MD5 du flux d'entrée et du flux formaté, n'écrit aucun fichier `.tdy` et renvoie un code de sortie non nul si le fichier n'est pas conforme. Attention : ne jamais combiner `--assert-tidy` avec `--quiet` (`-q`) si l'on souhaite conserver le diagnostic d'erreur.
  - Compatibilité 5.40/5.42 : Utiliser impérativement une version récente (`>= 2025`) afin d'indenter correctement `class`, `field`, `method`, `try`/`catch` et les attributs `:reader`/`:writer`/`:param`.
* **`App::perlimports` (`perlimports`)** *(Production — Recommandé)* : Inspiré de `goimports`, cet outil nettoie, trie et rend explicites les listes d'imports (`use Scalar::Util qw(blessed);`), supprime les imports inutilisés et prévient la pollution d'espaces de noms.
  - Mode correction : `perlimports -i lib t`.
  - Mode vérification CI : `perlimports --lint lib t`.
  - Configuration : fichier `perlimports.toml` (ou `.perlimports.toml`) à la racine du dépôt, utilisant des booléens TOML explicites (sans préfixe `no_`).
* **Intégration `treefmt-nix`** :
  - `treefmt-nix` dispose d'un module natif **`programs.perltidy.enable = true;`** (qui s'appuie sur `pkgs.perlPackages.PerlTidy` ou le paquet configuré).
  - `perlimports` ne possède pas de module natif `programs.perlimports` dans `treefmt-nix` en 2026 : il s'intègre proprement comme formateur personnalisé via `settings.formatter.perlimports` (si présent dans le paquet Nixpkgs ou un overlay).

---

### Catégorie 2 — Compilation statique, pragmas stricts et linting sémantique

#### 2.1 Vérification syntaxique native : `perl -wc`

La commande `perl -Ilib -wc <fichier>` compile le fichier avec tous les avertissements activés sans exécuter le corps principal.

> **Point de vigilance sécurité et effets de bord** : Contrairement à un analyseur purement lexical, `perl -c` **exécute réellement tous les blocs `BEGIN` et les instructions `use`** lors de la compilation. Il ne doit jamais tourner sur du code non fiable hors bac à sable. En CI sur du code du dépôt, `perl -wc` reste la première barrière indispensable car seul l'interpréteur Perl garantit la validité exacte de la grammaire 5.40/5.42.

#### 2.2 Pragmas stricts modernes (`use v5.40;`, `autodie` vs `FATAL warnings`)

En Perl 5.40+, l'en-tête standard remplace une pile entière de pragmas hérités :

| Effet | Perl < 5.36 (historique) | Perl 5.40 (`use v5.40;`) | Perl 5.42 (`use v5.42;`) |
| :--- | :--- | :--- | :--- |
| `strict` & `warnings` | Manuels (`use strict; use warnings;`) | **Implicites** | **Implicites** |
| Signatures de fonctions | Expérimentales | **Stables et actives** | **Stables et actives** |
| `indirect` & `multidimensional` | Modules CPAN (`no indirect;`) | **Désactivés nativement** | **Désactivés nativement** |
| `bareword_filehandles` | Module CPAN (`no bareword::filehandles;`) | **Désactivé nativement** | **Désactivé nativement** |
| `module_true` (fin sans `1;`) | Absent | **Actif** | **Actif** |
| `try` / `catch` & `builtin` | Modules CPAN (`Try::Tiny`, `Scalar::Util`) | **Stables et actifs** | **Stables et actifs** |
| Séparateur `'` (`Foo'Bar`) | Actif | Actif | **Désactivé nativement** |

**Pourquoi éviter `use warnings FATAL => 'all';` en production ?**
Rendre tous les avertissements fatals globalement est un anti-pattern reconnu dans la communauté Perl moderne :
1. Une mise à jour mineure de Perl peut introduire une nouvelle catégorie d'avertissement et faire planter en production un code jusque-là sain.
2. Les avertissements fatals peuvent se propager de façon inattendue vers des dépendances tierces qui n'ont pas été conçues pour lever des exceptions sur un simple `warn`.

**Alternative rigoureuse retenue pour `template-perl`** :
* En code de production : `use v5.40;` + `use autodie;` (ou `use autodie qw(:all);` si `IPC::System::Simple` est présent pour couvrir `system()`/`exec()`), qui transforme proprement les échecs d'appels système (`open`, `close`, `mkdir`, etc.) en exceptions typées `autodie::exception`.
* En tests CI : tolérance zéro sur les avertissements via `Test::Warnings` ou `Test2::V0` (`no_warnings { ... }`), combinée à `perl -wc`.

#### 2.3 `Perl::Critic` et son écosystème de politiques

**`Perl::Critic` (v1.156)** reste l'analyseur statique sémantique incontournable en Perl. Il repose sur `PPI` et classe ses règles selon 5 niveaux de sévérité : `5` (*gentle*), `4` (*stern*), `3` (*harsh*), `2` (*cruel*) et `1` (*brutal*).

* **Arbitrage de sévérité (1 vs 2 vs 3)** :
  - **Sévérité 1 (*brutal*) brute** : Non viable par défaut en 2026. Elle active des règles stylistiques datées de *Perl Best Practices* (2005) incompatibles avec les idiomes modernes (ex. interdiction de `use v5.40` sur d'anciens profils, exigence de POD strict sur chaque sous-routine privée, interdiction d'interpolation ou de post-conditions idiomatiques). Elle provoque un déluge de faux positifs et pousse les agents IA à multiplier les directives `## no critic`.
  - **Sévérité 3 (*harsh*) ou 2 (*cruel*) curée** : **Verdict recommandé**. Partir de `severity = 3` (ou `2`), activer explicitement les règles critiques de sévérité 1/2 pertinentes (sécurité, complexité, bugs), et désactiver les quelques règles obsolètes face à Perl 5.40+.
* **Extensions incontournables en 2026** :
  - **`Perl::Critic::Community` (v1.0.4)** *(Production — Obligatoire)* : Successeur officiel de **`Perl::Critic::Freenode`** (renommé et déprécié). Fournit 18 politiques modernes ciblant les vrais pièges : `AmpersandSubCalls`, `ArrayAssignAref`, `BarewordFilehandles`, `ConditionalDeclarations`, `ConditionalImplicitReturn`, `DeprecatedFeatures`, `DiscouragedModules`, `DollarAB`, `Each`, `EmptyReturn`, `IndirectObjectNotation`, `LexicalForeachIterator`, `POSIXImports`, `PreferredAlternatives`, `Prototypes`, `SplitQuotedPattern`, `StrictWarnings`, `Threads`.
  - **`Perl::Critic::TooMuchCode` (v0.19)** *(Production — Recommandé)* : Détecte le code mort et les redondances : `ProhibitUnusedImport`, `ProhibitUnusedInclude`, `ProhibitUnusedConstant`, `ProhibitDuplicateLiteral`, `ProhibitDuplicateSub`, `ProhibitLargeTryBlock`, `ProhibitLargeBlock`, `ProhibitExtraStricture`, `ProhibitUnnecessaryScalarKeyword`, `ProhibitUnnecessaryUTF8Pragma`, `ExcessiveColons`.
  - **`Perl::Critic::StricterSubs` (v0.08)** *(Production — Optionnel)* : Vérifie l'existence des sous-programmes appelés et la cohérence des imports/déclarations. Utile sur du code procédural, mais parfois bruyant avec la métaprogrammation et les méthodes dynamiques.
  - **`Perl::Critic::Pulp`**, **`Perl::Critic::Bangs`**, **`Perl::Critic::Moose`** *(Ciblés)* : `Pulp` apporte d'excellentes vérifications de compatibilité et d'erreurs subtiles (ex. `ProhibitDuplicateHashLiteralKeys`, `ProhibitUseQuotedVersion`), `Bangs` renforce la clarté des variables/commentaires (`ProhibitVagueNames`, `ProhibitBitwiseOperators`), et `Moose` ne s'active que dans un gabarit enfant utilisant Moose.
* **Frictions connues entre `PPI` (v1.292) / `Perl::Critic` et Perl 5.40/5.42** :
  - `Modules::RequireEndWithOne` entre en conflit avec `module_true` (`use v5.38+`) si le `1;` final est omis. Recommandation : soit désactiver la règle `[-Modules::RequireEndWithOne]` sous `v5.40+`, soit conserver `1;` pour la compatibilité universelle des outils.
  - `Subroutines::RequireArgUnpacking` génère des faux positifs sur les signatures natives (`sub foo ($a, $b)`) selon les versions : désactiver `[-Subroutines::RequireArgUnpacking]` quand les signatures natives sont imposées.
  - `Subroutines::RequireFinalReturn` peut produire des faux positifs sur les blocs `try`/`catch` natifs sans point-virgule terminal.
  - `Modules::ProhibitExcessMainComplexity` comptabilise parfois les déclarations de `class`/`field`/`ADJUST` hors blocs `sub` dans la complexité principale.
* **Sortie SARIF** : `perlcritic` ne génère **pas de SARIF nativement**. Il faut soit formater la sortie via `--verbose "%f:%l:%c:%s:%p:%m\n"` et la convertir en SARIF 2.1.0 par un petit script Perl/jq en CI, soit passer par un agrégateur externe (ex. MegaLinter).

#### 2.4 Version minimale, POD et serveurs de langage (LSP)

* **`Perl::MinimumVersion` (v1.44)** et **`Perl::MinimumVersion::Fast` (v0.22)** + **`Test::MinimumVersion`** *(Production — Recommandé)* : Vérifient que la syntaxe réelle du code ne dépasse pas la version déclarée (`use v5.40;` et `cpanfile`). `Perl::MinimumVersion::Fast` s'appuie sur `Compiler::Lexer`, s'exécute beaucoup plus vite et suit activement les syntaxes jusqu'à Perl 5.42/5.44.
* **`Pod::Checker` (`podchecker`)**, **`Test::Pod`** et **`Test::Pod::Coverage`** *(Production — Recommandé pour `distribution`)* : `podchecker` est inclus dans le cœur Perl et valide la syntaxe POD en CLI sans dépendance. `Test::Pod` et `Test::Pod::Coverage` s'exécutent dans les tests auteur (`xt/`) pour vérifier que chaque sous-programme public d'une distribution CPAN est documenté.
* **LSP (`PerlNavigator` vs `PLS`)** :
  - **`PerlNavigator`** (`pkgs.perlnavigator`) *(Production — Standard de facto)* : Maintenu activement, empaqueté dans Nixpkgs, Debian et Ubuntu. Il orchestre `perl -c`, `perlcritic`, `perltidy` et la résolution `@INC` multi-dossiers sans configuration complexe.
  - **`PLS` (`FractalBoy/PLS`)** *(Maintenance lente)* : Implémentation légère en Perl pur, fonctionnelle mais moins suivie que `PerlNavigator` en 2025–2026.

---

### Catégorie 3 — Analyse statique avancée, détection de bugs, types et métriques

L'analyse statique avancée en Perl est contrainte par la nature dynamique du langage (voir Catégorie 7). Les outils fiables combinent analyse PDOM (`PPI`), inspection des *opcodes* compilés (`B::*`) et contrats de types vérifiés à l'exécution.

* **`Perl::Critic::TooMuchCode`** *(Production)* : Premier filtre anti-code mort (imports `qw(...)` inutilisés, modules `use` non référencés, constantes mortes, sous-programmes dupliqués).
* **`Test::Vars` (`App::perlvars`) vs `Test::UnusedVars`** *(Production avec réserve 5.40+)* : `Test::Vars` inspecte les tables de symboles et les lexèmes compilés pour repérer les variables lexicales `my` inutilisées (chose que `perl -w` ne signale pas toujours). `Test::UnusedVars` n'est qu'un alias historique pour `Dist::Zilla` — utiliser directement `Test::Vars` ou la CLI `perlvars`. *Réserve* : vérifier les faux positifs éventuels sur les champs `field` de Corinna 5.40+.
* **`Test::Compile`** *(Production)* : Vérifie la compilation isolée de tous les `.pm` et scripts `.pl` dans des sous-processus `$^X -c` propres. 100 % compatible Perl 5.40/5.42/5.44 car il délègue au binaire Perl courant.
* **`B::Lint`** *(Legacy / Abandonné — À exclure)* : Retiré du cœur Perl dès la version 5.20 et pratiquement non maintenu sur CPAN. Son inspection directe de l'arbre d'opcodes casse sur les constructions syntaxiques modernes. Ne pas l'inclure dans `template-perl`.
* **Validation de types au runtime : `Type::Tiny` + `Types::Standard` / `Types::Common` + `Type::Params`** *(Production — Recommandé)* :
  - C'est le standard de facto pour compenser l'absence de typage statique. `Type::Tiny` compile les contraintes en code Perl optimisé (et accéléré en C si `Type::Tiny::XS` est installé).
  - Compatible avec tous les styles OO (`Corinna`, `Object::Pad`, `Moo`, `Moose`) et avec les fonctions procédurales via `Type::Params` (`signature_for` / `signature`).
* **Analyseurs AST / Lexers et compilateurs alternatifs** :
  - **`PPI` (v1.292)** : Standard d'analyse statique documentaire, utilisé par `Perl::Critic` et `Perl::Metrics::Lite`.
  - **`Compiler::Lexer`** : Analyseur lexical XS rapide, utilisé par `Perl::MinimumVersion::Fast`.
  - **`RPerl`** *(Niche / Expérimental — À exclure)* : Compilateur d'un sous-ensemble strictement typé de Perl 5 vers C++. Très faible adoption industrielle, syntaxe contraignante et incompatibilité avec l'écosystème CPAN moderne.
* **Métriques de complexité** :
  - **`Perl::Metrics::Lite`** *(Production — Recommandé si reporting séparé)* : Successeur léger de **`Perl::Metrics::Simple`** (plus ancien), calculant lignes de code, nombre de sous-programmes et complexité cyclomatique de McCabe via `PPI`.
  - Dans `template-perl`, les politiques intégrées de `Perl::Critic` (`Subroutines::ProhibitExcessComplexity` avec `max_mccabe = 15` et `Modules::ProhibitExcessMainComplexity`) suffisent généralement comme porte bloquante sans multiplier les outils.

---

### Catégorie 4 — Sécurité SAST, Taint Mode, Policy-as-Code, Secrets et Supply Chain

#### 4.1 Perl Taint Mode (`perl -T` / `Taint::Runtime`)

* **Mode Taint natif (`perl -T` / `perl -t`)** *(Production ciblée)* : Mécanisme historique d'analyse dynamique de flux de données (*dynamic taint tracking*) intégré à l'interpréteur. Toute donnée issue de l'extérieur (`@ARGV`, `%ENV`, entrées fichiers/réseau) est marquée souillée (*tainted*) et bloque les opérations sensibles (`system`, `exec`, `open` en écriture, `eval`, `unlink`) tant qu'elle n'est pas validée par une expression régulière à capture.
  - **Statut 5.38–5.42** : Toujours actif par défaut dans les binaires standard (y compris Nixpkgs). Seules des compilations personnalisées avec `-DNO_TAINT_SUPPORT` ou `-DSILENT_NO_TAINT_SUPPORT` (gain marginal de 3–5 %) le désactivent.
  - **Limites réelles** : Ne protège pas contre les injections SQL (DBI ne vérifie pas le flag taint sur les requêtes brutes), ni contre un « blanchiment » naïf (`$x =~ /(.*)/s; my $clean = $1;`), et entre souvent en friction avec les frameworks web modernes et le chargement dynamique de `@INC`. Utile avant tout pour les scripts CLI privilégiés ou les parsers exposés.
* **`Taint::Runtime`** *(Abandonné — Interdit)* : Dernière version `0.03` en 2007. Manipule des symboles internes `PL_tainted` en XS qui cassent ou provoquent des *segfaults* sur Perl 5.38–5.42. Ne jamais utiliser.

#### 4.2 SAST : `Perl::Critic` sécurité, `Semgrep` et `CodeQL`

Il faut être totalement lucide sur l'état du SAST multi-langages pour Perl en 2026 :

1. **`CodeQL` (GitHub)** : **Aucun support de Perl**. Le langage ne figure pas dans les extracteurs officiels et aucun extracteur communautaire fiable n'existe en raison de la grammaire dynamique de Perl.
2. **`Semgrep`** : **Aucun parser AST natif pour Perl**. Semgrep ne peut analyser Perl qu'en mode **`language: generic`** (appariement de motifs sensible aux espaces et blocs, métavariables limitées aux identifiants simples `[A-Za-z0-9_]+`) ou en mode `regex`. Il ne fait **aucun suivi de flux de données (*taint analysis*)** en Perl.
   - *Usage pertinent malgré cette limite* : Des règles Semgrep `generic`/`regex` personnalisées restent précieuses dans `template-perl` comme garde-fou rapide à sortie **SARIF native**, pour interdire des motifs dangereux que `Perl::Critic` ne couvre pas par défaut : désérialisation non sécurisée (`Storable::thaw`, `YAML::Load` au lieu de `YAML::PP`), interpolation directe dans `DBI` (`->do("... $var")`, `->prepare("... $var")`), `system()` à argument unique interpolé, fonctions cryptographiques obsolètes (`Digest::MD5`, `Digest::SHA1` pour mots de passe), ou motifs ReDoS évidents.
3. **`Perl::Critic` — Politiques de sécurité (CERT Perl Secure Coding)** *(Production — Obligatoire)* : Constitue le véritable socle SAST syntaxique pour Perl. Les politiques critiques à forcer en sévérité maximale (`severity = 5`) incluent :
   - `BuiltinFunctions::ProhibitStringyEval` (bloque l'exécution de code arbitraire via `eval "$str"`).
   - `InputOutput::ProhibitTwoArgOpen` (bloque l'injection de commande via `open my $fh, $user_file`).
   - `InputOutput::ProhibitBacktickOperators` (bloque `` `...` `` et `qx{}` ; impose `IPC::Open3` ou `IPC::Run3` en forme liste).
   - `TestingAndDebugging::ProhibitNoStrict` et `TestingAndDebugging::ProhibitNoWarnings` (bloque les références symboliques).
   - `InputOutput::RequireCheckedSyscalls` et `InputOutput::RequireCheckedOpen` (évite les erreurs silencieuses, compatible avec `use autodie;`).
   - `Community::BarewordFilehandles`, `Community::IndirectObjectNotation`, `Community::DiscouragedModules`, `Community::StrictWarnings`, `Community::Prototypes`.
   - `RegularExpressions::ProhibitComplexRegexes` (limite le risque de ReDoS et d'expressions illisibles).

#### 4.3 Supply Chain, Vulnérabilités, SBOM, Secrets et Policy-as-Code

* **`CPAN::Audit` (`cpan-audit`)** *(Production — Obligatoire)* : Scanne les dépendances (`cpan-audit deps .`, lisant `cpanfile`, `cpanfile.snapshot` ou `META.json`) et l'environnement installé (`cpan-audit installed`) contre la base **`CPANSA::DB`** maintenue par **CPANSec** (CNA MITRE officiel).
  - Code de sortie CI : depuis la v1.001, `0` si propre, ou `64 + N` si `N` avis de sécurité sont détectés (`--exit-zero` disponible en mode audit non bloquant).
  - Sortie structurée : supporte le format JSON (mais pas SARIF nativement).
  - *Limite Nix hermétique* : la base d'avis est embarquée dans le paquet `CPAN::Audit` (versionnée dans `flake.lock`). Une mise à jour régulière de `flake.lock` est donc indispensable pour garder la base CVE à jour.
* **SBOM CycloneDX et Trivy (`cdxgen` + `SBOM::CycloneDX` + `trivy sbom`)** *(Production — Recommandé)* :
  - **`cdxgen`** (`cdxgen -t perl --output sbom.cdx.json .`) lit nativement `cpanfile`, `cpanfile.snapshot` et `META.json`, puis génère un SBOM CycloneDX standard contenant des Package URLs `pkg:cpan/...`.
  - **`SBOM::CycloneDX`** (CPAN, ECMA-424) offre une alternative Perl native pour générer ou manipuler des SBOM CycloneDX et VEX/VDR par programme.
  - **`trivy sbom --scanners vuln,license --format sarif --output trivy.sarif sbom.cdx.json`** consomme le SBOM CycloneDX pour auditer les CVE et les licences, avec émission **SARIF native**.
* **Détection de secrets : `betterleaks`** *(Production — Obligatoire, hérité de `template-base`)* : Successeur actif de Gitleaks (désormais gelé fonctionnellement), créé par Zach Rice et disponible dans Nixpkgs (`pkgs.betterleaks`). Améliore la détection par entropie BPE et supporte les scans filesystem (`betterleaks fs .`) et historique Git (`betterleaks git .`) avec sortie SARIF.
* **Policy-as-Code : `OPA` / `Conftest`** *(Production — Recommandé)* : `conftest test` valide les artefacts déclaratifs du dépôt (`META.json`, `sbom.cdx.json`, workflows CI, `flake.lock`) contre des règles Rego versionnées dans `policy/` :
  - Vérification de la licence déclarée dans `META.json` (liste blanche SPDX).
  - Exigence de version minimale `perl >= 5.40.0` dans `META.json`.
  - Blocage des dépendances interdites ou non épinglées dans le SBOM CycloneDX / `cpanfile` exporté en JSON.

---

### Catégorie 5 — Tests unitaires, Mocking, Couverture et Tests d'intégration

C'est le point fort historique et contemporain de l'écosystème Perl.

#### 5.1 Framework d'assertions : `Test2::V0` vs `Test::More`

* **`Test2::V0`** (distribution `Test2::Suite`) *(Production — Obligatoire)* : Standard moderne qui remplace `Test::More`, `Test::Deep`, `Test::Fatal`, `Test::Warnings` et `Test::MockModule` par une interface cohérente :
  - Active automatiquement `strict` et `warnings`.
  - `is()` et `like()` comparent nativement les structures imbriquées avec des combinateurs déclaratifs (`hash { ... }`, `array { ... }`, `bag { ... }`, `object { ... }`, `D()`, `T()`, `F()`, `match(qr/...)`).
  - Gestion native des exceptions (`dies { ... }`, `lives { ... }`) et des avertissements (`warnings { ... }`, `no_warnings { ... }`).
  - Mocking intégré via `Test2::Tools::Mock` (`mock $class => (...)`), avec restauration automatique à la sortie de portée lexicale.
* **`Test::More`** *(Legacy maintenu)* : Toujours présent dans le cœur Perl, mais verbeux et fragmenté (oblige à combiner `Test::More` + `Test::Deep` + `Test::Fatal` + `Test::Warnings` + `Test::MockModule`). À réserver uniquement aux dépendances zéro-CPAN strictes.
* **Notes sur les anciens modules** : `Test::Exception` est découragé au profit de `Test::Fatal` ou `Test2::V0::dies` (problèmes subtils avec `$@` et les destructeurs). `Test::MockObject` est lourd et obsolète face à `Test2::Tools::Mock` ou `Test::MockModule`.

#### 5.2 Exécuteurs de tests : `yath` (`Test2::Harness`) vs `prove` (`Test::Harness`)

* **`yath` (`Test2::Harness` v1.000184)** *(Production — Recommandé)* : Conçu pour `Test2`.
  - Exécution parallèle rapide (`-j`), préchargement de modules (`-P`), chronométrage précis (`-T`), journaux d'événements JSONL compressés rejouables (`yath replay`).
  - Rapports structurés natifs : `--summary=summary.json` et export JUnit XML via `--renderer=Formatter --renderer=JUnit` (module `Test2::Harness::Renderer::JUnit`, variable `JUNIT_TEST_FILE`).
  - Mode silencieux adapté aux agents IA : `-q` / capture sur succès, affichage détaillé uniquement en cas d'échec.
* **`prove` (`Test::Harness`)** *(Production — Repli universel)* : Présent dans toute installation Perl standard. Indispensable en repli léger (`prove -lrf t`) et particulièrement fiable avec `Devel::Cover` lorsque le parallélisme de `yath` complique l'instrumentation d'opcodes.

#### 5.3 Couverture de code et profilage

* **`Devel::Cover` (v1.52)** *(Production — Obligatoire)* : Outil de couverture par instrumentation d'opcodes mesurant **statement**, **branch**, **condition**, **path**, **subroutine** et **pod**.
  - Exécution propre : `HARNESS_PERL_SWITCHES="-MDevel::Cover=-db,cover_db,+ignore,^t/" prove -lr t` (ou `yath test --no-fork` pour éviter les collisions de base `cover_db` entre processus *forkés*).
  - Rapports disponibles : `text`, `html_basic`, `json` (`cover_db/cover.json`), `compilation` (format IDE), ainsi que les plugins `Devel::Cover::Report::Clover` / `Cobertura`.
  - **Point critique CI** : La commande `cover` **ne possède pas de drapeau natif de seuil minimal** (type `--fail-under=80`). La porte `--coverage` de `template-perl` doit impérativement parser la sortie `cover -report json` (`cover_db/cover.json`) ou le résumé textuel pour renvoyer un code de sortie non nul sous le seuil configuré (ex. `>= 80 %` statement, `>= 70 %` branch).
* **`Test2::Plugin::Cover`** *(Complément rapide)* : Plugin XS pour `yath` (`--cover-write=coverage.json`) mesurant quels fichiers et sous-programmes sont touchés par chaque test (utile pour la sélection incrémentale de tests). Ne remplace pas `Devel::Cover` car il ne mesure ni les branches ni les conditions.
* **`Devel::NYTProf`** *(Production — Profilage hors CI bloquante)* : Profileur de performance de classe mondiale (ligne par ligne, bloc par bloc, graphe d'appels, flamegraphs HTML). À fournir dans le `devShell` Nix pour l'optimisation, sans l'exécuter dans les portes CI bloquantes.

---

### Catégorie 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing et Chaos

Cette catégorie constitue le **principal déficit technologique** de l'écosystème Perl en 2026. Toute conception honnête de gabarit doit documenter ces lacunes sans vendre d'outils moribonds.

* **Property-Based Testing (PBT)** *(Gap majeur)* :
  - **`Test::LectroTest`** : Pionnier inspiré de QuickCheck, mais **non maintenu / dormant** depuis de nombreuses années.
  - **`Test::QuickCheck` / `Test::RandomCheck` / `Test2::Tools::QuickCheck`** : Inexistants ou abandonnés ; aucun équivalent moderne maintenu avec *shrinking* intégré comparable à Hypothesis (Python) ou proptest (Rust) n'existe sur CPAN en 2026.
  - **`Test::Routine`** : Outil de structuration de suites de tests réutilisables (basé sur Moose), pas un moteur PBT génératif.
  - **Contournement pragmatique** : Utiliser des boucles déterministes amorcées par graine (`srand($seed)` affichée en cas d'échec) dans `Test2::V0` avec **`Faker`** / **`Data::Faker`** ou des générateurs dédiés pour tester les invariants des parsers et sérialiseurs.
* **Fuzzing** *(Gap pur Perl ; mature uniquement pour XS / CLI)* :
  - Aucun fuzzer guidé par couverture natif pour Perl pur (type `cargo-fuzz` ou `Atheris`) n'est maintenu (`Perl::Fuzz` n'est pas un standard viable).
  - **Approches utilisables** :
    1. Si le projet embarque du code C/XS : fuzzer directement la bibliothèque C sous-jacente avec **`AFL++`** ou **`libFuzzer`**.
    2. Pour les outils CLI Perl purs : fuzzing boîte noire via **`radamsa`** ou `AFL++` en mode non instrumenté (coût de démarrage de l'interpréteur élevé, réservé aux campagnes nocturnes, jamais à la boucle rapide).
* **Mutation Testing** *(Gap critique)* :
  - **`Devel::Mutator`** : Prototype CPAN **abandonné/dormant**, incapable de muter proprement l'AST de Perl moderne (signatures, Corinna, `try`/`catch`).
  - L'écosystème ne dispose d'aucun équivalent maintenu à `Mutant` (Ruby), `Stryker` (JS/TS) ou `mutmut` (Python). Des initiatives isolées comme `App::Test::Generator` restent expérimentales.
  - **Mitigation** : Exiger une couverture de **branches** et de **conditions** élevée via `Devel::Cover` (bien plus discriminante que la simple couverture de lignes) et des tests d'erreurs explicites (`dies`, `warnings`).
* **Chaos & Fault Injection** *(Approche pragmatique)* :
  - Au niveau unitaire : injection de pannes réseau, délais et erreurs I/O via `Test2::Tools::Mock` sur les clients (`HTTP::Tiny`, `Mojo::UserAgent`, `DBI`).
  - Au niveau intégration : outils agnostiques au langage (ex. `Toxiproxy` pour simuler latences et coupures TCP).

---

### Catégorie 7 — Vérification formelle, typage graduel et recherche (2022–2026)

* **L'indécidabilité du parsing Perl (« Only Perl can parse Perl »)** :
  - La grammaire de Perl 5 est Turing-complète dès la phase de compilation : des blocs `BEGIN`, des prototypes et des plugins de mots-clés (`PL_keyword_plugin`) peuvent modifier la façon dont les jetons suivants sont analysés.
  - Adam Kennedy a formalisé cette limite en reliant l'analyse statique complète de Perl au **problème de l'arrêt** (*Halting Problem*) : aucun analyseur statique ne peut parser exactement 100 % des programmes Perl valides sans exécuter de code.
  - **Conséquence architecturale** : `PPI` contourne le problème en analysant Perl comme un *document* (PDOM) plutôt que comme du code compilé, au prix d'heuristiques faillibles sur les syntaxes récentes.
* **`Guacamole` et « Standard Perl »** *(Recherche / Niche)* :
  - Développé par Sawyer X et Vickenty Fesunov (basé sur le moteur de parsing Marpa), `Guacamole` définit un sous-ensemble grammatical BNF statiquement analysable nommé *Standard Perl*, qui exclut les constructions ambiguës. Le projet reste toutefois de niche et n'a pas remplacé `PPI` dans l'outillage quotidien (`Perl::Critic`, `Perl::Tidy`, `PerlNavigator`).
* **Typage graduel et extensions syntaxiques** :
  - **`Type::Tiny` + `Types::Common` + `Type::Params`** : Modèle dominant de typage graduel *au runtime*. Il offre des contrats de signatures rapides sans modifier le parser du langage.
  - **`Function::Parameters` et `Kavorka`** : Anciens plugins de mots-clés ajoutant des signatures typées (`fun foo (Int $x)`). Largement supplantés par les signatures natives de Perl 5.36+ associées à `Type::Params` (ou `Object::Pad`), bien qu'encore présents dans des bases de code Moo/Moose antérieures.
  - **`Syntax::Keyword::Dynamically`** (Paul Evans) : Apporte l'affectation dynamique lexicalement sûre (`dynamically $var = ...;`), complément propre à `local` pour les objets et variables lexicales.
* **Feuille de route Corinna (RFC 2022–2026)** :
  - Pilotée par Paul Evans (`leonerd`) et Curtis « Ovid » Poe, la spécification Corinna intègre progressivement un système objet moderne au cœur de Perl (`5.38` → `5.44`) en s'appuyant sur `Object::Pad` comme prototype industriel. Les prochaines étapes encore ouvertes concernent les **rôles** (`role`), un **protocole méta-objet (MOP)** officiel et, potentiellement, le support de contraintes de types natives sur les champs (`field`).
* **Recherche académique (2022–2026)** :
  - Les travaux récents sur l'analyse statique, le typage graduel et la vérification formelle des langages dynamiques se concentrent presque exclusivement sur Python (Mypy, Pyright, Pyrefly), JavaScript/TypeScript, Ruby (Sorbet, RBS) et PHP (PHPStan, Psalm). Perl 5 ne bénéficie pratiquement d'aucun investissement académique ou industriel sur un vérificateur de types statique ; les travaux sur le typage graduel dans la famille Perl ont basculé vers **Raku**.

---

### Catégorie 8 — Harness Engineering pour agents IA & Architecture héritable (`template-perl` -> `template-<techno>-perl`)

Les grands modèles de langage (LLM) génèrent fréquemment du Perl « fossile » issu de leur corpus d'entraînement (années 1995–2012 : `open(FH, $file)`, `my ($a, $b) = @_;`, `eval "$code"`, `Test::More`, oublis de `strict`, regex vulnérables). Un gabarit agentique performant doit combiner des **règles prescriptives courtes** (`.agents/stack-perl.md`) et des **portes de vérification stratifiées, déterministes et silencieuses en cas de succès**.

#### 8.1 Portes de vérification stratifiées (*Silent-on-Success*)

Pour préserver la fenêtre de contexte des agents IA tout en garantissant un retour rapide (*fail-fast*), le script `scripts/verify-perl.sh` (orchestré par `verify.sh` de `template-base`) découpe les contrôles en quatre couches ordonnées par coût d'exécution :

| Porte | Commande | Outils exécutés | Temps cible | Comportement en succès |
| :--- | :--- | :--- | :--- | :--- |
| **`--lint`** | `verify-perl.sh --lint` | 1. `perltidy --assert-tidy`<br>2. `perlimports --lint` (si activé)<br>3. `perl -Ilib -wc` sur tous les `.pm`/`.pl`/`.t`<br>4. `perlcritic --profile .perlcriticrc`<br>5. `podchecker -warnings` (si `distribution`)<br>6. `perlver --blame` (optionnel) | 1–5 s | Aucun bruit ; 1 ligne `OK [lint]` |
| **`--unit`** | `verify-perl.sh --unit` | `yath test -q -j$(nproc) t/` (ou `prove -lrfq t/`) | 1–10 s | 1 ligne `OK [unit]` (détails uniquement si échec) |
| **`--security`** | `verify-perl.sh --security` | 1. `perlcritic --theme security --severity 5`<br>2. `semgrep --config policy/semgrep-perl.yml --error`<br>3. `cpan-audit deps .`<br>4. `betterleaks fs --no-banner .`<br>5. `conftest test META.json` (si `distribution`) | 3–15 s | 1 ligne `OK [security]` |
| **`--coverage`** | `verify-perl.sh --coverage` | `HARNESS_PERL_SWITCHES="-MDevel::Cover=..." prove -lrq t/` + `cover -report json` + contrôle de seuil strict (statement ≥ 80 %, branch ≥ 70 %) | 5–30 s | 1 ligne `OK [coverage: stmt=XX% branch=YY%]` |
| **`--all`** | `verify-perl.sh --all` | Exécution séquentielle `--lint` → `--unit` → `--security` → `--coverage` + hooks `scripts/verify.d/*.sh` | 10–60 s | Résumé compact 1 ligne par porte |

#### 8.2 Pièges classiques des LLM en Perl (à bloquer dans `.agents/stack-perl.md` et les portes)

1. **Absence de `use v5.40;`** : les LLM écrivent souvent `use strict; use warnings;` sans version, ou oublient `warnings`.
2. **`open` à 2 arguments** (`open(FH, ">$file")`) et **descripteurs bareword** (`FH`) : risque d'injection de commande et de collision globale. Exiger `open my $fh, '<:encoding(UTF-8)', $path;`.
3. **Appels système non vérifiés** (`open`, `close`, `system`, `mkdir`) : exiger `use autodie;` (ou contrôle explicite).
4. **Interpolation shell dans `system()` ou backticks** (`` `cmd $arg` ``, `system("cmd $arg")`) : exiger la forme liste `system($cmd, @args)` ou `IPC::Run3` / `IPC::Open3`.
5. **`eval` sur chaîne de caractères** (`eval "$code"`) : interdit (RCE) ; utiliser `try { ... } catch ($e) { ... }` natif de 5.40.
6. **Confusion entre prototypes historiques et signatures** : un LLM écrit `sub add ($$)` en pensant typer les paramètres ou mélanger prototypes et signatures. Exiger les signatures natives `sub add ($left, $right)` et interdire les prototypes (`Community::Prototypes`).
7. **Écrasement implicite de `$_`** : boucles `while (<$fh>)` appelant une sous-routine qui modifie `$_` globalement. Exiger une variable lexicale explicite (`while (my $line = <$fh>)`).
8. **Notation objet indirecte** (`my $obj = new My::Class @args;`) et `each %hash` (itérateur global partagé corrompu en cas de sortie prématurée). Bloqués par `use v5.40;` et `Perl::Critic::Community`.
9. **Regex catastrophiques (ReDoS) et décontamination taint naïve** : quantificateurs imbriqués `(a+)+` et regex `/(.*)/` qui annulent l'intérêt de `-T`.
10. **Conflit `1;` vs `module_true`** : un LLM oublie `1;` sur un code `< v5.38` ou déclenche `Modules::RequireEndWithOne` sous `v5.40`. Trancher explicitement dans `.perlcriticrc` et `.agents/stack-perl.md`.
11. **Tests obsolètes en `Test::More` / `Try::Tiny` / `Moose`** : les LLM génèrent spontanément l'écosystème 2010 au lieu de `Test2::V0`, `try`/`catch` natif et `class` / `Object::Pad` / `Moo`.
12. **Oubli des encodages UTF-8** : ouvrir des fichiers texte sans `:encoding(UTF-8)` ou manipuler des littéraux Unicode sans `use utf8;`.

#### 8.3 Mécanismes d'héritabilité (`template-base` → `template-perl` → `template-<techno>-perl`)

Pour qu'un gabarit enfant (ex. `template-mojolicious-perl`, `template-dancer2-perl`, `template-dbix-perl`) étende `template-perl` sans dupliquer ni casser la configuration de base, l'architecture s'appuie sur **six points d'extension explicites** :

1. **Variable Copier `project_type` (`distribution` | `script`)** :
   - `distribution` : génère `Build.PL` (`Module::Build::Tiny`), `lib/<Namespace>.pm`, `Changes`, `META.json`, `t/`, `xt/` (`Test::Pod`, `Test::Pod::Coverage`, `Test::MinimumVersion`), active les contrôles POD et `conftest` sur `META.json`.
   - `script` : génère `bin/<app>.pl`, `lib/<App>/`, `t/`, `cpanfile` sans imposer `Build.PL` ni `Test::Pod::Coverage`.
2. **Module Nix composable `nix/parts/perl.nix`** :
   - Exporte une option `perlSelector` (sélectionnant par défaut `pkgs.perl542`, avec repli sur `pkgs.perl540` / `pkgs.perl`) et une liste **`extraPerlPackages = ps: [ ... ]`**.
   - Un gabarit enfant `template-mojolicious-perl` ajoute simplement `nix/parts/mojolicious.nix` qui enrichit `extraPerlPackages` (`ps: [ ps.Mojolicious ps.MojoPg ]`) sans toucher à `nix/parts/perl.nix`.
   - Active `programs.perltidy.enable = true;` dans `treefmt-nix`.
3. **Dépendances `cpanfile` extensibles** :
   - `cpanfile` contient les dépendances socles (test, lint) et charge optionnellement un fichier enfant `cpanfile.local` ou des blocs Copier dédiés si présent (`do './cpanfile.framework' if -f './cpanfile.framework';` — attention : vérifier la compatibilité `cdxgen`/`cpan-audit` ; préférer l'injection directe dans `cpanfile` par Copier afin de garder un `cpanfile` 100 % statique et analysable par `cdxgen` et `cpan-audit`).
4. **Hooks de vérification `scripts/verify.d/`** :
   - `scripts/verify-perl.sh` exécute automatiquement les scripts exécutables placés dans `scripts/verify.d/<gate>/*.sh` (ou préfixés `35-mojo-routes.sh`, `45-dancer2-security.sh`).
   - Les gabarits enfants ajoutent leurs propres portes (ex. validation des routes Mojolicious, lint de templates EP/TT, tests de migration SQL) sans modifier `scripts/verify-perl.sh`.
5. **Profils de linting extensibles (`.perlcriticrc`, `.perltidyrc`, `perlimports.toml`)** :
   - `.perlcriticrc` expose une section clairement délimitée pour `equivalent_modules` (ex. `Mojo::Base`, `Dancer2`, `Moo`, `Moose` dans `[Community::StrictWarnings]` et `[TestingAndDebugging::RequireUseStrict]`) et pour les politiques propres au framework.
6. **Politiques Rego & Semgrep modulaires (`policy/`)** :
   - `policy/perl/` regroupe les règles Conftest/OPA de base (`meta.rego`, `sbom.rego`) et `policy/semgrep-perl.yml` les règles de sécurité Perl génériques.
   - Les gabarits enfants ajoutent `policy/<framework>/*.rego` et `policy/semgrep-<framework>.yml` (ex. vérification CSRF / secrets de session Mojolicious ou Dancer2), chargés automatiquement par les portes `--security`.

---

## 3. Matrice comparative synthétique

> **Légende Nixpkgs** : Les noms d'attributs indiquent le chemin typique dans `nixpkgs` (les paquets CPAN vivent sous `pkgs.perlPackages.<Attr>`, aliasés par version sous `pkgs.perl540Packages.<Attr>` / `pkgs.perl542Packages.<Attr>`). Les paquets marqués *Overlay* ou *À vérifier* peuvent nécessiter un `buildPerlPackage` local selon le canal Nixpkgs épinglé.

| Outil | Catégorie | Maturité (2026) | Auto-fix | SARIF | Nixpkgs | Coût / Licence | Verdict pour `template-perl` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`perl -wc`** | Compil. / Lint | Très élevée (Core) | Non | Non | `pkgs.perl542` / `perl540` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** (`--lint`) |
| **`Perl::Tidy` (`perltidy`)** | Formatage | Très élevée (`20260826`) | Oui (`-b`) | Non | `perlPackages.PerlTidy` (+ `treefmt-nix` natif) | Gratuit / GPL-2.0+ | **Obligatoire** (`--lint` avec `--assert-tidy`) |
| **`App::perlimports`** | Formatage / Imports | Élevée | Oui (`-i`) | Non | `perlPackages.Appperlimports` *(vérifier canal / overlay)* | Gratuit / Artistic-2.0 | **Recommandé** (optionnel en base, custom `treefmt`) |
| **`Module::Build::Tiny`** | Packaging | Très élevée | Non | Non | `perlPackages.ModuleBuildTiny` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** si `project_type=distribution` |
| **`Carton`** | Dépendances | Élevée | Non | Non | `perlPackages.Carton` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (déploiements hors Nix) |
| **`App::cpm` (`cpm`)** | Dépendances | Élevée | Non | Non | `perlPackages.Appcpm` *(vérifier canal)* | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (CI hors Nix) |
| **`Minilla`** | Packaging | Élevée | Non | Non | `perlPackages.Minilla` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (publication CPAN) |
| **`Dist::Zilla`** | Packaging | Élevée (lourd) | Non | Non | `perlPackages.DistZilla` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Exclu du socle** (trop lourd pour héritage) |
| **`Perl::Critic`** | Lint / SAST | Très élevée (`1.156`) | Non | Non *(via wrapper)* | `perlPackages.PerlCritic` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** (`--lint` & `--security`) |
| **`Perl::Critic::Community`** | Lint moderne | Élevée (`1.0.4`) | Non | Non | `perlPackages.PerlCriticCommunity` | Gratuit / Artistic-2.0 | **Obligatoire** (`--lint`) |
| **`Perl::Critic::TooMuchCode`** | Code mort | Élevée (`0.19`) | Non | Non | `perlPackages.PerlCriticTooMuchCode` *(vérifier canal)* | Gratuit / MIT | **Recommandé** (`--lint`) |
| **`Perl::Critic::Freenode`** | Lint | Déprécié | Non | Non | — | Gratuit / Artistic-2.0 | **Exclu** (remplacé par `Community`) |
| **`Perl::Critic::StricterSubs`** | Lint | Moyenne (`0.08`) | Non | Non | `perlPackages.PerlCriticStricterSubs` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (attention aux faux positifs OO) |
| **`Perl::Critic::Pulp` / `Bangs`** | Lint | Élevée | Non | Non | `perlPackages.PerlCriticPulp` / `PerlCriticBangs` | Gratuit / GPL-3.0+ / Artistic-2.0 | **Optionnel** (règles choisies à la carte) |
| **`Perl::MinimumVersion::Fast`** | Compatibilité | Élevée (`0.22`) | Non | Non | `perlPackages.PerlMinimumVersionFast` *(ou `PerlMinimumVersion`)* | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Recommandé** (`xt/` ou `--lint`) |
| **`Pod::Checker` / `Test::Pod`** | Doc POD | Très élevée | Non | Non | Core / `perlPackages.TestPod` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** si `project_type=distribution` |
| **`Test::Pod::Coverage`** | Doc POD | Élevée | Non | Non | `perlPackages.TestPodCoverage` | Gratuit / Artistic-2.0 | **Recommandé** (`xt/`, `distribution`) |
| **`PerlNavigator`** | LSP | Élevée | Via `perltidy` | Non | `pkgs.perlnavigator` | Gratuit / MIT | **Recommandé** (`devShell` Nix) |
| **`PLS`** | LSP | Moyenne (lent) | Via `perltidy` | Non | `perlPackages.PLS` *(vérifier canal)* | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Non retenu** (`PerlNavigator` préféré) |
| **`Test::Vars`** | Bugs / Dead vars | Moyenne à élevée | Non | Non | `perlPackages.TestVars` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Recommandé** (`xt/`, surveiller Corinna) |
| **`Test::Compile`** | Compilation | Élevée | Non | Non | `perlPackages.TestCompile` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (`perl -wc` couvre déjà le besoin) |
| **`B::Lint`** | Analyse statique | Abandonné | Non | Non | — | Gratuit / Artistic-1.0 | **Exclu** (obsolète, casse sur Perl moderne) |
| **`Type::Tiny` / `Type::Params`** | Types runtime | Très élevée | Non | Non | `perlPackages.TypeTiny` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Recommandé** (contrats d'API) |
| **`Object::Pad`** | OO moderne | Élevée | Non | Non | `perlPackages.ObjectPad` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (pont Corinna avancé) |
| **`Perl::Metrics::Lite`** | Métriques | Moyenne | Non | Non | `perlPackages.PerlMetricsLite` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Optionnel** (`Perl::Critic` couvre McCabe) |
| **`perl -T` (Taint Mode)** | Sécurité runtime | Élevée (Core) | Non | Non | `pkgs.perl542` / `perl540` | Gratuit / Core | **Ciblé** (scripts CLI privilégiés / parsers) |
| **`Taint::Runtime`** | Sécurité runtime | Abandonné (`0.03`, 2007) | Non | Non | — | Gratuit / Artistic-1.0 | **Interdit** (cassé sur 5.38–5.42) |
| **`Semgrep` (`generic`/`regex`)** | SAST léger | Moyenne sur Perl | Partiel | **Oui** | `pkgs.semgrep` | Gratuit (OSS) / LGPL-2.1 | **Recommandé** en complément de `Perl::Critic` |
| **`CodeQL`** | SAST dataflow | **Inexistant (Perl)** | Non | Oui | — | Gratuit OSS / Propriétaire | **Non applicable** (Perl non supporté) |
| **`CPAN::Audit` (`cpan-audit`)** | SCA / CVE | Élevée (CPANSec) | Non | Non *(JSON)* | `perlPackages.CPANAudit` | Gratuit / Artistic-2.0 | **Obligatoire** (`--security`) |
| **`cdxgen` + `Trivy`** | SBOM + SCA | Élevée | Non | **Oui** (`trivy`) | `pkgs.cdxgen`, `pkgs.trivy` | Gratuit / Apache-2.0 | **Recommandé** (`--security` / CI release) |
| **`SBOM::CycloneDX`** | SBOM Perl | Moyenne à élevée | Non | Non | Overlay CPAN *(vérifier canal)* | Gratuit / Artistic-2.0 | **Optionnel** (génération programmatique) |
| **`betterleaks`** | Secrets | Élevée (2025–2026) | Non | **Oui** | `pkgs.betterleaks` | Gratuit / MIT | **Obligatoire** (`--security`, via `template-base`) |
| **`OPA` / `Conftest`** | Policy-as-Code | Très élevée | Non | Non *(JSON/TAP)* | `pkgs.conftest` / `pkgs.opa` | Gratuit / Apache-2.0 | **Recommandé** (`META.json`, SBOM, CI) |
| **`Test2::V0` (`Test2::Suite`)** | Tests + Mock | Très élevée | Non | Non | `perlPackages.Test2Suite` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** (`--unit`) |
| **`yath` (`Test2::Harness`)** | Runner tests | Très élevée (`1.000184`) | Non | Non *(JUnit/JSON)* | `perlPackages.Test2Harness` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Recommandé** (`--unit`, `prove` en repli) |
| **`Devel::Cover`** | Couverture | Très élevée (`1.52`) | Non | Non *(JSON/HTML)* | `perlPackages.DevelCover` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Obligatoire** (`--coverage` + script de seuil) |
| **`Devel::NYTProf`** | Profilage | Très élevée | Non | Non | `perlPackages.DevelNYTProf` | Gratuit / Artistic-1.0 ou GPL-1.0+ | **Recommandé** (`devShell` uniquement) |
| **`Test::LectroTest`** | PBT | Abandonné | Non | Non | `perlPackages.TestLectroTest` *(legacy)* | Gratuit / Artistic-1.0 | **Exclu** (non maintenu) |
| **`Devel::Mutator`** | Mutation | Abandonné | Non | Non | — | Gratuit / Artistic-1.0 | **Exclu** (cassé / non maintenu) |
| **`AFL++` / `radamsa`** | Fuzzing | Élevée (C/XS/CLI) | Non | Non | `pkgs.aflplusplus`, `pkgs.radamsa` | Gratuit / Apache-2.0 / MIT | **Optionnel** (projets XS ou parsers CLI critiques) |

---

## 4. Angles morts majeurs de l'écosystème Perl en 2026

Une architecture d'ingénierie honnête doit nommer les faiblesses structurelles de la plateforme plutôt que de les masquer derrière des outils fantômes. Sept angles morts dominent l'écosystème Perl en 2026 :

1. **Absence totale de typage statique vérifié à la compilation** : Contrairement à Python (Mypy/Pyright), Ruby (Sorbet), PHP (PHPStan) ou TypeScript, Perl 5 ne possède aucun vérificateur de types statique exploitable en production.
   - *Mitigation `template-perl`* : Signatures natives obligatoires (`use v5.40;`), validation stricte des frontières publiques par `Type::Tiny` + `Type::Params` et couverture unitaire élevée.
2. **Déficit majeur en SAST interprocédural et *taint analysis* statique** : **CodeQL ne supporte pas Perl** et **Semgrep n'a pas de parser AST Perl**. Aucune analyse statique open source ne suit un flux de données souillées de la requête HTTP jusqu'à une requête SQL ou un appel système à travers plusieurs fichiers.
   - *Mitigation `template-perl`* : Défense en profondeur combinant `Perl::Critic` sécurité (`severity = 5`), règles `Semgrep` en mode `generic`/`regex` sur les points de chute dangereux (`DBI`, `system`, `Storable`, `YAML`), `perl -T` sur les CLI sensibles et revues de politiques Conftest.
3. **Décalage entre l'évolution du langage (5.40–5.44) et le parser statique `PPI`** : `PPI` (et par ricochet `Perl::Critic` et `App::perlimports`) rattrape difficilement les nouvelles syntaxes (`class`, `field`, `method`, `:reader`/`:writer`, `try`/`catch`, paramètres nommés 5.44). Des faux positifs ou erreurs d'analyse apparaissent sur le code Corinna pur.
   - *Mitigation `template-perl`* : Exécuter systématiquement `perl -wc` avant `perlcritic`, épingler des versions récentes de `PPI` (`>= 1.292`), `Perl::Tidy` (`>= 2025`) et `Perl::Critic` (`>= 1.156`) dans Nix, et documenter les exceptions ciblées dans `.perlcriticrc`.
4. **Désert du *mutation testing* et du *property-based testing* maintenu** : `Devel::Mutator` et `Test::LectroTest` sont abandonnés. Aucun outil moderne ne valide automatiquement la capacité des tests à tuer des mutants ni ne réduit automatiquement (*shrinking*) des contre-exemples aléatoires.
   - *Mitigation `template-perl`* : Imposer des seuils stricts sur la couverture de **branches** et de **conditions** dans `Devel::Cover` (pas seulement les instructions), et encourager des tests d'invariants amorcés (`srand`) dans `Test2::V0`.
5. **Absence de fuzzing guidé par couverture pour Perl pur** : Pas d'équivalent pur Perl à `Atheris` ou `cargo-fuzz`. Seules les extensions C/XS ou les entrées CLI boîte noire peuvent être fuzzées efficacement (`AFL++`, `radamsa`).
   - *Mitigation `template-perl`* : Pour les parsers critiques, privilégier des bibliothèques C éprouvées exposées via XS (`Cpanel::JSON::XS`, `XML::LibXML`) ou exécuter une campagne `radamsa` dédiée hors boucle rapide.
6. **Absence de format SARIF natif et de seuil CLI natif dans l'outillage historique** : Ni `perlcritic`, ni `cpan-audit`, ni `Devel::Cover` n'émettent de SARIF natif ; `cover` ne sait pas non plus faire échouer une commande CI sous un pourcentage minimal.
   - *Mitigation `template-perl`* : Intégrer le calcul de seuil `Devel::Cover` directement dans `scripts/verify-perl.sh` (lecture de `cover_db/cover.json`), et centraliser l'émission SARIF via `trivy sbom --format sarif`, `semgrep --sarif`, `betterleaks --report-format sarif` et un convertisseur léger pour `perlcritic`.
7. **Fragmentation du verrouillage de dépendances** : `cpanfile` déclare des contraintes souples, tandis que `Carton` (`cpanfile.snapshot`) et Nix (`flake.lock`) verrouillent deux mondes différents. De plus, la base d'avis de `cpan-audit` est figée à la date de construction du paquet Nix si `flake.lock` n'est pas mis à jour régulièrement.
   - *Mitigation `template-perl`* : Utiliser Nix (`flake.lock`) comme verrouillage reproductible principal avec mise à jour automatisée (Renovate / Dependabot / `nix flake update` hebdomadaire), et maintenir `cpanfile` synchronisé pour `cpan-audit` et `cdxgen`.

---

## 5. Architecture de référence et snippets de configuration concrets

> Tous les commentaires dans les extraits de code ci-dessous suivent la norme **ASD-STE100** (anglais technique simplifié, phrases courtes à la voix active).

### 5.1 Arborescence cible de `template-perl`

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

### 5.2 `.perlcriticrc` (calibré Perl 5.40+ / 5.42 + sécurité)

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

### 5.3 `.perltidyrc` et `perlimports.toml`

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

### 5.4 `cpanfile` (double usage `distribution` / `script`)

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

### 5.5 `nix/parts/perl.nix` (module `flake-parts` héritable)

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

### 5.6 Test unitaire moderne (`t/01-example.t` avec `Test2::V0`)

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

### 5.7 Porte de vérification silencieuse (`scripts/verify-perl.sh`)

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

### 5.8 Garde-fous pour agents IA (`.agents/stack-perl.md`)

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
