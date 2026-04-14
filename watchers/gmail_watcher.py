"""
Gmail Watcher
Monitors Gmail inbox for new unread emails and creates task files in Needs_Action folder.
Part of the AI Employee system - Silver Tier.
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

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
        logging.FileHandler(LOG_DIR / f"gmail_watcher_{datetime.now().strftime('%Y-%m-%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("GmailWatcher")

# Configuration
VAULT_PATH = PROJECT_ROOT / "vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
PROCESSED_FILE = VAULT_PATH / ".gmail_processed.json"

# Polling interval (seconds)
POLL_INTERVAL = 60


def load_credentials():
    """Load Gmail API credentials"""
    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(f"Credentials file not found: {CREDENTIALS_PATH}")
    
    return Credentials.from_authorized_user_info(
        json.loads(CREDENTIALS_PATH.read_text())
    )


def get_gmail_service(credentials):
    """Build and return Gmail API service"""
    return build('gmail', 'v1', credentials=credentials)


def load_processed_ids():
    """Load previously processed email IDs"""
    if PROCESSED_FILE.exists():
        try:
            with open(PROCESSED_FILE, 'r') as f:
                data = json.load(f)
                return set(data.get('processed_ids', []))
        except:
            return set()
    return set()


def save_processed_ids(processed_ids):
    """Save processed email IDs to file"""
    with open(PROCESSED_FILE, 'w') as f:
        json.dump({'processed_ids': list(processed_ids)}, f)


def get_headers(msg):
    """Extract headers from email message"""
    headers = {}
    if 'payload' in msg and 'headers' in msg['payload']:
        for header in msg['payload']['headers']:
            headers[header['name']] = header['value']
    return headers


def get_email_snippet(msg):
    """Extract email body snippet"""
    return msg.get('snippet', '')


def create_task_file(message, headers):
    """Create a task file in Needs_Action folder"""
    msg_id = message['id']
    sender = headers.get('From', 'Unknown')
    subject = headers.get('Subject', 'No Subject')
    date = headers.get('Date', datetime.now().isoformat())
    
    # Create filename
    filename = f"EMAIL_{msg_id}.md"
    filepath = NEEDS_ACTION / filename
    
    # Determine priority based on subject keywords
    priority = "medium"
    subject_lower = subject.lower()
    urgent_keywords = ['urgent', 'asap', 'important', 'critical', 'emergency']
    if any(keyword in subject_lower for keyword in urgent_keywords):
        priority = "high"
    
    # Create content
    content = f"""---
type: email
from: {sender}
subject: {subject}
received: {date}
priority: {priority}
status: pending
message_id: {msg_id}
---

## Email Content

{get_email_snippet(message)}

## Suggested Actions

- [ ] Read and analyze
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing

"""
    
    # Write file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Created task file: {filename}")
    return filepath


def check_for_new_emails(service, processed_ids):
    """Check for new unread emails"""
    try:
        # Get unread messages
        results = service.users().messages().list(
            userId='me',
            q='is:unread'
        ).execute()
        
        messages = results.get('messages', [])
        logger.info(f"Found {len(messages)} unread messages")
        
        new_tasks = []
        for msg in messages:
            msg_id = msg['id']
            
            # Skip if already processed
            if msg_id in processed_ids:
                continue
            
            # Get full message details
            full_msg = service.users().messages().get(
                userId='me',
                id=msg_id
            ).execute()
            
            # Extract headers
            headers = get_headers(full_msg)
            
            # Create task file
            task_file = create_task_file(full_msg, headers)
            new_tasks.append(task_file)
            
            # Mark as processed
            processed_ids.add(msg_id)
        
        # Save updated processed IDs
        if new_tasks:
            save_processed_ids(processed_ids)
            logger.info(f"Processed {len(new_tasks)} new emails")
        
        return new_tasks
        
    except Exception as e:
        logger.error(f"Error checking emails: {e}")
        return []


def run_watcher():
    """Main function to run the Gmail watcher"""
    logger.info("Starting Gmail Watcher...")
    logger.info(f"Vault path: {VAULT_PATH}")
    logger.info(f"Polling interval: {POLL_INTERVAL} seconds")
    
    # Ensure directories exist
    NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
    
    # Load credentials and build service
    try:
        creds = load_credentials()
        service = get_gmail_service(creds)
        logger.info("Gmail service connected successfully")
    except Exception as e:
        logger.error(f"Failed to connect to Gmail: {e}")
        return
    
    # Load previously processed IDs
    processed_ids = load_processed_ids()
    logger.info(f"Loaded {len(processed_ids)} previously processed emails")
    
    logger.info("Watcher started. Press Ctrl+C to stop.")
    
    try:
        while True:
            check_for_new_emails(service, processed_ids)
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        logger.info("Stopping Gmail watcher...")
        logger.info("Watcher stopped.")


if __name__ == "__main__":
    run_watcher()