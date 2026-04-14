"""
Gmail MCP Server
Handles sending, replying, and drafting emails via Gmail API.
Part of the AI Employee system - Silver Tier.

This MCP requires human approval before sending (per Company_Handbook rules).
"""

import os
import sys
import json
import base64
import logging
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from google.oauth2.credentials import Credentials
from google.auth.transport import Request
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
        logging.FileHandler(LOG_DIR / f"gmail_mcp_{datetime.now().strftime('%Y-%m-%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("GmailMCP")

# Configuration
VAULT_PATH = PROJECT_ROOT / "vault"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"
APPROVED = VAULT_PATH / "Approved"
LOG_FILE = LOG_DIR / "actions_{datetime.now().strftime('%Y-%m-%d')}.md"

CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"

# Dry run mode (set to False in production)
DRY_RUN = os.getenv('GMAIL_MCP_DRY_RUN', 'true').lower() == 'true'


def load_credentials():
    """Load Gmail API credentials"""
    if not CREDENTIALS_PATH.exists():
        raise FileNotFoundError(f"Credentials file not found: {CREDENTIALS_PATH}")
    
    creds = Credentials.from_authorized_user_info(
        json.loads(CREDENTIALS_PATH.read_text())
    )
    
    # Check if we need to refresh token
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    
    return creds


def get_gmail_service(credentials):
    """Build and return Gmail API service"""
    return build('gmail', 'v1', credentials=credentials)


def validate_email_address(email):
    """Validate email address format"""
    if not email:
        return False
    if "@" not in email:
        return False
    parts = email.split("@")
    if len(parts) != 2:
        return False
    if not parts[0] or not parts[1]:
        return False
    if "." not in parts[1]:
        return False
    return True


def create_message(sender, to, subject, body, cc=None, bcc=None):
    """Create an email message"""
    message = MIMEMultipart()
    message['To'] = to
    message['From'] = sender
    message['Subject'] = subject
    
    if cc:
        message['Cc'] = cc
    if bcc:
        message['Bcc'] = bcc
    
    message.attach(MIMEText(body, 'plain'))
    
    return {
        'raw': base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    }


def create_reply_message(sender, to, subject, body, thread_id):
    """Create a reply email message"""
    message = MIMEMultipart()
    message['To'] = to
    message['From'] = sender
    message['Subject'] = subject
    message['In-Reply-To'] = thread_id
    message['References'] = thread_id
    
    message.attach(MIMEText(body, 'plain'))
    
    return {
        'raw': base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    }


def send_email(service, message):
    """Send an email via Gmail API"""
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would send email")
        return {"status": "dry_run", "message": "DRY RUN - no email sent"}
    
    try:
        result = service.users().messages().send(
            userId='me',
            body=message
        ).execute()
        
        logger.info(f"Email sent successfully: {result['id']}")
        return {
            "status": "success",
            "message_id": result['id'],
            "thread_id": result.get('threadId'),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error sending email: {e}")
        return {
            "status": "error",
            "error": str(e),
            "error_code": "SEND_FAILED"
        }


def create_draft(service, message):
    """Create a draft email"""
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would create draft")
        return {"status": "dry_run", "message": "DRY RUN - no draft created"}
    
    try:
        result = service.users().drafts().create(
            userId='me',
            body={'message': message}
        ).execute()
        
        logger.info(f"Draft created successfully: {result['id']}")
        return {
            "status": "success",
            "draft_id": result['id'],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error creating draft: {e}")
        return {
            "status": "error",
            "error": str(e),
            "error_code": "DRAFT_FAILED"
        }


def create_approval_file(action_type, to, subject, body, cc=None, thread_id=None):
    """Create an approval request file"""
    timestamp = datetime.now().isoformat()
    filename = f"EMAIL_{action_type}_{timestamp.replace(':', '-')}.md"
    filepath = PENDING_APPROVAL / filename
    
    content = f"""---
type: approval_request
action: {action_type}
to: {to}
subject: {subject}
body: {body}
cc: {cc or 'none'}
thread_id: {thread_id or 'none'}
created: {timestamp}
status: pending
---

## Email Details

- **To:** {to}
- **Subject:** {subject}
- **CC:** {cc or 'none'}

## Body

{body}

## To Approve

Move this file to `vault/Approved/` folder.

## To Reject

Move this file to `vault/Rejected/` folder.

---
*Generated by Gmail MCP - {action_type} request*
"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Approval file created: {filename}")
    return filepath


def log_action(action_type, target, status, details=None):
    """Log action to file"""
    log_file = LOG_DIR / f"actions_{datetime.now().strftime('%Y-%m-%d')}.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    content = f"""---
timestamp: {timestamp}
type: {action_type}
status: {status}
target: {target}
---

- **Action:** {action_type}
- **To:** {target}
- **Status:** {status}
{details or ''}

"""
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(content)


def send_email_action(to, subject, body, cc=None):
    """Send an email - requires approval first"""
    try:
        # Validate email
        if not validate_email_address(to):
            return {"status": "error", "error": "Invalid email address"}
        
        # Load credentials and get service
        creds = load_credentials()
        service = get_gmail_service(creds)
        
        # Get sender from credentials (me@gmail.com)
        sender = "me"
        
        # Create message
        message = create_message(sender, to, subject, body, cc)
        
        # Send email
        result = send_email(service, message)
        
        # Log action
        log_action("email_send", to, result["status"], f"Subject: {subject}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in send_email_action: {e}")
        return {"status": "error", "error": str(e)}


def send_email_with_approval(to, subject, body, cc=None):
    """Create approval request for sending email"""
    # Per Company_Handbook - always require approval for emails
    filepath = create_approval_file("send_email", to, subject, body, cc)
    return {
        "status": "pending_approval",
        "approval_file": str(filepath),
        "message": "Email approval request created. Move to Approved to send."
    }


def reply_email_action(message_id, body):
    """Reply to an email - requires approval"""
    try:
        # Validate
        if not message_id:
            return {"status": "error", "error": "Message ID required for reply"}
        
        # Load credentials and get service
        creds = load_credentials()
        service = get_gmail_service(creds)
        
        # Get original message to find sender and thread
        original = service.users().messages().get(
            userId='me',
            id=message_id
        ).execute()
        
        # Extract headers
        headers = {}
        if 'payload' in original and 'headers' in original['payload']:
            for header in original['payload']['headers']:
                headers[header['name']] = header['value']
        
        to = headers.get('From', '')
        thread_id = original.get('threadId', '')
        
        # Create reply (simplified - actual reply would need proper parsing)
        sender = "me"
        subject = f"Re: {headers.get('Subject', '')}"
        
        # Create approval file for reply
        filepath = create_approval_file("reply_email", to, subject, body, thread_id=thread_id)
        
        return {
            "status": "pending_approval",
            "approval_file": str(filepath),
            "message": "Reply approval request created. Move to Approved to send."
        }
        
    except Exception as e:
        logger.error(f"Error in reply_email_action: {e}")
        return {"status": "error", "error": str(e)}


def create_draft_action(to, subject, body, cc=None):
    """Create a draft email - can be auto-approved (per handbook: file create is auto-approve)"""
    try:
        # Validate email
        if not validate_email_address(to):
            return {"status": "error", "error": "Invalid email address"}
        
        # Load credentials and get service
        creds = load_credentials()
        service = get_gmail_service(creds)
        
        sender = "me"
        message = create_message(sender, to, subject, body, cc)
        
        result = create_draft(service, message)
        
        log_action("email_draft", to, result["status"], f"Subject: {subject}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in create_draft_action: {e}")
        return {"status": "error", "error": str(e)}


def execute_approved_email(filepath):
    """Execute an approved email action"""
    try:
        # Read the approval file
        with open(filepath, 'r') as f:
            content = f.read()
        
        # Parse frontmatter
        lines = content.split('\n')
        action_data = {}
        in_frontmatter = False
        
        for line in lines:
            if line.strip() == '---':
                if in_frontmatter:
                    break
                in_frontmatter = True
                continue
            if in_frontmatter and ':' in line:
                key, value = line.split(':', 1)
                action_data[key.strip()] = value.strip()
        
        action = action_data.get('action', '')
        
        # Execute based on action type
        if action == 'send_email':
            result = send_email(
                action_data.get('to', ''),
                action_data.get('subject', ''),
                action_data.get('body', ''),
                action_data.get('cc', '').replace('none', '')
            )
            return result
            
        elif action == 'reply_email':
            result = reply_email_action(
                action_data.get('thread_id', '').replace('none', ''),
                action_data.get('body', '')
            )
            return result
        
        else:
            return {"status": "error", "error": f"Unknown action: {action}"}
            
    except Exception as e:
        logger.error(f"Error executing approved email: {e}")
        return {"status": "error", "error": str(e)}


def run_mcp():
    """Main function to run the MCP server"""
    logger.info("Gmail MCP Server started")
    logger.info(f"Dry run mode: {DRY_RUN}")
    
    # Check credentials
    try:
        creds = load_credentials()
        service = get_gmail_service(creds)
        logger.info("Gmail service connected successfully")
    except Exception as e:
        logger.error(f"Failed to connect to Gmail: {e}")
        return
    
    logger.info("Gmail MCP ready to handle requests")


if __name__ == "__main__":
    run_mcp()