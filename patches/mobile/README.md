# Patch series

`git format-patch` mails, applied **in lexical order** with `git am --3way` on top of an
upstream NuvioMobile release tag. Series basis: tag `1.1.0-beta.6` (HEAD `30f3990f`).
`REVISION` holds the current patch revision; patch 0002 stamps it into `versionCode` in
gradle as `upstream versionCode x 100 + revision`, so CI passes no version overrides.

## 0001-addon-skip-segments.patch — read skip segments from the addon stream behaviorHints

Stremio addons can attach skip segments to stream rows (`behaviorHints.skipSegments` as
`{type,start,end}` in seconds); the patched player prefers them over IntroDB lookups.
The segments land in the `StreamModels`/`StreamParser` behaviorHints block, are kept in
the `AddonSkipSegmentStore`, and feed the native player skip path.

## 0002-build-identity.patch — build identity for a patched distribution

- `applicationIdSuffix ".tvp"` — the patched build installs **beside** the official app
- `versionCode` becomes `upstream versionCode x 100 + revision` in gradle
  (`val patchRevision = 1`, kept in sync with this directory's `REVISION`); upstream
  versionCode itself comes from `iosApp/Configuration/Version.xcconfig`
  (`CURRENT_PROJECT_VERSION` — `androidApp/build.gradle.kts` carries no literal)
- `versionName` gets a `" (patched)"` suffix
- the in-app updater repo is repointed at this repo's releases as a commonMain code
  literal (`AppUpdaterRepository`) — the `-PnuvioGithubOwner`/`-PnuvioGithubRepo`
  gradle flags are tv-only and do not exist here

## REVISION semantics

`REVISION` is the patch-series revision (currently `1`). Patch 0002 carries the same
value as a gradle literal — bump both together when the series is rebased; CI also
reads `REVISION` for the release notes.

## Known upstream breakage at this tag

`composeApp/src/androidHostTest/kotlin/com/nuvio/app/core/ui/FloatingNavigationBarGestureTest.kt`
does **not compile** at `1.1.0-beta.6` (Float vs `Dp` / `JellyMotion` signature drift),
which fails the whole `androidHostTest` source set. CI removes that one file from the
clone before running the tests — a CI-only exclusion; the patch series never touches it.

## Upstream-drift hotspots

These files change actively upstream; expect `git am --3way` to need a rebase here as
upstream moves. When application fails in CI an issue is filed automatically — rebase
the series in this repo, bump `REVISION`, and re-dispatch. CI applies the series onto
release tags, so drift is expected and tolerated by design (the last good release stays
published and the installed old build keeps working).

- `StreamParser` / `StreamModels` — the behaviorHints skip-segments block
- `PlayerScreenRuntimeEffects` — the skip-segment fetch
- `StreamSearchSessions` — the store fill point
- `AppUpdaterRepository` — the updater repo literal
- `androidApp/build.gradle.kts` — the version block + ABI splits

The general rebase procedure is documented in [`patches/tv/README.md`](../tv/README.md).