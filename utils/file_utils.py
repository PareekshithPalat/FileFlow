import hashlib
import os
import shutil
from pathlib import Path

def get_file_hash(file_path):
    """Calculate SHA-256 hash of a file."""
    hash_sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()

def ensure_unique_path(path):
    """If path exists, append a number until it doesn't."""
    if not path.exists():
        return path
    
    parent = path.parent
    stem = path.stem
    suffix = path.suffix
    counter = 1
    
    while True:
        new_path = parent / f"{stem}_{counter}{suffix}"
        if not new_path.exists():
            return new_path
        counter += 1

def move_file(src, dst, dry_run=False):
    """Move file from src to dst, handling duplicates by renaming. Returns (message, final_path)"""
    src = Path(src)
    dst = Path(dst)
    
    if dry_run:
        return f"[DRY RUN] Would move {src} to {dst}", dst
    
    dst.parent.mkdir(parents=True, exist_ok=True)
    final_dst = ensure_unique_path(dst)
    shutil.move(src, final_dst)
    return f"Moved {src} to {final_dst}", final_dst
