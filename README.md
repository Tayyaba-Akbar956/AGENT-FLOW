# Personal AI Employee (Bronze Tier)

A local-first autonomous AI agent built with OpenClaw for the Panaversity Hackathon 2026.

---

## What is this?

This is a **Bronze Tier** Personal AI Employee that:
- Monitors folders for new tasks (filesystem watcher)
- Processes tasks via OpenClaw
- Uses human-in-the-loop approval for all actions
- Updates a dashboard in real-time

---

## Project Structure

```
openclaw-testing/
├── vault/                     # Obsidian vault (knowledge base)
│   ├── Dashboard.md          # Real-time status dashboard
│   ├── Company_Handbook.md   # Rules of engagement
│   ├── Inbox/                # Incoming items
│   ├── Needs_Action/         # Tasks to process ← DROP FILES HERE
│   ├── Pending_Approval/     # Awaiting user approval
│   ├── Approved/             # Approved actions
│   ├── Rejected/             # Rejected actions
│   ├── Done/                 # Completed tasks
│   ├── Plans/                # Task plans
│   └── Logs/                 # Action logs
├── watchers/                 # Python watcher scripts
│   └── filesystem_watcher.py # Monitors Needs_Action folder
├── skills/                   # OpenClaw Agent Skills
│   └── ai-employee/
│       └── SKILL.md          # AI Employee skill definition
├── orchestrator.py            # Main orchestration script
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

---

## Quick Start

### 1. Install Dependencies

```bash
cd /mnt/c/Users/tayyaba/desktop/PIAIC/openclaw-testing
pip install watchdog
```

### 2. Start the Watcher (Terminal 1)

```bash
python watchers/filesystem_watcher.py
```

This monitors the `Needs_Action/` folder. When you drop a file there, it triggers the AI.

### 3. Start the Orchestrator (Terminal 2)

```bash
python orchestrator.py
```

This runs the main loop, processes tasks, and updates the dashboard.

### 4. How to Use

1. **Drop a task** → Place a `.md` file in `vault/Needs_Action/`
2. **AI processes it** → Creates a plan in `vault/Plans/`
3. **Requires approval** → File moves to `vault/Pending_Approval/`
4. **You approve** → Move file to `vault/Approved/`
5. **Action executes** → File moves to `vault/Done/`

---

## How It Works

### The Trigger Mechanism (Bronze Tier)

```
User drops file → Watcher detects → Trigger file created → Orchestrator picks up → AI processes → Approval workflow → Done
```

### File Flow

```
                    ┌──────────────┐
                    │Needs_Action  │ ← Drop files here
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Plans/     │ ← AI creates plan
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │Pending_Approval│ ← Waits for you
                    └──────┬───────┘
                           │
              ┌────────────┴────────────┐
              │                         │
              ▼                         ▼
     ┌──────────────┐         ┌──────────────┐
     │   Approved   │         │   Rejected   │
     └──────┬───────┘         └──────────────┘
            │
            ▼
     ┌──────────────┐
     │     Done     │ ← Completed
     └──────────────┘
```

### Dashboard

The `Dashboard.md` updates automatically with:
- Number of items needing action
- Number pending approval
- Recent activity log

---

## Testing the System

### Test 1: Drop a File

```bash
echo "---
type: test
title: Hello World
---

# Test Task

This is a test." > vault/Needs_Action/test.md
```

You should see:
- Trigger file created
- Plan generated in `Plans/`
- Dashboard updated

### Test 2: Approve an Action

```bash
# Move a file from Pending_Approval to Approved
mv vault/Pending_Approval/some_file.md vault/Approved/some_file.md
```

The orchestrator will execute and move it to Done.

### Test 3: Reject an Action

```bash
# Move a file to Rejected
mv vault/Pending_Approval/some_file.md vault/Rejected/some_file.md
```

---

## Configuration

### Approval Thresholds

Edit `vault/Company_Handbook.md` to change:
- Auto-approve amounts
- Required approval types

### Watch Interval

Edit `watchers/filesystem_watcher.py`:
```python
check_interval = 60  # seconds
```

---

## API Keys & Credentials

Store in `.env` file (add to `.gitignore`):

```bash
# Gmail API
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret

# Social Media (future)
LINKEDIN_API_KEY=your_key
TWITTER_API_KEY=your_key
```

---

## Next Steps (Silver Tier)

To upgrade to Silver:
1. Add Gmail watcher script
2. Add WhatsApp watcher (optional)
3. Set up MCP server for email
4. Add cron scheduling
5. LinkedIn integration

---

## Troubleshooting

### Watcher not detecting files?
- Check the log: `vault/Logs/watcher_YYYY-MM-DD.log`
- Ensure folder path is correct
- Check file permissions

### Dashboard not updating?
- Run orchestrator in a separate terminal
- Check: `vault/Logs/orchestrator_YYYY-MM-DD.log`

### Files not moving?
- Check folder permissions
- Ensure no duplicate filenames

---

## Credits

- Built with OpenClaw
- Based on Panaversity Hackathon 2026 spec
- Architecture: Claude Code + Obsidian pattern

---

## License

For educational use - Panaversity Hackathon 2026

---

*AI Employee v0.1 (Bronze Tier)*
