---
name: ai-employee
description: Personal AI Employee that monitors folders and processes tasks autonomously using OpenClaw. Use when files appear in the Needs_Action folder or when the filesystem watcher triggers new tasks.
disable-model-invocation: false
user-invocable: true
license: MIT
compatibility: Requires Python 3.13+, watchdog library, and OpenClaw
metadata:
  author: tayyaba-akbar
  version: 0.1.0
  tier: bronze
---

# AI Employee

## Instructions

This skill enables OpenClaw to function as a Personal AI Employee that processes tasks from an Obsidian-style vault folder structure.

### 1. Check for New Items
- Scan `vault/Needs_Action/` for new files
- Scan `vault/Pending_Approval/` for approval requests
- Read `vault/Company_Handbook.md` for rules and thresholds

### 2. Process Each Task
For each file in Needs_Action:
1. Read the file content completely
2. Analyze the task type from frontmatter (`type:` field)
3. Determine required action based on Company_Handbook.md rules
4. Create a plan in `vault/Plans/<filename_plan>.md`
5. If action requires approval (see Company_Handbook.md), move to Pending_Approval
6. If auto-approved, execute and move to Done

### 3. Approval Workflow
For actions requiring approval:
- Create file in `vault/Pending_Approval/`
- Wait for user to manually move file to `Approved/` or `Rejected/`
- If approved: execute action, log to `vault/Logs/`, move to Done
- If rejected: log rejection, move to `vault/Rejected/`

### 4. Completion
- After execution, move task file to `vault/Done/`
- Update `vault/Dashboard.md` with current status counts

### 5. Dashboard Update
After each action, read and update Dashboard.md with:
- Current Needs_Action count
- Pending_Approval count
- Recent activity (last 3 actions)

## Examples

### Example 1: Processing a new task file
```
User drops "invoice_task.md" in Needs_Action/
→ Read the file
→ Check type (email/payment/task)
→ Check Company_Handbook for approval rules
→ Create plan in Plans/
→ Move to Pending_Approval (if needed)
```

### Example 2: Handling approval
```
User moves file from Pending_Approval to Approved/
→ Execute the action
→ Log to Logs/
→ Move file to Done/
→ Update Dashboard
```

## Guidelines

- Always check Company_Handbook.md first for rules
- Never auto-approve payment or social media actions
- Log every action to vault/Logs/
- Update Dashboard.md after every state change
- Use exact file paths as specified in vault structure
- Support file types: email, file_drop, task, payment, social_post
