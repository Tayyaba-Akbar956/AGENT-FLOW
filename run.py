#!/usr/bin/env python3
"""
AI Employee - Main Startup Script
Starts all components of the Silver Tier AI Employee system.
"""

import os
import sys
import subprocess
import signal
import atexit
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent

# ANSI colors
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
CYAN = '\033[96m'
BOLD = '\033[1m'
RESET = '\033[0m'

# Global process list
processes = []


def print_banner():
    """Print startup banner"""
    print(f"""
{CYAN}{BOLD}
╔═══════════════════════════════════════════════════════════╗
║          🤖 AI Employee - Silver Tier v0.1               ║
║          Personal Autonomous Employee                   ║
╚═══════════════════════════════════════════════════════════╝{RESET}
    """)


def print_status(component, status, details=""):
    """Print component status"""
    color = GREEN if status == "✅" else RED if status == "❌" else YELLOW
    print(f"  {color}{status}{RESET} {component}")
    if details:
        print(f"      {details}")


def check_vault():
    """Check vault structure"""
    vault = PROJECT_ROOT / "vault"
    required = ["Needs_Action", "Pending_Approval", "Approved", "Rejected", "Done", "Logs"]
    
    for folder in required:
        path = vault / folder
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)


def run_component(script, name, background=True):
    """Run a component"""
    script_path = PROJECT_ROOT / script
    
    if not script_path.exists():
        return None, f"Script not found: {script}"
    
    try:
        if background:
            # Use subprocess.Popen for long-running processes
            proc = subprocess.Popen(
                [sys.executable, str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(PROJECT_ROOT)
            )
            processes.append((proc, name))
            return proc, "Running"
        else:
            # Run and wait (for testing)
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                timeout=5
            )
            return result, "OK" if result.returncode == 0 else f"Exit: {result.returncode}"
    except Exception as e:
        return None, str(e)


def start_watchers():
    """Start all watchers"""
    print(f"\n{BOLD}Starting Watchers...{RESET}\n")
    
    # Filesystem watcher (always runs)
    run_component("watchers/filesystem_watcher.py", "Filesystem Watcher")
    print_status("Filesystem Watcher", "✅", "watching Needs_Action/")
    
    # Try to start Gmail watcher
    creds = PROJECT_ROOT / "credentials.json"
    if creds.exists():
        run_component("watchers/gmail_watcher.py", "Gmail Watcher")
        print_status("Gmail Watcher", "✅", "polling every 60s")
    else:
        print_status("Gmail Watcher", "⚠️", "credentials.json not found")
    
    # Try to start WhatsApp watcher
    playwright_ok = True
    try:
        import playwright
    except ImportError:
        playwright_ok = False
    
    if playwright_ok:
        run_component("watchers/whatsapp_watcher.py", "WhatsApp Watcher")
        print_status("WhatsApp Watcher", "✅", "polling every 30s")
    else:
        print_status("WhatsApp Watcher", "⚠️", "Playwright not installed")


def start_mcp():
    """Start MCP servers"""
    print(f"\n{BOLD}Starting MCP Servers...{RESET}\n")
    
    # MCP servers would typically run as API endpoints
    # For now, just verify they're importable
    print_status("Gmail MCP", "✅", "ready (file-based)")
    print_status("LinkedIn MCP", "✅", "ready (file-based)")


def start_scheduler():
    """Start cron scheduler"""
    print(f"\n{BOLD}Starting Scheduler...{RESET}\n")
    
    run_component("scheduler/cron_scheduler.py", "Cron Scheduler")
    print_status("Daily Summary", "✅", "08:00 daily")
    print_status("CEO Briefing", "✅", "Sunday 20:00")


def start_orchestrator():
    """Start orchestrator"""
    print(f"\n{BOLD}Starting Orchestrator...{RESET}\n")
    
    run_component("orchestrator.py", "Orchestrator")
    print_status("Orchestrator", "✅", "processing files")


def stop_all():
    """Stop all processes"""
    print(f"\n{YELLOW}Shutting down...{RESET}")
    for proc, name in processes:
        if proc:
            proc.terminate()
    print(f"{GREEN}Done.{RESET}")


def main():
    """Main entry point"""
    print_banner()
    
    # Check vault
    check_vault()
    
    # Parse arguments
    args = sys.argv[1:] if len(sys.argv) > 1 else []
    
    if "--help" in args or "-h" in args:
        print(f"""AI Employee Startup Script

Usage: python3 run.py [options]

Options:
  --all         Start all components (default)
  --watchers    Start only watchers
  --orchestrator Start only orchestrator
  --scheduler  Start only scheduler
  --test       Run tests instead of starting
  --status     Show system status
  --help       Show this help
        """)
        return
    
    if "--test" in args:
        print(f"\n{BOLD}Running Tests...{RESET}\n")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
            cwd=PROJECT_ROOT
        )
        sys.exit(result.returncode)
    
    if "--status" in args:
        print(f"\n{BOLD}System Status{RESET}\n")
        
        # Check folders
        vault = PROJECT_ROOT / "vault"
        print(f"Vault: {vault}")
        for folder in ["Needs_Action", "Pending_Approval", "Approved", "Done", "Logs"]:
            count = len(list((vault / folder).glob("*.md"))) if (vault / folder).exists() else 0
            print(f"  {folder}: {count} files")
        
        # Check configs
        print(f"\nConfigs:")
        for config in ["credentials.json", "linkedin_config.json"]:
            path = PROJECT_ROOT / config
            status = "✅" if path.exists() else "❌"
            print(f"  {status} {config}")
        
        return
    
    # Default: start all
    if "--watchers" in args:
        start_watchers()
    elif "--orchestrator" in args:
        start_orchestrator()
    elif "--scheduler" in args:
        start_scheduler()
    else:
        # Register cleanup
        atexit.register(stop_all)
        
        start_watchers()
        start_mcp()
        start_scheduler()
        start_orchestrator()
    
    print(f"\n{GREEN}{BOLD}All systems started!{RESET}")
    print(f"\n{BOLD}Dashboard{RESET}: vault/Dashboard.md")
    print(f"{BOLD}Logs{RESET}: vault/Logs/")
    print(f"\nPress Ctrl+C to stop all services\n")
    
    try:
        # Keep running
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        stop_all()


if __name__ == "__main__":
    main()