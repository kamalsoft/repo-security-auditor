# Dependency and Supply-Chain Security

Goal: identify vulnerable, malicious, unmaintained, or suspicious dependencies and the build tooling that installs them, without sending the repository to external services.

## 1. Principles

- Use the ecosystem's own tools first. They use local lockfiles and the public advisory databases.
- Audit the lockfile, not only the manifest. The lockfile records what is actually installed.
- Check transitive dependencies, install-time scripts, and build plugins, not only direct dependencies.
- Dependency scanning sends package names and versions to advisory services. It must never send source code, configuration, or secrets. If a tool would upload project files, do not use it on a confidential project; use an offline or local advisory database instead.
- Record the tool name, version, database date, and exact command in the report.

## 2. Common Checks (all ecosystems)

1. **Known vulnerabilities**: run the ecosystem audit command (below) and record advisories by ID (CVE / GHSA / OSV).
2. **Lockfile presence and integrity**: a lockfile must exist for applications and be committed. Verify that it matches the manifest (no drift).
3. **Unpinned or wide ranges**: flag `*`, `latest`, `>=` without upper bound, and git or URL dependencies pointing at branches.
4. **Install-time code execution**: check for `preinstall`, `install`, `postinstall`, `setup.py` custom commands, Gradle plugins applied from unknown sources, and build scripts that download files.
5. **Typosquatting and namespace confusion**: names one character off from popular packages, recently created packages with high install claims, scope mismatches (`@org` packages that resolve to public registry copies).
6. **Maintenance and ownership**: deprecated packages, archived repositories, single unknown maintainer on a widely used package, recent ownership transfer.
7. **Source of artifacts**: packages installed from non-default registries, tarballs, or Git URLs. Verify the registry is intended.
8. **Licenses**: note copyleft or unknown licenses only as informational unless policy requires otherwise.
9. **Vendored code**: copied third-party code inside the repo with no version record. Check against upstream if possible.
10. **Dev vs. production**: confirm vulnerable packages are not shipped to production, or record that they are.

## 3. Ecosystem Procedures

### 3.1 npm / Node.js (npm, pnpm, yarn)

- Audit: `npm audit --package-lock-only` (npm), `pnpm audit`, `yarn npm audit`.
- Lockfile: `package-lock.json`, `pnpm-lock.yaml`, or `yarn.lock` must be present and consistent. Run `npm ci --dry-run` to detect drift.
- Install scripts: `npm query ':attr(scripts, [install])'` or inspect `node_modules/*/package.json` for `preinstall`, `install`, `postinstall`. Install with `--ignore-scripts` in a throwaway environment to compare behavior.
- Registries: check `.npmrc` for custom registries and auth tokens (token values must not be printed).
- Check `package.json` for `overrides`, `resolutions`, and git or `file:` dependencies.

### 3.2 Python (pip, Poetry, uv, pipenv)

- Audit: `pip-audit` (uses PyPI advisory data). For offline use, pre-download the advisory database.
- Lockfile: `requirements.txt` with hashes (`pip-compile --generate-hashes`), `poetry.lock`, `uv.lock`, or `Pipfile.lock`. Flag unpinned requirements in deployable apps.
- Install-time code: `setup.py` and build backends run arbitrary code. Inspect any package built from source. Prefer `--only-binary :all:` where feasible.
- Check for `--index-url` or `--extra-index-url` pointing at unexpected hosts (dependency confusion).
- Check `requirements` files for direct URL dependencies (`pkg @ https://...`).

### 3.3 Java (Maven)

- Audit: `mvn org.owasp:dependency-check-maven:check` (uses NVD data; configure to use a local data mirror for confidential projects) or `mvn versions:display-dependency-updates` for staleness.
- Inspect `pom.xml` for `<repositories>` pointing to non-Central hosts and for `<scope>system</scope>` dependencies pointing at local JARs (unverifiable).
- Check Maven wrapper scripts and `.mvn/` config for downloads from unknown URLs.
- Verify checksums or signatures where published.

### 3.4 Java / Kotlin (Gradle)

- Audit: OWASP Dependency-Check Gradle plugin, or `gradle dependencies` plus advisory lookup.
- Inspect `build.gradle(.kts)`, `settings.gradle`, and `buildSrc/` for plugins applied from unknown repositories and for `apply from:` remote scripts.
- Check `gradle/verification-metadata.xml` if dependency verification is enabled; recommend enabling it if not.
- Review `gradlew` wrapper download URL and checksum.

### 3.5 Go

- Audit: `govulncheck ./...` (reports only vulnerabilities reachable from code, which reduces noise) and `go list -m -u all` for updates.
- Lockfile: `go.sum` must be committed. Verify with `go mod verify`.
- Inspect `go.mod` for `replace` directives pointing at local paths or forks.
- Check `GOPROXY` and `GONOSUMDB` / `GOFLAGS` settings for bypassing the checksum database.

### 3.6 Rust (Cargo)

- Audit: `cargo audit` (RustSec advisory database) and `cargo deny check` for advisories, licenses, bans, and sources.
- Lockfile: `Cargo.lock` should be committed for binaries and applications.
- Inspect `build.rs` files: they run arbitrary code at build time.
- Check `[patch]` and `[source]` sections in `Cargo.toml` and `.cargo/config.toml` for alternate registries or git sources.

### 3.7 .NET (NuGet)

- Audit: `dotnet list package --vulnerable --include-transitive`. Use `--include-transitive` to see indirect issues.
- Outdated: `dotnet list package --outdated`.
- Lockfile: `packages.lock.json` (enable with `RestorePackagesWithLockFile`) for reproducible restores.
- Inspect `NuGet.Config` for package sources. Flag unexpected or unauthenticated feeds.
- Check `.csproj` for `PackageReference` with `Version="*"` or floating versions.
- Inspect `<Target>` build steps and `Directory.Build.props` for downloads or scripts.

## 4. Malicious Package Indicators

Flag for manual review when you see:

- Install-time scripts that contact the network, read credential files, or decode and execute payloads.
- Obfuscated or minified code in packages that should be plain source.
- Packages whose published source differs from the repository they claim (compare tarball contents with the upstream repo at the tagged version, where available).
- Sudden new maintainers or version releases with large unexplained code additions.
- Dependency names that match internal package names but come from a public registry (dependency confusion).

Do not install a suspicious package to inspect it on the host. Inspect it from the registry metadata or the downloaded archive, unpacked into a new empty directory, and read it there.

## 5. Remediation Actions

- Upgrade to the smallest patched version (see remediation-policy.md, section 5).
- If no fix exists, record the finding with the advisory ID, reachability (for example `govulncheck` symbol trace), and any mitigation.
- Remove unused dependencies only after confirming they are unused (grep imports, run tests).
- Replace abandoned packages only with user approval (Review class).
- Pin registries and enable lockfile verification where the ecosystem supports it (Safe for lockfile additions; Review for changing registries).

## 6. Report Entry Template

For each dependency finding, record:

- Ecosystem, package name, installed version, and manifest location
- Advisory ID(s) and severity as reported by the tool
- Whether the vulnerable code is reachable (if the tool can tell)
- Dev-only or production
- Install-time script involvement (yes/no, with the script content summary)
- Fix available (version) or none
- Classification and verification status per the remediation policy
