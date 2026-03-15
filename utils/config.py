import copy
import json
import os
import threading
from pathlib import Path


CONFIG_DIR = Path.home() / ".fileflow"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "source_folder": str(Path.home() / "Downloads"),
    "destination_folder": str(Path.home() / "Documents" / "FileFlow"),
    "auto_mode": False,
    "ai_provider": "claude",
    "ai_api_key": "",
    "openai_api_key": "",
    "ollama_base_url": "http://localhost:11434",
    "theme": "dark",
    "categories": {
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
        "Documents": [".pdf", ".docx", ".doc", ".txt", ".rtf", ".odt", ".xlsx", ".csv", ".pptx"],
        "Videos": [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".flv"],
        "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
        "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
        "Executables": [".exe", ".msi", ".bat", ".sh"],
        "Code": [".py", ".js", ".html", ".css", ".cpp", ".c", ".java", ".go", ".rs", ".ts"],
        "Others": [],
    },
}

_CONFIG_CACHE = None
_CONFIG_LOCK = threading.Lock()


def clone_default_config():
    return copy.deepcopy(DEFAULT_CONFIG)


def merge_with_defaults(config):
    merged = clone_default_config()
    for key, value in config.items():
        if key == "categories" and isinstance(value, dict):
            merged["categories"].update(value)
        else:
            merged[key] = value
    return merged


def load_config():
    global _CONFIG_CACHE
    with _CONFIG_LOCK:
        if _CONFIG_CACHE is not None:
            return copy.deepcopy(_CONFIG_CACHE)

        if not CONFIG_FILE.exists():
            default_config = clone_default_config()
            save_config_no_lock(default_config)
            _CONFIG_CACHE = default_config
            return copy.deepcopy(_CONFIG_CACHE)

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as file_handle:
                content = file_handle.read().strip()
                if not content:
                    raise ValueError("Empty config file")
                data = json.loads(content)
            _CONFIG_CACHE = merge_with_defaults(data)
        except Exception:
            _CONFIG_CACHE = clone_default_config()

        return copy.deepcopy(_CONFIG_CACHE)


def save_config(config):
    global _CONFIG_CACHE
    with _CONFIG_LOCK:
        merged_config = merge_with_defaults(config)
        _CONFIG_CACHE = merged_config
        save_config_no_lock(merged_config)


def save_config_no_lock(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    temp_file = CONFIG_FILE.with_suffix(".tmp")
    try:
        with open(temp_file, "w", encoding="utf-8") as file_handle:
            json.dump(config, file_handle, indent=4)
        os.replace(temp_file, CONFIG_FILE)
    except Exception as error:
        print(f"Error saving config: {error}")


def get_category_for_extension(extension):
    config = load_config()
    extension = extension.lower()
    for category, extensions in config["categories"].items():
        if extension in extensions:
            return category
    return "Others"
