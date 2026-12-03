import hashlib
import os

from .errors import EvidenceFileError

CHUNK_SIZE = 65536


def sha256_file(path):
    if os.path.isdir(path):
        raise EvidenceFileError(f"{path} is a folder, not a file")
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
                digest.update(chunk)
    except FileNotFoundError:
        raise EvidenceFileError(f"Evidence file not found: {path}")
    except PermissionError:
        raise EvidenceFileError(f"Permission denied while reading: {path}")
    return digest.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
