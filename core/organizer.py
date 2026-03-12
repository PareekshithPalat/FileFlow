import os
import threading
import time
from pathlib import Path
from utils.config import load_config, get_category_for_extension
from utils.file_utils import move_file
from utils.logger import log_operation

class FileOrganizer:
    def __init__(self):
        self.config = load_config()
        self.is_cancelled = False
        self._lock = threading.Lock()
        self.history = []
        self.is_running = False

    def cancel(self):
        with self._lock:
            self.is_cancelled = True

    def reset_cancellation(self):
        with self._lock:
            self.is_cancelled = False

    def organize_folder(self, source_path=None, dest_path=None, dry_run=False, progress_callback=None):
        source_root = Path(source_path or self.config["source_folder"])
        dest_root = Path(dest_path or self.config["destination_folder"])
        
        results = []
        unique_target_dirs = set()
        current_batch_history = []
        
        if not source_root.exists():
            log_operation(f"Source path {source_root} does not exist.")
            return []

        self.reset_cancellation()
        self.is_running = True
        try:
            # Check cancellation during gathering
            files_to_process = []
            if progress_callback:
                progress_callback(0, -1) # -1 indicates scanning phase
            
            try:
                # Optimized scan using os.scandir and minimal Path object creation
                with os.scandir(source_root) as it:
                    for entry in it:
                        # Check cancellation frequently
                        if self.is_cancelled:
                            return results
                        if entry.is_file() and entry.name != "contents.txt":
                            files_to_process.append(entry.path) # Store strings for speed
            except Exception as e:
                log_operation(f"Error gathering files: {e}")
                return results
            
            total_files = len(files_to_process)
            if progress_callback:
                progress_callback(0, total_files)
            
            for i, f_path_str in enumerate(files_to_process):
                if self.is_cancelled:
                    log_operation(f"Organization cancelled at {i}/{total_files} files.")
                    break

                file_path = Path(f_path_str)
                category = get_category_for_extension(file_path.suffix)
                target_dir = dest_root / category
                target_path = target_dir / file_path.name

                try:
                    # Capture stats BEFORE moving the file so the data exists in history
                    stats = file_path.stat()
                    
                    msg, final_path = move_file(file_path, target_path, dry_run=dry_run)
                    results.append(msg)
                    
                    if not dry_run:
                        current_batch_history.append({
                            "old_path": str(file_path),
                            "new_path": str(final_path),
                            "size": stats.st_size,
                            "timestamp": time.time()
                        })
                        unique_target_dirs.add(target_dir)
                except Exception as e:
                    results.append(f"Error moving {file_path.name}: {e}")

                if progress_callback:
                    # Throttle callbacks slightly if needed, but progress_callback already handled at UI level
                    progress_callback(i + 1, total_files)
        finally:
            self.is_running = False
        
        if current_batch_history:
            self.history.append(current_batch_history)
            if len(self.history) > 10:
                self.history.pop(0)

        if not dry_run and unique_target_dirs:
            for target_dir in unique_target_dirs:
                self.update_contents_txt(target_dir)

        return results

    def update_contents_txt(self, folder_path):
        folder_path = Path(folder_path)
        contents_file = folder_path / "contents.txt"
        
        try:
            files = sorted([f.name for f in folder_path.iterdir() if f.is_file() and f.name != "contents.txt"])
            folder_path.mkdir(parents=True, exist_ok=True)
            with open(contents_file, "w", encoding="utf-8") as f:
                f.write("\n".join(files))
        except Exception as e:
            log_operation(f"Error updating contents.txt in {folder_path}: {e}")

    def undo_last_operation(self):
        if not self.history:
            return "No operations to undo."
        
        last_batch = self.history.pop()
        undos = 0
        for entry in reversed(last_batch):
            try:
                old_path = entry["old_path"]
                new_path = entry["new_path"]
                if Path(new_path).exists():
                    Path(old_path).parent.mkdir(parents=True, exist_ok=True)
                    os.replace(new_path, old_path)
                    undos += 1
            except Exception as e:
                log_operation(f"Error undoing {new_path}: {e}")
        
        return f"Undid {undos} file moves."
