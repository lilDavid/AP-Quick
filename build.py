#!/usr/bin/env python3

import json
import logging
import os
import shutil
import sys
import zipfile
from argparse import ArgumentParser
from pathlib import Path

WORLD_NAME = "quick"

BASE_PATH = Path(__file__).parent
WORLD_PATH = BASE_PATH / "src" / WORLD_NAME
BUILD_PATH = BASE_PATH / "build"


EXCLUDE = [
    "**/__pycache__",
    "**/__MACOSX",
    "**/.DS_STORE",
]


def clean_build_path(path: Path):
    assert path == BUILD_PATH or BUILD_PATH in path.parents, path
    try:
        shutil.rmtree(path)
    except FileNotFoundError:
        pass


def get_files():
    files: set[Path] = set()
    for path in WORLD_PATH.rglob("*"):
        files.add(path)
    for pattern in EXCLUDE:
        for path in WORLD_PATH.glob(pattern):
            if path.is_dir():
                files.difference_update(path.rglob("*"))
            try:
                files.remove(path)
            except KeyError:
                pass
    files.remove(WORLD_PATH / "archipelago.json")
    return files


def build_apworld():
    logger.info("Packaging APWorld")

    from worlds.Files import APWorldContainer

    with open(WORLD_PATH / "archipelago.json", "r", encoding="utf-8") as file:
        manifest: dict = json.load(file)
    zip_path = BUILD_PATH / f"{WORLD_NAME}.apworld"
    container = APWorldContainer(str(zip_path))
    container.game = manifest["game"]
    manifest.update(container.get_manifest())

    BUILD_PATH.mkdir(parents=True, exist_ok=True)
    zip_path = BUILD_PATH / f"{WORLD_NAME}.apworld"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as apworld:
        for path in get_files():
            relative_path = f"{WORLD_NAME}/{path.relative_to(WORLD_PATH)}"
            apworld.write(path, relative_path)
        apworld.writestr(f"{WORLD_NAME}/archipelago.json", json.dumps(manifest))


logger = logging.Logger(Path(__file__).name)
logger.addHandler(logging.StreamHandler())

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-p", "--path", default=None, help="Path to your Archipelago source code")
    parser.add_argument("-q", "--quiet", action="store_true", help="Print less information")
    args = parser.parse_args()

    ap_path = args.path or os.getenv("AP_SOURCE_PATH") or os.getenv("AP_PATH") or os.getcwd()
    sys.path.append(ap_path)

    logging.basicConfig()
    logging.root.setLevel(logging.CRITICAL)

    if args.quiet:
        logger.setLevel(logging.WARNING)
    else:
        logger.setLevel(logging.INFO)

    clean_build_path(BUILD_PATH)
    build_apworld()
