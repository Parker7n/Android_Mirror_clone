"""Pack the Gradle cache and SDK pieces into split archives plus manifest.json in out/."""
import datetime, hashlib, json, os, shutil, subprocess, tomllib
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
STAGE, OUT = ROOT / "stage", ROOT / "out"
SDK = Path(os.environ["ANDROID_HOME"])
build_tools = (HERE / "build-tools.txt").read_text().strip()
platform = os.environ["SDK_PLATFORM"]

OUT.mkdir()
cache = STAGE / "gradle-home/caches/modules-2"
shutil.copytree(ROOT / "ghome/caches/modules-2", cache, ignore=shutil.ignore_patterns("*.lock"))
for part in (f"platforms/android-{platform}", f"build-tools/{build_tools}", "licenses"):
    shutil.copytree(SDK / part, STAGE / "android-sdk" / part, symlinks=True)

subprocess.run(
    f"set -o pipefail; tar -C '{STAGE}' -cf - . | gzip -1 | split -b 1900M -d -a 2 - '{OUT}/android-mirror.tar.gz.part-'",
    shell=True, executable="/bin/bash", check=True)

def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

versions = tomllib.loads((HERE / "gradle/libs.versions.toml").read_text())["versions"]
parts = sorted(p.name for p in OUT.iterdir())
manifest = {
    "modules": sorted(":".join(v.relative_to(cache / "files-2.1").parts)
                      for v in (cache / "files-2.1").glob("*/*/*")),
    "unpacked_mb": sum(f.lstat().st_size for f in STAGE.rglob("*") if f.is_file()) // 2**20,
    "parts": parts,
    "sha256": {p: sha256(OUT / p) for p in parts},
    "built": datetime.datetime.now(datetime.UTC).isoformat(),
    "gradle": os.environ["GRADLE_VERSION"],
    "agp": versions["agp"],
    "kotlin": versions["kotlin"],
    "compile_sdk": int(platform.split(".")[0]),
    "platform": platform,
    "build_tools": build_tools,
    "extra_deps": (HERE / "extras.txt").read_text().split(),
    "failed_extra_deps": (HERE / "failed.txt").read_text().split(),
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
shutil.copy(HERE / "gradle/libs.versions.toml", OUT)
print(f"parts: {parts}, modules: {len(manifest['modules'])}, unpacked MB: {manifest['unpacked_mb']}")
