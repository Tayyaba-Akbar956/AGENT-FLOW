# AI Employee - Silver Tier v0.1

Personal Autonomous FTE (Full-Time Employee) for small businesses.

## Quick Start

```bash
# Start everything
python3 run.py

# Or run specific components
python3 run.py --watchers      # Only watchers
python3 run.py --orchestrator # Only orchestrator
python3 run.py --scheduler   # Only scheduler
python3 run.py --test      # Run tests
python3 run.py --status    # Show status
```

## Components

| Component | Location | Purpose |
|----------|---------|---------|
| **Filesystem Watcher** | `watchers/` | Watch Needs_Action folder |
| **Gmail Watcher** | `watchers/gmail_watcher.py` | Monitor emails (keywords: urgent, invoice, payment) |
| **WhatsApp Watcher** | `watchers/whatsapp_watcher.py` | Monitor WhatsApp (keywords: urgent, asap, invoice, payment, help) |
| **Gmail MCP** | `mcp/gmail_mcp.py` | Send/reply emails |
| **LinkedIn MCP** | `mcp/linkedin_mcp.py` | Post to LinkedIn |
| **Cron Scheduler** | `scheduler/cron_scheduler.py` | Daily summary + CEO briefing |
| **Orchestrator** | `orchestrator.py` | Process files and approval workflow |

## Vault Structure

```
vault/
├── Needs_Action/     # Drop tasks here
├── Pending_Approval/  # Approval requests
├── Approved/         # Approved actions
├── Rejected/         # Rejected actions
├── Done/            # Completed tasks
├── Plans/           # Task plans
├── Briefings/         # Daily/Weekly reports
└── Logs/            # System logs
```

## Workflow

1. **New Task** → Drop file in `Needs_Action/`
2. **Watcher** detects → Creates trigger → **Orchestrator** processes
3. **Move to Pending_Approval** → Human reviews
4. **Move to Approved** → **Orchestrator** executes → Moves to Done
5. **Or Move to Rejected** → **Orchestrator** archives

## Configuration

- **Gmail**: `credentials.json` (get from Google Cloud Console)
- **LinkedIn**: `linkedin_config.json` (get from LinkedIn Developer Portal)
- **Dry Run**: Set env vars to disable:
  - `GMAIL_MCP_DRY_RUN=false`
  - `LINKEDIN_MCP_DRY_RUN=false`

## Cron Schedule

| Task | Time |
|------|------|
| Daily Summary | 08:00 daily |
| CEO Briefing | Sunday 20:00 |

## Tests

```bash
python3 run.py --test
# or
pytest tests/ -v
```

**118 tests passing**

---

*Built with TDD approach*