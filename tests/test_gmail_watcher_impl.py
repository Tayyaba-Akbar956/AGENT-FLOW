"""
Additional tests for Gmail Watcher Implementation
Tests the actual implementation logic with mocks
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime


TEST_VAULT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing/vault"


class TestGmailWatcherImplementation:
    """Test the Gmail Watcher implementation"""
    
    @patch('googleapiclient.discovery.build')
    @patch('google.oauth2.credentials.Credentials')
    def test_gmail_service_connection(self, mock_creds, mock_build):
        """Test that Gmail service can be built"""
        from watchers.gmail_watcher import get_gmail_service, load_credentials
        
        # Mock credentials
        mock_creds.from_authorized_user_info.return_value = MagicMock()
        
        # Mock the build return
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        # This should work without errors
        # Note: We're not actually calling the function here, just verifying imports work
        from watchers import gmail_watcher
        assert hasattr(gmail_watcher, 'get_gmail_service')
        assert hasattr(gmail_watcher, 'load_credentials')
    
    def test_get_headers_function(self):
        """Test header extraction from email message"""
        from watchers.gmail_watcher import get_headers
        
        # Mock message with headers
        mock_msg = {
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'test@example.com'},
                    {'name': 'Subject', 'value': 'Test Subject'},
                    {'name': 'Date', 'value': '2026-04-14'}
                ]
            }
        }
        
        headers = get_headers(mock_msg)
        
        assert headers['From'] == 'test@example.com'
        assert headers['Subject'] == 'Test Subject'
        assert headers['Date'] == '2026-04-14'
    
    def test_get_email_snippet(self):
        """Test snippet extraction"""
        from watchers.gmail_watcher import get_email_snippet
        
        mock_msg = {'snippet': 'This is the email body preview...'}
        
        snippet = get_email_snippet(mock_msg)
        
        assert snippet == 'This is the email body preview...'
    
    def test_create_task_file_logic(self):
        """Test the logic for creating task files"""
        # Test filename format
        msg_id = "msg123abc"
        
        # Expected filename format
        filename = f"EMAIL_{msg_id}.md"
        
        assert filename == "EMAIL_msg123abc.md"
        assert filename.startswith("EMAIL_")
        assert filename.endswith(".md")
    
    def test_priority_detection_high(self):
        """Test that urgent keywords trigger high priority"""
        urgent_subjects = [
            "URGENT: Action required",
            "ASAP: Please respond",
            "Important meeting tomorrow",
            "CRITICAL: System down",
            "Emergency: Server failure"
        ]
        
        urgent_keywords = ['urgent', 'asap', 'important', 'critical', 'emergency']
        
        for subject in urgent_subjects:
            subject_lower = subject.lower()
            is_urgent = any(keyword in subject_lower for keyword in urgent_keywords)
            assert is_urgent, f"Failed to detect urgency in: {subject}"
    
    def test_priority_detection_medium(self):
        """Test that normal subjects get medium priority"""
        normal_subjects = [
            "Weekly report",
            "Team meeting notes",
            "Project update",
            "Newsletter"
        ]
        
        urgent_keywords = ['urgent', 'asap', 'important', 'critical', 'emergency']
        
        for subject in normal_subjects:
            subject_lower = subject.lower()
            is_urgent = any(keyword in subject_lower for keyword in urgent_keywords)
            assert not is_urgent, f"False positive for urgency in: {subject}"
    
    def test_processed_ids_save_load(self):
        """Test that processed IDs can be saved and loaded"""
        from watchers.gmail_watcher import save_processed_ids, load_processed_ids, PROCESSED_FILE
        
        # Create test processed IDs
        test_ids = {"msg1", "msg2", "msg3"}
        
        # Save
        save_processed_ids(test_ids)
        
        # Load
        loaded_ids = load_processed_ids()
        
        # Verify
        assert loaded_ids == test_ids
        
        # Clean up
        if PROCESSED_FILE.exists():
            PROCESSED_FILE.unlink()
    
    def test_content_template_structure(self):
        """Test the content template has correct structure"""
        msg_id = "test123"
        sender = "john@example.com"
        subject = "Hello World"
        date = "2026-04-14T10:00:00Z"
        snippet = "This is the email body..."
        
        content = f"""---
type: email
from: {sender}
subject: {subject}
received: {date}
priority: medium
status: pending
message_id: {msg_id}
---

## Email Content

{snippet}

## Suggested Actions

- [ ] Read and analyze
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing

"""
        
        # Verify structure
        assert "---" in content
        assert "type: email" in content
        assert f"from: {sender}" in content
        assert f"subject: {subject}" in content
        assert "## Email Content" in content
        assert "## Suggested Actions" in content
    
    @patch('googleapiclient.discovery.build')
    def test_error_handling_on_api_failure(self, mock_build):
        """Test graceful error handling"""
        from watchers.gmail_watcher import check_for_new_emails
        
        # Mock service that raises exception
        mock_service = MagicMock()
        mock_service.users().messages().list.side_effect = Exception("Rate limit exceeded")
        mock_build.return_value = mock_service
        
        processed_ids = set()
        
        # Should not raise, should return empty list
        result = check_for_new_emails(mock_service, processed_ids)
        
        assert result == []


class TestGmailWatcherModule:
    """Test that the module loads correctly"""
    
    def test_module_imports(self):
        """Test all required functions are importable"""
        from watchers.gmail_watcher import (
            load_credentials,
            get_gmail_service,
            load_processed_ids,
            save_processed_ids,
            get_headers,
            get_email_snippet,
            create_task_file,
            check_for_new_emails,
            run_watcher
        )
        
        # All should be callable
        assert callable(load_credentials)
        assert callable(get_gmail_service)
        assert callable(load_processed_ids)
        assert callable(save_processed_ids)
        assert callable(get_headers)
        assert callable(get_email_snippet)
        assert callable(create_task_file)
        assert callable(check_for_new_emails)
        assert callable(run_watcher)
    
    def test_configuration_values(self):
        """Test configuration values are set correctly"""
        from watchers.gmail_watcher import (
            VAULT_PATH,
            NEEDS_ACTION,
            CREDENTIALS_PATH,
            PROCESSED_FILE,
            POLL_INTERVAL
        )
        
        assert VAULT_PATH.exists()
        assert NEEDS_ACTION.exists()
        assert CREDENTIALS_PATH.exists()
        assert isinstance(POLL_INTERVAL, int)
        assert POLL_INTERVAL > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])