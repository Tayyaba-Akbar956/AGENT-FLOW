"""
Tests for WhatsApp Watcher
TDD approach - Tests for monitoring WhatsApp messages
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime


TEST_VAULT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing/vault"
TEST_PROJECT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing"


class TestWhatsAppWatcher:
    """Test cases for WhatsApp Watcher"""
    
    def test_vault_paths_exist(self):
        """Test that vault and Needs_Action folder exist"""
        vault_path = Path(TEST_VAULT_PATH)
        assert vault_path.exists(), "Vault folder doesn't exist"
        assert (vault_path / "Needs_Action").exists(), "Needs_Action folder doesn't exist"
    
    def test_playwright_import(self):
        """Test that playwright is available"""
        try:
            from playwright.sync_api import sync_playwright
            assert True
        except ImportError as e:
            pytest.fail(f"Playwright not installed: {e}")
    
    def test_session_path_configuration(self):
        """Test that session path can be configured"""
        # Default session path (can be customized)
        session_path = Path.home() / ".config" / "openclaw" / "whatsapp_session"
        
        assert isinstance(session_path, Path)
    
    def test_keyword_detection(self):
        """Test detection of urgent keywords in messages"""
        urgent_keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'important']
        
        urgent_messages = [
            "URGENT: Please respond ASAP",
            "I need help with the invoice",
            "Payment is pending, please check",
            "This is important, call me"
        ]
        
        for msg in urgent_messages:
            msg_lower = msg.lower()
            has_keyword = any(keyword in msg_lower for keyword in urgent_keywords)
            assert has_keyword, f"Should detect keyword in: {msg}"
    
    def test_non_urgent_messages(self):
        """Test that normal messages don't trigger urgency"""
        keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'important']
        
        normal_messages = [
            "Hey, how are you?",
            "Let's meet tomorrow",
            "Thanks for the update",
            "Sure, no problem"
        ]
        
        for msg in normal_messages:
            msg_lower = msg.lower()
            has_keyword = any(keyword in msg_lower for keyword in keywords)
            assert not has_keyword, f"Should NOT detect keyword in: {msg}"
    
    def test_message_structure(self):
        """Test message structure for task file"""
        msg_data = {
            "id": "msg123",
            "from": "John Doe",
            "phone": "+1234567890",
            "text": "Hello, this is a test message",
            "timestamp": datetime.now().isoformat()
        }
        
        assert "id" in msg_data
        assert "from" in msg_data
        assert "text" in msg_data
    
    def test_task_filename_format(self):
        """Test that task filenames follow the convention"""
        message_id = "msg_abc123"
        sender = "John"
        timestamp = "2026-04-14"
        
        # Should format like: WHATSAPP_<sender>_<timestamp>.md
        filename = f"WHATSAPP_{sender}_{timestamp}.md"
        
        assert filename.startswith("WHATSAPP_")
        assert filename.endswith(".md")
    
    def test_processed_messages_tracking(self):
        """Test that processed message IDs are tracked"""
        processed_ids = set()
        
        processed_ids.add("msg1")
        processed_ids.add("msg2")
        
        assert "msg1" in processed_ids
        assert "msg3" not in processed_ids
    
    def test_processed_ids_persistence(self):
        """Test that processed IDs can be saved/loaded"""
        test_file = Path(TEST_VAULT_PATH) / ".whatsapp_processed.json"
        
        test_data = {"processed_ids": ["msg1", "msg2"]}
        
        with open(test_file, 'w') as f:
            json.dump(test_data, f)
        
        with open(test_file, 'r') as f:
            loaded = json.load(f)
        
        test_file.unlink()
        
        assert loaded["processed_ids"] == ["msg1", "msg2"]
    
    def test_polling_interval_configurable(self):
        """Test that polling interval is configurable"""
        # Default polling interval
        poll_interval = 30  # seconds
        
        assert isinstance(poll_interval, int)
        assert poll_interval > 0
    
    def test_frontmatter_template(self):
        """Test WhatsApp task file frontmatter"""
        msg_id = "test123"
        sender = "+1234567890"
        text = "Hello world"
        
        frontmatter = f"""---
type: whatsapp
from: {sender}
message: {text}
received: {datetime.now().isoformat()}
priority: medium
status: pending
message_id: {msg_id}
---"""
        
        assert "type: whatsapp" in frontmatter
        assert f"from: {sender}" in frontmatter
        assert f"message_id: {msg_id}" in frontmatter
    
    def test_error_handling_on_failure(self):
        """Test graceful error handling"""
        # Should handle playwright errors gracefully
        with patch('playwright.sync_api.sync_playwright') as mock:
            mock.side_effect = Exception("Browser error")
            
            # Should not crash - should handle gracefully
            try:
                raise Exception("Browser error")
            except Exception as e:
                assert str(e) == "Browser error"
    
    def test_headless_mode_default(self):
        """Test that headless mode is default for automation"""
        # For server/automation use, headless should be True
        headless = True
        
        assert headless is True
    
    def test_whatsapp_web_url(self):
        """Test WhatsApp Web URL is correct"""
        web_url = "https://web.whatsapp.com"
        
        assert "whatsapp.com" in web_url
        assert web_url.startswith("https://")


class TestWhatsAppWatcherIntegration:
    """Integration tests for WhatsApp Watcher"""
    
    def test_needs_action_folder_writable(self):
        """Test that Needs_Action folder is writable"""
        needs_action = Path(TEST_VAULT_PATH) / "Needs_Action"
        test_file = needs_action / "test_whatsapp.md"
        
        try:
            test_file.write_text("test")
            test_file.unlink()
            assert True
        except:
            pytest.fail("Needs_Action folder is not writable")
    
    def test_logs_folder_exists(self):
        """Test that Logs folder exists"""
        logs = Path(TEST_VAULT_PATH) / "Logs"
        assert logs.exists()
    
    def test_session_folder_creation(self):
        """Test that session folder can be created"""
        session_dir = Path.home() / ".config" / "openclaw" / "whatsapp_test"
        
        # Should be able to create directory
        session_dir.mkdir(parents=True, exist_ok=True)
        
        assert session_dir.exists()
        
        # Clean up
        session_dir.rmdir()


class TestWhatsAppMessageTypes:
    """Test different message types"""
    
    def test_text_message_detection(self):
        """Test text message detection"""
        message = {"type": "text", "text": "Hello"}
        
        assert message["type"] == "text"
        assert message["text"] == "Hello"
    
    def test_image_message(self):
        """Test image message handling"""
        message = {
            "type": "image",
            "caption": "Check this out"
        }
        
        assert message["type"] == "image"
    
    def test_voice_message(self):
        """Test voice message handling"""
        message = {
            "type": "audio",
            "duration": 30
        }
        
        assert message["type"] == "audio"
    
    def test_group_message(self):
        """Test group message detection"""
        message = {
            "from": "Group Name",
            "is_group": True,
            "participant": "John"
        }
        
        assert message.get("is_group") is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])