"""
AI Employee - Filesystem Watcher (Polling Mode)
Monitors the Needs_Action folder for new files and triggers the AI to process them.
Uses polling instead of events for better WSL/Windows compatibility.
"""

import time
import logging
import json
import sys
from pathlib import Path
from datetime import datetime

# Configure logging
PROJECT_ROOT = Path(__file__).parent.parent
LOG_DIR = PROJECT_ROOT / "vault" / "Logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Set UTF-8 encoding for Windows
try:
    sys.stdout = sys.stdout.buffer.reconfigure(encoding='utf-8')
    sys.stderr = sys.stderr.buffer.reconfigure(encoding='utf-8')
except Exception:
    pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / f"watcher_{datetime.now().strftime('%Y-%m-%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("FilesystemWatcher")

# Configuration
VAULT_PATH = PROJECT_ROOT / "vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
TRIGGER_FILE = VAULT_PATH / ".trigger"

# Track processed files - save in vault folder
PROCESSED_FILE = VAULT_PATH / ".processed_files.json"

# Polling interval
POLL_INTERVAL = 2  # seconds


def load_processed_files():
    if PROCESSED_FILE.exists():
        try:
            with open(PROCESSED_FILE, 'r') as f:
                return set(json.load(f))
        except:
            return set()
    return set()


def save_processed_files(files):
    with open(PROCESSED_FILE, 'w') as f:
        json.dump(list(files), f)


def create_trigger(filepath):
    """Create a trigger file for the AI to pick up"""
    trigger_data = {
        "timestamp": datetime.now().isoformat(),
        "file": filepath.name,
        "action": "process"
    }
    with open(TRIGGER_FILE, 'w') as f:
        json.dump(trigger_data, f, indent=2)
    logger.info(f"Trigger created for: {filepath.name}")


def log_event(filepath):
    """Log the event to the logs folder"""
    log_file = LOG_DIR / f"events_{datetime.now().strftime('%Y-%m-%d')}.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    content = f"""---
timestamp: {timestamp}
type: file_drop
file: {filepath.name}
status: detected
---

New file detected in Needs_Action: {filepath.name}
"""
    
    with open(log_file, 'a') as f:
        f.write(content)


def check_for_new_files(processed_files):
    """Check Needs_Action folder for new files"""
    if not NEEDS_ACTION.exists():
        logger.warning(f"Needs_Action folder does not exist: {NEEDS_ACTION}")
        return
    
    current_files = list(NEEDS_ACTION.glob("*.md"))
    
    for filepath in current_files:
        # Skip hidden files
        if filepath.name.startswith('.'):
            continue
        
        # Skip already processed files
        if filepath.name in processed_files:
            continue
        
        logger.info(f"New file detected: {filepath.name}")
        
        # Add to processed
        processed_files.add(filepath.name)
        save_processed_files(processed_files)
        
        # Create trigger
        create_trigger(filepath)
        
        # Log event
        log_event(filepath)


def run_watcher():
    """Run the filesystem watcher using polling"""
    logger.info("Starting Filesystem Watcher (Polling Mode)...")
    logger.info(f"Watching: {NEEDS_ACTION}")
    logger.info(f"Poll interval: {POLL_INTERVAL} seconds")
    
    # Ensure directories exist
    NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
    
    # Load previously processed files
    processed_files = load_processed_files()
    logger.info(f"Loaded {len(processed_files)} previously processed files")
    
    logger.info("Watcher started. Press Ctrl+C to stop.")
    
    try:
        while True:
            check_for_new_files(processed_files)
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        logger.info("Stopping watcher...")
        logger.info("Watcher stopped.")


if __name__ == "__main__":
    run_watcher()