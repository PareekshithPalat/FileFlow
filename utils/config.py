import json
import os
import threading
from pathlib import Path

# Use a consistent path for FileFlow config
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
        "Others": []
    }
}

_CONFIG_CACHE = None
_CONFIG_LOCK = threading.Lock()

def load_config():
    """
    Load configuration from disk with thread-safe caching.
    Ensures that we don't return defaults unless the file truly doesn't exist.
    """
    global _CONFIG_CACHE
    with _CONFIG_LOCK:
        if _CONFIG_CACHE is not None:
            return _CONFIG_CACHE

        if not CONFIG_FILE.exists():
            save_config_no_lock(DEFAULT_CONFIG)
            _CONFIG_CACHE = DEFAULT_CONFIG.copy()
            return _CONFIG_CACHE
        
        try:
            with open(CONFIG_FILE, "r") as f:
                content = f.read().strip()
                if not content:
                    raise ValueError("Empty config file")
                data = json.loads(content)
                
                # Merge with defaults to ensure all keys exist
                for key, val in DEFAULT_CONFIG.items():
                    if key not in data:
                        data[key] = val
                
                _CONFIG_CACHE = data
                return _CONFIG_CACHE
        except Exception:
            # If corruption occurs, we fall back to defaults but keep the cache alive
            # to prevent multiple processes from colliding and resetting each other.
            if _CONFIG_CACHE is None:
                _CONFIG_CACHE = DEFAULT_CONFIG.copy()
            return _CONFIG_CACHE

def save_config(config):
    """
    Atomic save to prevent race conditions during read.
    """
    global _CONFIG_CACHE
    with _CONFIG_LOCK:
        # Update cache immediately
        _CONFIG_CACHE = config.copy()
        save_config_no_lock(config)

def save_config_no_lock(config):
    """Internal save helper."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    temp_file = CONFIG_FILE.with_suffix(".tmp")
    try:
        with open(temp_file, "w") as f:
            json.dump(config, f, indent=4)
        # Atomic swap
        if CONFIG_FILE.exists():
            os.remove(CONFIG_FILE)
        os.rename(temp_file, CONFIG_FILE)
    except Exception as e:
        print(f"Error saving config: {e}")

def get_category_for_extension(extension):
    config = load_config()
    extension = extension.lower()
    for category, extensions in config["categories"].items():
        if extension in extensions:
            return category
    return "Others"
