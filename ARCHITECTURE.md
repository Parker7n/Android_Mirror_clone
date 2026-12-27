# android-mirror
Builds an offline Gradle + Android SDK mirror and publishes it as the `android-mirror-latest` release.
Run: Actions tab > Build Android offline mirror > Run workflow (also runs Mondays).

| Folder / file | What it is |
|---|---|
| `.github/workflows/` | the steps: resolve, download, build, pack, publish |
| `mirror/` | throwaway Android app whose build fills the cache |
| `native/` | `clout_jni.cpp`; the workflow does not use it |

| To change | Look in |
|---|---|
| an extra library | `extra-libs.txt` |
| an essential library, or hold a version | `mirror/libs.versions.toml` (and `mirror/app/build.gradle.kts` to add one) |
| how "latest" is chosen | `mirror/resolve.py` |
| what goes in the release | `mirror/pack.py` |
| release name, schedule | `.github/workflows/build-mirror.yml` |

Flow: `resolve.py` -> Gradle build of `mirror/` -> `pack.py` -> release.

## Jungle
- `native/clout_jni.cpp` looks left over from the deleted llama/genai workflows.
