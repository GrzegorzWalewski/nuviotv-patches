# Patches

One directory per build target. Each target's directory carries that target's
quilt-style git patch series (applied in lexical order with `git am --3way` onto a
depth-1 clone of the upstream repo at the release tag) plus a `REVISION` file.

| Directory  | Upstream                                           | Tag basis                                                  | Series                                                                    | REVISION |
| ---------- | -------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------- | -------- |
| `tv/`      | https://github.com/NuvioMedia/NuvioTV.git          | latest non-draft upstream release, or the dispatched tag  | `0001-addon-skip-segments.patch`, `0002-build-identity.patch`            | `2`      |
| `mobile/`  | https://github.com/NuvioMedia/NuvioMobile.git      | same                                                       | lands next: `0001-addon-skip-segments.patch` + `0002-build-identity.patch` | `1`      |
| `desktop/` | https://github.com/NuvioMedia/NuvioDesktop.git    | same                                                       | lands next: `0001-addon-skip-segments.patch` + `0002-build-identity.patch` | `1`      |

## REVISION

`REVISION` = the patch revision of that target's series:

- **Android targets (`tv`, `mobile`):** the patched build stamps
  `versionCode = upstream versionCode x 100 + REVISION` (the stamping is patch
  `0002`'s job, so `REVISION` bumps with every patch-series change).
- **`desktop`:** the Windows MSI has no Android `versionCode`; `REVISION` only
  tracks the series itself — bump it whenever a patch changes.

Per-target drift notes live in `patches/<target>/README.md`. `patches/tv/README.md`
exists; the `mobile/` and `desktop/` ones land together with their patch series.

Credential, keystore and release policies are target-independent — see the root
[`README.md`](../README.md).