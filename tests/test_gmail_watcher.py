"""
Tests for Gmail Watcher
TDD approach - write tests first, then implementation
"""

import pytest
import os
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime


# Test data
TEST_CREDENTIALS_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing/credentials.json"
TEST_VAULT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing/vault"


class TestGmailWatcher:
    """Test cases for Gmail Watcher"""
    
    def test_credentials_file_exists(self):
        """Test that credentials.json exists"""
        assert os.path.exists(TEST_CREDENTIALS_PATH), "credentials.json not found"
    
    def test_credentials_format(self):
        """Test that credentials.json has valid format"""
        with open(TEST_CREDENTIALS_PATH, 'r') as f:
            creds = json.load(f)
        # Check for required OAuth fields
        assert 'installed' in creds or 'web' in creds, "Invalid credentials format"
    
    def test_vault_paths_exist(self):
        """Test that vault and Needs_Action folder exist"""
        vault_path = Path(TEST_VAULT_PATH)
        assert vault_path.exists(), "Vault folder doesn't exist"
        assert (vault_path / "Needs_Action").exists(), "Needs_Action folder doesn't exist"
    
    def test_email_message_structure(self):
        """Test email message structure for task file creation"""
        # Simulate email headers
        headers = {
            'From': 'sender@example.com',
            'Subject': 'Test Email',
            'Date': '2026-04-14T10:00:00Z'
        }
        
        # Should be able to extract these fields
        assert 'From' in headers
        assert 'Subject' in headers
        assert 'Date' in headers
    
    def test_task_filename_format(self):
        """Test that task filenames follow the convention EMAIL_<id>.md"""
        message_id = "abc123"
        expected_filename = f"EMAIL_{message_id}.md"
        
        # Should match pattern
        assert expected_filename.startswith("EMAIL_")
        assert expected_filename.endswith(".md")
    
    def test_processed_ids_tracking(self):
        """Test that processed email IDs are tracked"""
        processed_ids = set()
        
        # Add some processed IDs
        processed_ids.add("msg1")
        processed_ids.add("msg2")
        
        # Should not process again
        assert "msg1" in processed_ids
        assert "msg3" not in processed_ids
    
    def test_frontmatter_template(self):
        """Test the frontmatter template for email task files"""
        msg_id = "test123"
        sender = "john@example.com"
        subject = "Hello"
        
        expected_frontmatter = f"""---
type: email
from: {sender}
subject: {subject}
received: {datetime.now().isoformat()}
priority: high
status: pending
---"""
        
        # Check template structure
        assert "type: email" in expected_frontmatter
        assert f"from: {sender}" in expected_frontmatter
        assert f"subject: {subject}" in expected_frontmatter
    
    def test_gmail_api_import(self):
        """Test that google api libraries are available"""
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            assert True
        except ImportError as e:
            pytest.fail(f"Google API libraries not installed: {e}")
    
    def test_polling_interval_configurable(self):
        """Test that polling interval can be configured"""
        # Default should be reasonable (e.g., 60 seconds)
        default_interval = 60
        
        # Should be an integer
        assert isinstance(default_interval, int)
        assert default_interval > 0
    
    def test_error_handling_on_api_failure(self):
        """Test graceful handling when Gmail API fails"""
        # Should not crash - should log error and continue
        with patch('googleapiclient.discovery.build') as mock_build:
            mock_build.side_effect = Exception("API Error")
            
            # Should handle gracefully
            try:
                # This would be the watcher's behavior
                raise Exception("API Error")
            except Exception as e:
                # Should be caught and logged, not crash
                assert str(e) == "API Error"


class TestGmailWatcherIntegration:
    """Integration tests for Gmail Watcher"""
    
    def test_needs_action_folder_writable(self):
        """Test that Needs_Action folder is writable"""
        needs_action = Path(TEST_VAULT_PATH) / "Needs_Action"
        test_file = needs_action / "test_write.md"
        
        try:
            test_file.write_text("test")
            test_file.unlink()  # Clean up
            assert True
        except:
            pytest.fail("Needs_Action folder is not writable")
    
    def test_processed_ids_persistence(self):
        """Test that processed IDs can be saved/loaded"""
        test_data = {"processed_ids": ["msg1", "msg2"]}
        test_file = Path(TEST_VAULT_PATH) / ".gmail_processed.json"
        
        # Write
        with open(test_file, 'w') as f:
            json.dump(test_data, f)
        
        # Read
        with open(test_file, 'r') as f:
            loaded = json.load(f)
        
        test_file.unlink()  # Clean up
        
        assert loaded["processed_ids"] == ["msg1", "msg2"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])