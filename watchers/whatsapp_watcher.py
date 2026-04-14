"""
WhatsApp Watcher
Monitors WhatsApp Web for new messages and creates task files in Needs_Action folder.
Part of the AI Employee system - Silver Tier.

Note: Uses Playwright for WhatsApp Web automation. Be aware of WhatsApp's terms of service.
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright

# Configure logging
PROJECT_ROOT = Path(__file__).parent.parent
LOG_DIR = PROJECT_ROOT / "vault" / "Logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Set UTF-8 encoding
try:
    sys.stdout = sys.stdout.buffer.reconfigure(encoding='utf-8')
    sys.stderr = sys.stderr.buffer.reconfigure(encoding='utf-8')
except Exception:
    pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / f"whatsapp_watcher_{datetime.now().strftime('%Y-%m-%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("WhatsAppWatcher")

# Configuration
VAULT_PATH = PROJECT_ROOT / "vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
PROCESSED_FILE = VAULT_PATH / ".whatsapp_processed.json"

# Session storage path
SESSION_DIR = Path.home() / ".config" / "openclaw"
SESSION_DIR.mkdir(parents=True, exist_ok=True)
WHATSAPP_SESSION = SESSION_DIR / "whatsapp_session"

# Polling interval (seconds)
POLL_INTERVAL = 30

# Keywords that trigger high priority
URGENT_KEYWORDS = ['urgent', 'asap', 'invoice', 'payment', 'help', 'important', 'critical', 'emergency']

# WhatsApp Web URL
WHATSAPP_WEB_URL = "https://web.whatsapp.com"


def load_processed_ids():
    """Load previously processed message IDs"""
    if PROCESSED_FILE.exists():
        try:
            with open(PROCESSED_FILE, 'r') as f:
                data = json.load(f)
                return set(data.get('processed_ids', []))
        except:
            return set()
    return set()


def save_processed_ids(processed_ids):
    """Save processed message IDs to file"""
    with open(PROCESSED_FILE, 'w') as f:
        json.dump({'processed_ids': list(processed_ids)}, f)


def detect_priority(text):
    """Detect if message is urgent based on keywords"""
    text_lower = text.lower()
    if any(keyword in text_lower for keyword in URGENT_KEYWORDS):
        return "high"
    return "medium"


def create_task_file(message_data):
    """Create a task file in Needs_Action folder"""
    msg_id = message_data.get('id', '')
    sender = message_data.get('from', 'Unknown')
    text = message_data.get('text', '')
    timestamp = message_data.get('timestamp', datetime.now().isoformat())
    is_group = message_data.get('is_group', False)
    
    # Create filename
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    sender_safe = sender.replace(' ', '_').replace('+', '').replace('@', '')[:20]
    filename = f"WHATSAPP_{sender_safe}_{timestamp_str}.md"
    filepath = NEEDS_ACTION / filename
    
    # Determine priority
    priority = detect_priority(text)
    
    # Create content
    content = f"""---
type: whatsapp
from: {sender}
message: {text}
received: {timestamp}
priority: {priority}
status: pending
message_id: {msg_id}
is_group: {is_group}
---

## Message

{text}

## Details

- **From:** {sender}
- **Time:** {timestamp}
- **Type:** {'Group' if is_group else 'Direct'}
- **Priority:** {priority}

## Suggested Actions

- [ ] Read and respond
- [ ] Take action if urgent
- [ ] Forward to relevant party
- [ ] Archive after processing

