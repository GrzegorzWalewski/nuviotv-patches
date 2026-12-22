# Patch series

`git format-patch` mails, applied **in lexical order** with `git am --3way` on top of an
upstream NuvioTV release tag. `REVISION` holds the current patch revision, which CI stamps
into `versionCode` as `upstream versionCode x 100 + revision`.

## 0001-addon-skip-segments.patch — read skip segments from the addon stream behaviorHints

Stremio addons can attach skip segments to stream rows (`behaviorHints.skipSegments` as
`{type,start,end}` in seconds); the patched player prefers them over IntroDB lookups.
11 files, +338/-4:

- `data/repository/AddonSkipSegmentStore.kt` (**new**) — in-memory `@Singleton` store
  keyed by video id, filled right after the DTO mapping (first row carrying segments
  wins), plus `AddonSkipSegmentStoreTest.kt` (**new**, `app/src/test`) covering the
  store/lookup roundtrip, videoId-over-contentId precedence, defensive drops and the
  Moshi parse of `behaviorHints.skipSegments`
- `data/remote/dto/StreamResponseDto.kt` — `SkipSegmentDto` + `BehaviorHintsDto.skipSegments`
- `data/repository/StreamRepositoryImpl.kt` — the fill hook in the addon stream pipeline
- `ui/screens/player/PlayerRuntimeControllerObservers.kt` — internal player read hook
  (`fetchSkipIntervals`), with the `skipIntroFetchedKey` handling mirrored so the
  observer does not refetch
- `core/player/ExternalPlaybackTracker.kt` — external player read hook
  (`resolveSkipSegmentsJson`, behind the settings gate, same `{type,start,end}` JSON)
- `data/local/StreamLinkCacheDataStore.kt` — `skipSegments` persisted into the cached
  link blob (`save` gains `skipSegments`, `CachedStreamLink` carries them back)
- `ui/screens/stream/StreamScreenViewModel.kt` — refill from the link cache in the
  reuse-last-link restore branch
- plus small glue: `PlayerRuntimeController.kt`, `PlayerRuntimeControllerStreams.kt`,
  `PlayerViewModel.kt`

## 0002-build-identity.patch — build identity for a patched distribution

`app/build.gradle.kts` only, +10/-3:

- `versionCode` becomes overridable via the `patchVersionCode` gradle property (fallback
  `108800` = upstream `1088` x 100 + rev 0), so CI can raise it above upstream without
  touching `versionName`
- `GITHUB_OWNER`/`GITHUB_REPO` build config reads `-PnuvioGithubOwner`/`-PnuvioGithubRepo`
  (defaults `NuvioMedia`/`NuvioTV`), pointing the in-app updater at this repo's releases
- `applicationIdSuffix ".tvp"` on the **FULL** flavor only — the patched full build's
  application id becomes `com.nuvio.tv.tvp` (upstream full flavor `com.nuvio.tv` +
  `.tvp`), while `com.nuvo.app` (playstore) stays untouched so the patched build
  installs **beside** the official app

## Upstream-drift hotspots

These files change actively upstream; expect `git am --3way` to need a rebase here as
upstream moves. When application fails in CI an issue is filed automatically — rebase
the series in this repo, bump `REVISION`, and re-dispatch. Series basis: tag `1.2.0-beta.9`
(HEAD `7a344a8fba3ab136e3afb1d7795bf1bfbf189de7`); CI applies them onto release tags, so drift is
expected and tolerated by design (the last good release stays published and the
installed old build keeps working).

- `PlayerRuntimeControllerObservers.kt`
- `ExternalPlaybackTracker.kt`
- `StreamRepositoryImpl.kt`
- `StreamResponseDto.kt`
- `StreamScreenViewModel.kt`
- `StreamLinkCacheDataStore.kt`
- `app/build.gradle.kts`