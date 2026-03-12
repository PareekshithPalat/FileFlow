import os
import time
from pathlib import Path
from collections import defaultdict
from utils.config import load_config, get_category_for_extension

class FileAnalytics:
    def __init__(self):
        self.config = load_config()

    def get_storage_usage(self, folder_path):
        folder_path = Path(folder_path)
        stats = {
            "category_usage": defaultdict(int),
            "type_distribution": defaultdict(int),
            "older_than_90_days_count": 0,
            "total_size": 0
        }

        now = time.time()
        ninety_days_ago = now - (90 * 24 * 3600)

        for root, _, files in os.walk(folder_path):
            for filename in files:
                file_path = Path(root) / filename
                if file_path.is_file():
                    try:
                        file_stat = file_path.stat()
                        size = file_stat.st_size
                        ext = file_path.suffix
                        category = get_category_for_extension(ext)

                        stats["total_size"] += size
                        stats["category_usage"][category] += size
                        stats["type_distribution"][ext] += 1

                        if file_stat.st_mtime < ninety_days_ago:
                            stats["older_than_90_days_count"] += 1
                    except Exception:
                        continue

        return stats
