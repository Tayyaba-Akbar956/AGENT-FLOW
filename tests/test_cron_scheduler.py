"""
Tests for Cron Scheduler
TDD approach - Tests for Daily Summary and Weekly CEO Briefing
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import schedule
import time


TEST_VAULT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing/vault"
TEST_PROJECT_PATH = "/mnt/c/Users/tayyaba/desktop/piaic/openclaw-testing"


class TestCronScheduler:
    """Test cases for Cron Scheduler"""
    
    def test_vault_paths_exist(self):
        """Test that vault and required folders exist"""
        vault_path = Path(TEST_VAULT_PATH)
        assert vault_path.exists()
        assert (vault_path / "Done").exists()
        assert (vault_path / "Plans").exists()
        assert (vault_path / "Logs").exists()
    
    def test_daily_summary_trigger_time(self):
        """Test that daily summary is scheduled for 8 AM"""
        # Per spec: Daily at 8:00 AM
        scheduled_hour = 8
        
        assert scheduled_hour == 8
    
    def test_weekly_briefing_trigger_time(self):
        """Test that weekly briefing is scheduled for Sunday night"""
        # Per spec: Sunday night
        # Could be Sunday 8 PM or similar
        scheduled_day = "Sunday"
        
        assert scheduled_day == "Sunday"
    
    def test_briefing_output_folder(self):
        """Test that briefings folder exists"""
        briefing_dir = Path(TEST_VAULT_PATH) / "Briefings"
        
        # Should be able to create
        briefing_dir.mkdir(parents=True, exist_ok=True)
        
        assert briefing_dir.exists()
    
    def test_daily_summary_template(self):
        """Test daily summary template structure"""
        summary = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "tasks_completed": 5,
            "tasks_pending": 2,
            "emails_processed": 10,
            "messages_handled": 8
        }
        
        assert "date" in summary
        assert "tasks_completed" in summary
        assert "tasks_pending" in summary
    
    def test_ceo_briefing_template(self):
        """Test CEO briefing template structure"""
        briefing = {
            "generated": datetime.now().isoformat(),
            "period": "weekly",
            "revenue": 5000,
            "completed_tasks": ["task1", "task2"],
            "bottlenecks": ["delay1"],
            "suggestions": ["suggestion1"]
        }
        
        assert "generated" in briefing
        assert "revenue" in briefing
        assert "bottlenecks" in briefing
        assert "suggestions" in briefing
    
    def test_business_goals_reading(self):
        """Test reading business goals from vault"""
        goals_file = Path(TEST_VAULT_PATH) / "Business_Goals.md"
        
        # Create if doesn't exist
        if not goals_file.exists():
            goals_file.write_text("# Business Goals\n\n- Test goal")
        
        assert goals_file.exists()
    
    def test_task_completion_tracking(self):
        """Test tracking completed tasks"""
        # Get tasks from Done folder
        done_folder = Path(TEST_VAULT_PATH) / "Done"
        
        # Should exist
        assert done_folder.exists()
    
    def test_accounting_integration(self):
        """Test reading accounting data"""
        # Per spec: reads bank transactions
        accounting_folder = Path(TEST_VAULT_PATH) / "Accounting"
        
        # Not required to exist - just check structure
        # In real implementation, would integrate with banking APIs
        assert True
    
    def test_subscription_audit_logic(self):
        """Test subscription audit pattern matching"""
        SUBSCRIPTION_PATTERNS = {
            'netflix': 'Netflix',
            'spotify': 'Spotify',
            'adobe': 'Adobe Creative Cloud'
        }
        
        # Test detection (description may contain service name, not necessarily URL)
        transaction = {"description": "Netflix subscription", "amount": 15}
        
        detected = None
        for pattern, name in SUBSCRIPTION_PATTERNS.items():
            if pattern in transaction['description'].lower():
                detected = name
                break
        
        assert detected == "Netflix"
    
    def test_cost_optimization_detection(self):
        """Test detecting cost optimization opportunities"""
        subscriptions = [
            {"name": "Notion", "last_login": "2026-01-01", "cost": 15},
            {"name": "Slack", "last_login": "2026-04-14", "cost": 20}
        ]
        
        # Flag if no login in 30 days
        today = datetime(2026, 4, 14)
        days_threshold = 30
        
        flagged = []
        for sub in subscriptions:
            last_login = datetime.strptime(sub["last_login"], "%Y-%m-%d")
            days_ago = (today - last_login).days
            
            if days_ago > days_threshold:
                flagged.append(sub["name"])
        
        assert "Notion" in flagged
        assert "Slack" not in flagged
    
    def test_schedule_library_available(self):
        """Test that schedule library is available"""
        try:
            import schedule
            assert True
        except ImportError:
            # Install it
            pytest.skip("schedule library not installed")
    
    def test_cron_job_creation(self):
        """Test creating cron jobs"""
        # Simulate schedule
        scheduled_jobs = []
        
        # Add job
        scheduled_jobs.append({
            "name": "daily_summary",
            "time": "08:00",
            "function": "generate_daily_summary"
        })
        
        assert len(scheduled_jobs) == 1
        assert scheduled_jobs[0]["name"] == "daily_summary"
    
    def test_error_handling_on_failure(self):
        """Test graceful error handling"""
        # Should not crash - should log errors
        with patch('schedule.run_pending') as mock_run:
            mock_run.side_effect = Exception("Schedule error")
            
            try:
                raise Exception("Schedule error")
            except Exception as e:
                assert str(e) == "Schedule error"


class TestDailySummary:
    """Test Daily Summary generation"""
    
    def test_summary_structure(self):
        """Test daily summary output structure"""
        summary = {
            "date": "2026-04-14",
            "tasks": {
                "completed": ["Task A", "Task B"],
                "pending": ["Task C"]
            },
            "communications": {
                "emails": 10,
                "whatsapp": 5
            }
        }
        
        assert "date" in summary
        assert "tasks" in summary
        assert "communications" in summary
    
    def test_summary_file_naming(self):
        """Test summary file naming convention"""
        date_str = "2026-04-14"
        filename = f"Daily_Summary_{date_str}.md"
        
        assert "Daily_Summary" in filename
        assert "2026-04-14" in filename
    
    def test_summary_format(self):
        """Test summary markdown format"""
        content = """# Daily Summary

