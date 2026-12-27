"""Fill in every "latest" version and tidy the extra-library list.
Writes gradle/libs.versions.toml and extras.txt / failed.txt next to this file."""
import json, os, re, subprocess, sys, time, tomllib, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
REPOS = ["https://dl.google.com/dl/android/maven2", "https://repo1.maven.org/maven2",
         "https://plugins.gradle.org/m2"]
PRERELEASE = re.compile(r"(?i)(alpha|beta|rc|dev|eap|snapshot|preview|[-.]m\d)")


def fetch(url):
    """Body of url, or None on 404. Retries anything else."""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise
        time.sleep(5 * (attempt + 1))


def newest(versions):
    stable = [v for v in versions if not PRERELEASE.search(v)]
    # some old libraries used dates as versions, which would always sort highest
    stable = [v for v in stable if not re.match(r"\d{8}", v)] or stable
    # on a tie (guava: -jre / -android) take the Android build
    return max(stable, key=lambda v: ([int(n) for n in re.findall(r"\d+", v)], "android" in v), default=None)


def latest(module):
    group, artifact = module.split(":")
    for repo in REPOS:
        xml = fetch(f"{repo}/{group.replace('.', '/')}/{artifact}/maven-metadata.xml")
        if xml:
            return newest(re.findall(r"<version>(.*?)</version>", xml))


def latest_platform():
    sdkmanager = os.environ["ANDROID_HOME"] + "/cmdline-tools/latest/bin/sdkmanager"
    listing = subprocess.run([sdkmanager, "--list"], capture_output=True, text=True, check=True).stdout
    return newest(re.findall(r"platforms;android-(\d+(?:\.\d+)?)\s", listing))


def resolve_catalog(text):
    catalog = tomllib.loads(text)
    modules = {}  # version key -> a module that carries that version
    for lib in catalog["libraries"].values():
        if "version" in lib:
            modules.setdefault(lib["version"]["ref"], lib["module"])
    for plugin in catalog["plugins"].values():
        modules[plugin["version"]["ref"]] = f"{plugin['id']}:{plugin['id']}.gradle.plugin"
    for key, value in catalog["versions"].items():
        if value != "latest":
            continue
        found = latest_platform() if key == "compileSdk" else latest(modules[key])
        if not found:
            sys.exit(f"::error::No stable version found for '{key}'")
        print(f"{key} = {found}")
        text = re.sub(rf'^{key} = "latest"', f'{key} = "{found}"', text, flags=re.M)
    return text


def parse_extras(*sources):
    """Entries separated by ", " (new lines and spaces work too). '#' starts a comment."""
    words = (w for s in sources for line in s.splitlines() for w in re.split(r"[,\s]+", line.split("#")[0]))
    return list(dict.fromkeys(w for w in words if w))


def resolve_extras(entries):
    good, bad = [], []
    for entry in entries:
        parts = entry.split(":")
        if len(parts) == 2 and all(parts):
            version = latest(entry)
            good.append(f"{entry}:{version}") if version else bad.append(entry)
        elif len(parts) == 3 and all(parts):
            good.append(entry)
        else:
            bad.append(entry)
    return good, bad


if __name__ == "__main__":
    out = HERE / "gradle"
    out.mkdir(exist_ok=True)
    (out / "libs.versions.toml").write_text(resolve_catalog((HERE / "libs.versions.toml").read_text()))
    saved = (HERE.parent / "extra-libs.txt").read_text()
    good, bad = resolve_extras(parse_extras(saved, os.environ.get("EXTRA_DEPS", "")))
    (HERE / "extras.txt").write_text("".join(f"{e}\n" for e in good))
    (HERE / "failed.txt").write_text("".join(f"{e}\n" for e in bad))
    for entry in bad:
        print(f"::warning::Skipped extra library (not found or bad format): {entry}")
    gradle = json.loads(fetch("https://services.gradle.org/versions/current"))["version"]
    with open(os.environ["GITHUB_ENV"], "a") as env:
        sdk = tomllib.loads((out / "libs.versions.toml").read_text())["versions"]["compileSdk"]
        env.write(f"GRADLE_VERSION={gradle}\nSDK_PLATFORM={sdk}\n")
