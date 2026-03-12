import sys
import os
from app import FileFlowApp

def main():
    # Ensure the config directory exists
    from utils.config import CONFIG_DIR
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    
    app = FileFlowApp()
    app.run()

if __name__ == "__main__":
    main()
