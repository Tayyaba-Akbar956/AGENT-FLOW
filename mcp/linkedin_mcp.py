"""
LinkedIn MCP Server
Handles posting to LinkedIn, scheduling, and article creation.
Part of the AI Employee system - Silver Tier.

This MCP requires human approval before posting (per Company_Handbook rules).
Uses LinkedIn API via OAuth 2.0.
"""

import os
import sys
import json
import logging
import requests
from pathlib import Path
from datetime import datetime, timedelta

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
        logging.FileHandler(LOG_DIR / f"linkedin_mcp_{datetime.now().strftime('%Y-%m-%d')}.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("LinkedInMCP")

# Configuration
VAULT_PATH = PROJECT_ROOT / "vault"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"
APPROVED = VAULT_PATH / "Approved"
REJECTED = VAULT_PATH / "Rejected"
LOG_FILE = LOG_DIR / "actions_{datetime.now().strftime('%Y-%m-%d')}.md"

# LinkedIn config
LINKEDIN_CONFIG_PATH = PROJECT_ROOT / "linkedin_config.json"
LINKEDIN_TOKEN_PATH = PROJECT_ROOT / "linkedin_token.json"

# LinkedIn API endpoints
LINKEDIN_API_BASE = "https://api.linkedin.com/v2"
LINKEDIN_ME_ENDPOINT = f"{LINKEDIN_API_BASE}/me"
LINKEDIN_POSTS_ENDPOINT = f"{LINKEDIN_API_BASE}/ugcPosts"

# Dry run mode
DRY_RUN = os.getenv('LINKEDIN_MCP_DRY_RUN', 'true').lower() == 'true'

# Character limit
MAX_POST_LENGTH = 3000


def load_linkedin_config():
    """Load LinkedIn configuration"""
    if not LINKEDIN_CONFIG_PATH.exists():
        # Create default config
        default_config = {
            "client_id": "",
            "client_secret": "",
            "redirect_uri": "http://localhost:8080/callback",
            "scope": "r_liteprofile r_emailaddress w_member_social"
        }
        with open(LINKEDIN_CONFIG_PATH, 'w') as f:
            json.dump(default_config, f, indent=2)
        logger.info(f"Created default LinkedIn config at {LINKEDIN_CONFIG_PATH}")
        return default_config
    
    with open(LINKEDIN_CONFIG_PATH, 'r') as f:
        return json.load(f)


def load_access_token():
    """Load saved access token"""
    if LINKEDIN_TOKEN_PATH.exists():
        with open(LINKEDIN_TOKEN_PATH, 'r') as f:
            return json.load(f)
    return None


def save_access_token(token_data):
    """Save access token"""
    with open(LINKEDIN_TOKEN_PATH, 'w') as f:
        json.dump(token_data, f, indent=2)


def is_authenticated():
    """Check if we have a valid token"""
    token = load_access_token()
    if not token:
        return False
    
    # Check if token might be expired (simple check)
    # In production, you'd check expiry time
    return True


def get_auth_url():
    """Get OAuth authorization URL"""
    config = load_linkedin_config()
    
    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&"
        f"client_id={config['client_id']}&"
        f"redirect_uri={config['redirect_uri']}&"
        f"scope={config['scope']}"
    )
    
    return auth_url


def exchange_code_for_token(code):
    """Exchange authorization code for access token"""
    config = load_linkedin_config()
    
    token_url = "https://www.linkedin.com/oauth/v2/accessToken"
    
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": config["redirect_uri"],
        "client_id": config["client_id"],
        "client_secret": config["client_secret"]
    }
    
    response = requests.post(token_url, data=data)
    
    if response.status_code == 200:
        token_data = response.json()
        save_access_token(token_data)
        logger.info("Successfully obtained LinkedIn access token")
        return token_data
    else:
        logger.error(f"Token exchange failed: {response.text}")
        return None


def make_api_call(endpoint, method="GET", data=None):
    """Make API call to LinkedIn"""
    token_data = load_access_token()
    
    if not token_data:
        return {"status": "error", "error": "Not authenticated"}
    
    headers = {
        "Authorization": f"Bearer {token_data.get('access_token')}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0"
    }
    
    if method == "GET":
        response = requests.get(endpoint, headers=headers)
    elif method == "POST":
        response = requests.post(endpoint, headers=headers, json=data)
    else:
        return {"status": "error", "error": f"Unsupported method: {method}"}
    
    if response.status_code in [200, 201]:
        return {"status": "success", "data": response.json()}
    else:
        return {
            "status": "error",
            "error": response.text,
            "code": response.status_code
        }


def get_profile():
    """Get LinkedIn profile"""
    return make_api_call(LINKEDIN_ME_ENDPOINT)


def validate_post_content(text):
    """Validate post content"""
    if not text or not text.strip():
        return False, "Post text cannot be empty"
    
    if len(text) > MAX_POST_LENGTH:
        return False, f"Post exceeds {MAX_POST_LENGTH} character limit"
    
    return True, None


