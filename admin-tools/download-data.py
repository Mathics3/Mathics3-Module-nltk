#!/usr/bin/env python3
"""
Load NLTK corpora and spaCy language models needed for Mathics3 builtin
functions (such as WordTranslation).
"""

import os
import stat
import subprocess
import sys
from pathlib import Path

import nltk

# TODO: consider using langid3 and pyenchant

# Package IDs -> expected corpus paths under NLTK_DATA
PACKAGES: list[tuple[str, str]] = [
    ("bcp47", "corpora/bcp47"),
    ("english_wordnet", "corpora/english_wordnet"),
    ("omw-1.4", "corpora/omw-1.4"),
]


def _strip_group_world_write(path: Path) -> None:
    """Clear group/world write bits on a directory and any existing subdirs."""
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)

    current_mode = stat.S_IMODE(path.stat().st_mode)
    private_mode = current_mode & ~(stat.S_IWGRP | stat.S_IWOTH)
    if private_mode != current_mode:
        os.chmod(path, private_mode)

    # Fix existing subdirectories (e.g., corpora/) that NLTK also checks.
    for root, dirs, _files in os.walk(path):
        for dirname in dirs:
            subdir = Path(root) / dirname
            sub_mode = stat.S_IMODE(subdir.stat().st_mode)
            sub_private = sub_mode & ~(stat.S_IWGRP | stat.S_IWOTH)
            if sub_private != sub_mode:
                os.chmod(subdir, sub_private)


def _resolve_spacy_model() -> str:
    """Mirror the Makefile's SPACY_DOWNLOAD / lang / WORDLIST_SIZE logic."""
    explicit = os.environ.get("SPACY_DOWNLOAD", "").strip()
    if explicit:
        return explicit

    lang = os.environ.get("lang", "en").strip() or "en"
    wordlist_size = os.environ.get("WORDLIST_SIZE", "sm").strip() or "sm"
    return f"{lang}_core_web_{wordlist_size}"


def _download_spacy_model(model_name: str) -> None:
    """Download the requested spaCy model if it is not already installed."""
    try:
        from spacy.util import is_package
    except ImportError as exc:
        print(
            f"Cannot download spaCy model '{model_name}': spacy is not installed ({exc}).",
            file=sys.stderr,
        )
        sys.exit(1)

    if is_package(model_name):
        return

    try:
        subprocess.run(
            [sys.executable, "-m", "spacy", "download", model_name],
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        print(
            f"Stopping after spaCy download failure for '{model_name}' (exit {exc.returncode}).",
            file=sys.stderr,
        )
        sys.exit(exc.returncode or 1)


def main() -> None:
    env_dir = os.environ.get("NLTK_DATA")
    data_dir = Path(env_dir).expanduser() if env_dir else Path.cwd() / ".nltk_data"
    data_dir_str = str(data_dir)

    _strip_group_world_write(data_dir)

    # Prepend so our target directory takes precedence over stale/system copies.
    if data_dir_str not in nltk.data.path:
        nltk.data.path.insert(0, data_dir_str)

    for package_id, resource_path in PACKAGES:
        try:
            nltk.data.find(resource_path)
            continue
        except LookupError:
            pass

        # Re-check existing subdirs (such as corpora) in case a prior step created them.
        _strip_group_world_write(data_dir)

        ok = nltk.download(package_id, download_dir=data_dir_str, quiet=False)
        if not ok:
            print(
                f"Stopping download loop after failure on '{package_id}'.",
                file=sys.stderr,
            )
            sys.exit(1)

        # Ensure newly unpacked subdirectories under data_dir are also private.
        _strip_group_world_write(data_dir)

    spacy_model = _resolve_spacy_model()
    _download_spacy_model(spacy_model)


if __name__ == "__main__":
    main()