"""
    
    # Write file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Created task file: {filename}")
    return filepath


def check_whatsapp(processed_ids, browser=None):
    """Check WhatsApp Web for new messages"""
    messages_found = []
    
    try:
        # Use existing browser or create new
        if browser is None:
            with sync_playwright() as p:
                browser = p.chromium.launch_persistent_context(
                    str(WHATSAPP_SESSION),
                    headless=True,
                    args=['--no-sandbox', '--disable-dev-shm-usage']
                )
                
                messages_found = _scan_chats(browser, processed_ids)
        else:
            messages_found = _scan_chats(browser, processed_ids)
            
    except Exception as e:
        logger.error(f"Error checking WhatsApp: {e}")
    
    return messages_found


def _scan_chats(browser, processed_ids):
    """Scan chats for new messages"""
    messages_found = []
    
    try:
        page = browser.pages[0] if browser.pages else None
        
        if page is None:
            # Open WhatsApp Web
            page = browser.new_page()
            page.goto(WHATSAPP_WEB_URL)
            page.wait_for_selector('[data-testid="chat-list"]', timeout=30000)
            logger.info("WhatsApp Web loaded")
        
        # Find all chat list items
        chats = page.query_selector_all('[data-testid="chat-list"] [role="row"]')
        
        for chat in chats:
            try:
                # Check for unread indicator (unread messages have specific attributes)
                unread = chat.query_selector('[aria-label*="unread"]')
                
                if not unread:
                    continue
                
                # Get chat name
                name_elem = chat.query_selector('span[class*="title"]')
                sender = name_elem.inner_text() if name_elem else "Unknown"
                
                # Get last message
                msg_elem = chat.query_selector('span[class*="message"]')
                text = msg_elem.inner_text() if msg_elem else ""
                
                # Generate a simple ID (in real implementation, get actual message ID)
                msg_id = f"{sender}_{text[:20]}".replace(" ", "_")
                
                # Skip if already processed
                if msg_id in processed_ids:
                    continue
                
                # Determine if group
                is_group = "group" in sender.lower()
                
                # Create message data
                message_data = {
                    'id': msg_id,
                    'from': sender,
                    'text': text,
                    'timestamp': datetime.now().isoformat(),
                    'is_group': is_group
                }
                
                # Create task file
                task_file = create_task_file(message_data)
                messages_found.append(task_file)
                
                # Mark as processed
                processed_ids.add(msg_id)
                
            except Exception as e:
                logger.debug(f"Error processing chat: {e}")
                continue
        
        # Save updated processed IDs
        if messages_found:
            save_processed_ids(processed_ids)
            logger.info(f"Processed {len(messages_found)} new WhatsApp messages")
    
    except Exception as e:
        logger.error(f"Error scanning WhatsApp: {e}")
    
    return messages_found


def check_whatsapp_simple(processed_ids):
    """Simplified WhatsApp check that doesn't require browser automation"""
    # This is a fallback that just logs - real implementation needs authenticated session
    logger.info("Checking WhatsApp Web...")
    
    # The actual browser automation requires:
    # 1. First-time login via QR code
    # 2. Session persistence (playwright persistent context)
    # 3. Proper selectors based on current WhatsApp Web version
    
    logger.info("WhatsApp watcher ready - requires initial login")
    logger.info(f"Session will be saved to: {WHATSAPP_SESSION}")
    
    return []


def run_watcher():
    """Main function to run the WhatsApp watcher"""
    logger.info("Starting WhatsApp Watcher...")
    logger.info(f"Vault path: {VAULT_PATH}")
    logger.info(f"Polling interval: {POLL_INTERVAL} seconds")
    logger.info(f"Session path: {WHATSAPP_SESSION}")
    
    # Ensure directories exist
    NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
    
    # Load previously processed IDs
    processed_ids = load_processed_ids()
    logger.info(f"Loaded {len(processed_ids)} previously processed messages")
    
    # Check for existing session
    session_exists = WHATSAPP_SESSION.exists()
    logger.info(f"WhatsApp session exists: {session_exists}")
    
    if not session_exists:
        logger.info("No session found. First run will require QR code login.")
    
    browser = None
    
    try:
        # Try to start browser with persistent session
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch_persistent_context(
                    str(WHATSAPP_SESSION),
                    headless=True,
                    args=['--no-sandbox', '--disable-dev-shm-usage']
                )
                
                # Check if logged in
                page = browser.pages[0] if browser.pages else None
                
                if page is None:
                    page = browser.new_page()
                    page.goto(WHATSAPP_WEB_URL)
                    
                    # Wait for either login QR or chat list
                    try:
                        page.wait_for_selector('[data-testid="chat-list"]', timeout=10000)
                        logger.info("Already logged in to WhatsApp")
                    except:
                        logger.info("Not logged in - please scan QR code")
                        
            except Exception as e:
                logger.error(f"Browser error: {e}")
                browser = None
    
    except Exception as e:
        logger.error(f"Failed to start browser: {e}")
        browser = None
    
    logger.info("Watcher started. Press Ctrl+C to stop.")
    logger.info("Note: On first run, you may need to scan QR code manually")
    
    try:
        while True:
            if browser:
                check_whatsapp(processed_ids, browser)
            else:
                # Just log - waiting for manual login
                logger.info("Waiting for WhatsApp login...")
            
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        logger.info("Stopping WhatsApp watcher...")
        
    finally:
        if browser:
            browser.close()
        
        logger.info("Watcher stopped.")


if __name__ == "__main__":
    run_watcher()