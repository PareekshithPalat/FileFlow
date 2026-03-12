import logging
import os
from pathlib import Path

LOG_DIR = Path.home() / ".fileflow" / "logs"
LOG_FILE = LOG_DIR / "fileflow.log"

def setup_logger():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger("FileFlow")
    logger.setLevel(logging.INFO)
    
    if not logger.handlers:
        fh = logging.FileHandler(LOG_FILE)
        fh.setLevel(logging.INFO)
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        fh.setFormatter(formatter)
        
        logger.addHandler(fh)
    
    return logger

logger = setup_logger()
function_log = []

def log_operation(message):
    logger.info(message)
    function_log.append(message)
    if len(function_log) > 100:
        function_log.pop(0)

def get_recent_logs(n=10):
    return function_log[-n:]