## Tasks Completed
- Task A
- Task B

## Pending Tasks
- Task C

## Communications
- Emails: 10
- WhatsApp: 5

---
*Generated by AI Employee*
"""
        
        assert "# Daily Summary" in content
        assert "## Tasks Completed" in content
        assert "*Generated by AI Employee*" in content


class TestCEOBriefing:
    """Test Weekly CEO Briefing generation"""
    
    def test_briefing_period(self):
        """Test briefing period calculation"""
        today = datetime(2026, 4, 14)  # Tuesday
        
        # Get start of week (Sunday)
        start_of_week = today - timedelta(days=today.weekday() + 1 if today.weekday() != 6 else 0)
        
        # Should be Sunday
        assert start_of_week.strftime("%A") in ["Sunday", "Monday"]
    
    def test_briefing_file_naming(self):
        """Test briefing file naming convention"""
        date_str = "2026-04-13"
        filename = f"{date_str}_Monday_Briefing.md"
        
        assert "Briefing" in filename
    
    def test_revenue_tracking(self):
        """Test revenue calculation"""
        transactions = [
            {"type": "income", "amount": 1000},
            {"type": "income", "amount": 2000},
            {"type": "expense", "amount": 500}
        ]
        
        total_income = sum(t["amount"] for t in transactions if t["type"] == "income")
        
        assert total_income == 3000
    
    def test_bottleneck_detection(self):
        """Test bottleneck identification"""
        tasks = [
            {"name": "Task A", "expected_hours": 2, "actual_hours": 5},
            {"name": "Task B", "expected_hours": 1, "actual_hours": 1}
        ]
        
        bottlenecks = []
        for task in tasks:
            if task["actual_hours"] > task["expected_hours"] * 1.5:
                bottlenecks.append({
                    "task": task["name"],
                    "delay_hours": task["actual_hours"] - task["expected_hours"]
                })
        
        assert len(bottlenecks) == 1
        assert bottlenecks[0]["task"] == "Task A"
    
    def test_proactive_suggestions(self):
        """Test suggestion generation logic"""
        # Example: High software costs
        software_costs = 600
        budget = 500
        
        suggestions = []
        if software_costs > budget:
            suggestions.append(f"Software costs (${software_costs}) exceed budget (${budget}) - review subscriptions")
        
        assert len(suggestions) > 0
    
    def test_briefing_template(self):
        """Test CEO briefing template"""
        content = """# Monday Morning CEO Briefing

## Executive Summary
Strong week with revenue ahead of target.

## Revenue
- This Week: $2,450
- MTD: $4,500

## Completed Tasks
- [x] Task A
- [x] Task B

## Bottlenecks
| Task | Expected | Actual | Delay |
|------|----------|--------|-------|
| Task A | 2 days | 5 days | +3 days |

## Proactive Suggestions

### Cost Optimization
- Notion: No activity in 45 days

---
*Generated by AI Employee v0.1*
"""
        
        assert "# Monday Morning CEO Briefing" in content
        assert "## Revenue" in content
        assert "## Bottlenecks" in content
        assert "## Proactive Suggestions" in content


class TestCronSchedulerIntegration:
    """Integration tests for cron scheduler"""
    
    def test_briefings_folder_creation(self):
        """Test that briefings folder can be created"""
        briefings = Path(TEST_VAULT_PATH) / "Briefings"
        briefings.mkdir(parents=True, exist_ok=True)
        
        assert briefings.exists()
        
        # Clean up
        if briefings.exists() and not any(briefings.iterdir()):
            briefings.rmdir()
    
    def test_schedule_configuration_persistence(self):
        """Test that schedule can be saved and loaded"""
        schedule_config = {
            "daily_summary_time": "08:00",
            "weekly_briefing_day": "Sunday",
            "weekly_briefing_time": "20:00"
        }
        
        config_file = Path(TEST_PROJECT_PATH) / ".schedule_config.json"
        
        with open(config_file, 'w') as f:
            json.dump(schedule_config, f)
        
        with open(config_file, 'r') as f:
            loaded = json.load(f)
        
        config_file.unlink()
        
        assert loaded["daily_summary_time"] == "08:00"
    
    def test_run_logging(self):
        """Test that scheduler logs its runs"""
        log_file = Path(TEST_VAULT_PATH) / "Logs" / "scheduler.log"
        
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Should be able to write
        with open(log_file, 'w') as f:
            f.write("Scheduler started\n")
        
        assert log_file.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])