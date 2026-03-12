import os
from pathlib import Path
from collections import defaultdict
from utils.file_utils import get_file_hash
from utils.logger import log_operation

class DuplicateDetector:
    def __init__(self):
        pass

    def find_duplicates(self, folder_path):
        folder_path = Path(folder_path)
        if not folder_path.exists():
            return {}

        hashes = defaultdict(list)
        for root, _, files in os.walk(folder_path):
            for filename in files:
                file_path = Path(root) / filename
                if file_path.is_file():
                    try:
                        file_hash = get_file_hash(file_path)
                        hashes[file_hash].append(file_path)
                    except Exception as e:
                        log_operation(f"Error hashing {file_path}: {e}")

        duplicates = {h: paths for h, paths in hashes.items() if len(paths) > 1}
        return duplicates

    def remove_duplicates(self, duplicate_groups, keep_first=True):
        removed_count = 0
        for _, paths in duplicate_groups.items():
            to_remove = paths[1:] if keep_first else paths[:-1]
            for path in to_remove:
                try:
                    os.remove(path)
                    removed_count += 1
                    log_operation(f"Removed duplicate: {path}")
                except Exception as e:
                    log_operation(f"Error removing {path}: {e}")
        return removed_count
