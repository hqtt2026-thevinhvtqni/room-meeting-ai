# Import record — Mê Video Workflow

- Work: 29 — HQTT AI Video Studio.
- Provenance: user-supplied archive `work-video-workflow (1).zip`, described by the user as the prototype built by Mê.
- Imported as an isolated source snapshot. No existing Work 29 source was overwritten or merged.
- Original archive SHA-256: `ab21e5d521b1fe0ea084e53dc6d71d60240bb7cd4fdda5f3a50e9f19ed30c66b`.
- Included: README, example config, source modules, workflow JSON, test, evidence JSON files and the input PNG fixture.
- Excluded: generated `__pycache__/*.pyc` bytecode only.
- Not included in archive: referenced output MP4 files; therefore historical DONE evidence cannot be independently verified from this archive.
- Initial source inspection: FFmpeg path only creates camera zoom/pan motion; `prompt_motion` is recorded but not used to animate subject motion. ComfyUI/Wan path is a placeholder and deliberately raises an error. MCP functions are not registered with the ROOM-HOP gateway. Job state is in-memory.
- Known historical failure evidence: FFmpeg reported `Unknown encoder 'libx264'`; this failure record is preserved as supplied.
- Next step: compare and selectively port capabilities into `29/src/video_studio`; do not wire MCP or enable paid/provider calls until existing Work 29 gates and contracts are satisfied.
- Import is source preservation only, not runtime PASS or product acceptance.
