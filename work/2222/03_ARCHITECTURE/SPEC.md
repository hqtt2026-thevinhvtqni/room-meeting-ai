# SPEC — ROOM-HOP Agent View

## State machine
Work status: pinned | needs_you | working | unread | recent | older | done
Participant status: working | waiting_approval | waiting_peer | reviewing | done | blocked
Timeline event status: done | current | pending_approval | returned | planned

## API qua MCP gateway
- agent_view.list(filter?, query?)
- agent_view.detail(work_id)
- agent_view.approve(work_id, actor="Anh Vinh")
- agent_view.reject(work_id, reason, actor="Anh Vinh")
- agent_view.detach(client_id)
- agent_view.attach(client_id)
- agent_view.progress(work_id, ai, percent)

## Evidence
Mọi approve/reject/progress đều append timeline event có timestamp ISO8601 + actor.

## Storage
Qua Adapter tới Google Drive. Core không gọi Drive trực tiếp.
