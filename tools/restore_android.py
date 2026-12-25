#!/usr/bin/env python3
"""Restore the Android 2.20.1 release assets. Python 3.9+, no dependencies."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools" / "android-2.20.1-assets.json"
URL = "https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/download/v2.20.1/"


def digest(stream, output=None):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(block)
        if output is not None:
            output.write(block)
    return h.hexdigest()


def destination(name):
    parts = PurePosixPath(name).parts
    if not parts or parts[0] == "/" or ".." in parts or "\\" in name or ":" in name:
        raise ValueError("Invalid member path: " + name)
    path = ROOT
    for element in parts:
        path = path / element
        if path.is_symlink() or path.resolve() != path:
            raise ValueError("Path redirection: " + name)
    return path


def matches(path, expected):
    if not path.exists():
        return False
    with path.open("rb") as stream:
        if digest(stream) != expected:
            raise FileExistsError(f"Preserving your modified file: {path}")
    return True


def install(stream, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staging = Path(temp) / "item"
        with staging.open("wb") as out:
            if digest(stream, out) != expected:
                raise ValueError(f"Bad member checksum: {target}")
        if not matches(target, expected):
            staging.rename(target)


def restore(asset, offline, workspace):
    filename, members = asset["file"], asset["members"]
    if Path(filename).name != filename or filename in ("", ".", ".."):
        raise ValueError(filename)
    missing = {name: sha for name, sha in members.items()
               if not matches(destination(name), sha)}
    if not missing:
        print("Ready:", filename)
        return
    if offline:
        archive = offline / filename
        with archive.open("rb") as stream:
            sha = digest(stream)
    else:
        print("Fetching", filename, flush=True)
        archive = workspace / filename
        with urlopen(URL + filename, timeout=120) as stream, archive.open("wb") as out:
            sha = digest(stream, out)
    if sha != asset["sha256"] or archive.stat().st_size != asset["size"]:
        raise ValueError("Bad download: " + filename)
    if filename == "fjord.pck":
        name, checksum = next(iter(members.items()))
        with archive.open("rb") as stream:
            install(stream, destination(name), checksum)
    else:
        with ZipFile(archive) as bundle:
            if sorted(bundle.namelist()) != sorted(members):
                raise ValueError("Unexpected archive contents: " + filename)
            for name, checksum in missing.items():
                with bundle.open(name) as stream:
                    install(stream, destination(name), checksum)
    if not offline:
        archive.unlink()
    print("Restored", filename, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--editor", action="store_true", help="also restore the Godot project media and item models")
    mode.add_argument("--all", action="store_true", help="include the Blender scenes of all 50 maps too")
    parser.add_argument("--from-dir", type=Path, help="use local release assets without network access")
    args = parser.parse_args()
    groups = {"runtime"}
    if args.editor or args.all:
        groups.add("editor")
    if args.all:
        groups.add("scenes")
    with tempfile.TemporaryDirectory() as workspace:
        for asset in json.loads(MANIFEST.read_text(encoding="utf-8")):
            if asset["group"] in groups:
                restore(asset, args.from_dir, Path(workspace))


if __name__ == "__main__":
    main()
