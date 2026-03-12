import json
import re
import os
import shutil
from pathlib import Path

def parse_ai_command(response_text):
    """
    Attempts to extract a JSON command from the AI's text response.
    Expected format: {"action": "move", "filter": ".pdf", "destination": "Documents"}
    """
    try:
        # Search for first '{' and last '}'
        start = response_text.find('{')
        end = response_text.rfind('}')
        if start != -1 and end != -1 and end > start:
            json_str = response_text[start:end+1]
            return json.loads(json_str)
    except Exception:
        pass
    return None

def execute_ai_command(command, app):
    """
    Executes the parsed command.
    """
    action = command.get("action")
    if action == "move":
        return handle_move(command, app)
    elif action == "search":
        return handle_search(command, app)
    elif action == "create_folder":
        return handle_create_folder(command, app)
    return f"Unknown action: {action}"

def handle_move(command, app):
    ext_filter = command.get("filter", "")
    destination = command.get("destination", "Organized")
    source_folder = app.config.get("source_folder")
    
    if not source_folder or not os.path.exists(source_folder):
        return "Source folder not configured or missing."
        
    dest_path = Path(app.config.get("destination_folder", source_folder)) / destination
    dest_path.mkdir(parents=True, exist_ok=True)
    
    count = 0
    pattern = f"*{ext_filter}" if ext_filter.startswith(".") else f"*{ext_filter}*"
    
    for file_path in Path(source_folder).glob(pattern):
        if file_path.is_file():
            try:
                shutil.move(str(file_path), str(dest_path / file_path.name))
                count += 1
            except Exception:
                continue
    
    return f"Successfully moved {count} files to '{destination}'."

def handle_search(command, app):
    query = command.get("query", "").lower()
    if not query:
        return "Search query empty."
        
    source = app.config.get("source_folder")
    dest = app.config.get("destination_folder")
    results = []
    
    for folder in [source, dest]:
        if folder and os.path.exists(folder):
            for path in Path(folder).rglob(f"*{query}*"):
                if path.is_file():
                    results.append(str(path))
    
    if not results:
        return f"No files found matching '{query}'."
    
    limit = 5
    response = f"Found {len(results)} matches:\n"
    response += "\n".join(results[:limit])
    if len(results) > limit:
        response += f"\n...and {len(results) - limit} more."
    return response

def handle_create_folder(command, app):
    folder_name = command.get("name")
    if not folder_name:
        return "Folder name missing."
        
    base = app.config.get("destination_folder") or app.config.get("source_folder")
    if not base:
        return "Base folder not configured."
        
    new_path = Path(base) / folder_name
    try:
        new_path.mkdir(parents=True, exist_ok=True)
        return f"Created folder: {new_path}"
    except Exception as e:
        return f"Failed to create folder: {e}"