def create_post(text, images=None, url=None):
    """Create a LinkedIn post"""
    if DRY_RUN:
        logger.info(f"[DRY RUN] Would create post: {text[:50]}...")
        return {"status": "dry_run", "message": "DRY RUN - no post created"}
    
    # Get profile to get author URN
    profile = get_profile()
    
    if profile["status"] != "success":
        return {"status": "error", "error": "Failed to get profile"}
    
    author_id = profile["data"]["id"]
    author_urn = f"urn:li:person:{author_id}"
    
    # Build post payload
    post_data = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }
    
    # Add images if provided
    if images:
        # Would need to upload images first
        pass
    
    # Add URL if provided
    if url:
        post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "ARTICLE"
        post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [{
            "status": "READY",
            "originalUrl": url
        }]
    
    # Make API call
    result = make_api_call(LINKEDIN_POSTS_ENDPOINT, method="POST", data=post_data)
    
    if result["status"] == "success":
        post_id = result["data"].get("id")
        logger.info(f"Post created successfully: {post_id}")
        return {
            "status": "success",
            "post_id": post_id,
            "timestamp": datetime.now().isoformat()
        }
    else:
        logger.error(f"Failed to create post: {result}")
        return result


def schedule_post(text, schedule_time, images=None, url=None):
    """Schedule a post for later"""
    # LinkedIn doesn't have a native scheduling API
    # This would need to be handled by a separate scheduler
    
    # For now, create as draft (if supported) or just store for later
    schedule_data = {
        "text": text,
        "schedule_time": schedule_time,
        "images": images,
        "url": url,
        "created": datetime.now().isoformat()
    }
    
    schedule_file = VAULT_PATH / "Scheduled" / f"scheduled_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    schedule_file.parent.mkdir(exist_ok=True)
    
    with open(schedule_file, 'w') as f:
        json.dump(schedule_data, f, indent=2)
    
    logger.info(f"Post scheduled for {schedule_time}")
    return {
        "status": "scheduled",
        "schedule_time": schedule_time,
        "file": str(schedule_file)
    }


def create_approval_file(text, images=None, url=None):
    """Create approval request file"""
    timestamp = datetime.now().isoformat()
    filename = f"LINKEDIN_POST_{timestamp.replace(':', '-')}.md"
    filepath = PENDING_APPROVAL / filename
    
    content = f"""---
type: approval_request
action: linkedin_post
text: {text}
images: {images or 'none'}
url: {url or 'none'}
created: {timestamp}
status: pending
---

## LinkedIn Post

{text}

## Details

- **URL:** {url or 'none'}
- **Images:** {len(images) if images else 0}
- **Created:** {timestamp}

## To Approve

Move this file to `vault/Approved/` folder.

## To Reject

Move this file to `vault/Rejected/` folder.

---
*Generated by LinkedIn MCP*
"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Approval file created: {filename}")
    return filepath


def log_action(action_type, status, details=None):
    """Log action to file"""
    log_file = LOG_DIR / f"actions_{datetime.now().strftime('%Y-%m-%d')}.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    content = f"""---
timestamp: {timestamp}
type: {action_type}
status: {status}
---

- **Action:** {action_type}
- **Status:** {status}
{details or ''}

"""
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(content)


# Public API functions

def post_to_linkedin(text, images=None, url=None):
    """Post to LinkedIn - requires approval first (per Company_Handbook)"""
    return create_approval_file(text, images, url)


def post_to_linkedin_with_approval(text, images=None, url=None):
    """Post to LinkedIn without approval (for approved actions)"""
    # Validate
    is_valid, error = validate_post_content(text)
    if not is_valid:
        return {"status": "error", "error": error}
    
    # Check authentication
    if not is_authenticated():
        return {
            "status": "error",
            "error": "Not authenticated. Run setup first."
        }
    
    # Create post
    result = create_post(text, images, url)
    
    log_action("linkedin_post", result["status"], f"Text: {text[:50]}...")
    
    return result


def create_linkedin_post(text, images=None, url=None):
    """Create a LinkedIn post - requires approval"""
    # Per Company_Handbook - always require approval for social media
    return post_to_linkedin(text, images, url)


def execute_approved_post(filepath):
    """Execute an approved LinkedIn post"""
    try:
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
        
        if action == 'linkedin_post':
            result = post_to_linkedin_with_approval(
                action_data.get('text', ''),
                None,  # images
                action_data.get('url', '').replace('none', None)
            )
            return result
        else:
            return {"status": "error", "error": f"Unknown action: {action}"}
            
    except Exception as e:
        logger.error(f"Error executing approved post: {e}")
        return {"status": "error", "error": str(e)}


def setup_linkedin():
    """Set up LinkedIn OAuth - requires manual authentication"""
    config = load_linkedin_config()
    
    if not config.get("client_id"):
        logger.error("LinkedIn client_id not configured")
        logger.info("Edit linkedin_config.json to add your LinkedIn app credentials")
        return
    
    auth_url = get_auth_url()
    
    print(f"\nTo authenticate with LinkedIn:")
    print(f"1. Open this URL: {auth_url}")
    print(f"2. Authorize the app")
    print(f"3. Copy the authorization code from the redirect URL")
    print(f"4. Call exchange_code_for_token(code) with the code\n")


def run_mcp():
    """Main function to run the MCP server"""
    logger.info("LinkedIn MCP Server started")
    logger.info(f"Dry run mode: {DRY_RUN}")
    
    # Check configuration
    config = load_linkedin_config()
    
    if not config.get("client_id"):
        logger.warning("LinkedIn not configured - run setup_linkedin() first")
    elif is_authenticated():
        logger.info("LinkedIn authenticated")
    else:
        logger.info("Not authenticated - use setup_linkedin() to authenticate")
    
    logger.info("LinkedIn MCP ready to handle requests")


if __name__ == "__main__":
    run_mcp()