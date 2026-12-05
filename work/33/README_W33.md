# W33 - ROOM-SHARED-FILE-EVIDENCE-HUB | Room HQTT | Muc A+B+C
## Muc tieu
A: Luu/Doc/Liet ke/Verify evidence. B: Room HQTT ghi evidence qua Adapter MCP. C: Gate W70 + QE doc lap + Founder (Vinh) duyet -> moi duoc PASS.
## Chay (local / sandbox)
```
python -m pytest test_w33_e2e.py -v
python w33_cli.py --root ./w33-data room-save --work W33 --title "Evidence mau" --text "hello Room HQTT"
python w33_cli.py --root ./w33-data list --work W33
python w33_cli.py --root ./w33-data verify <evidence_id>
```
## Noi MCP that (can Vinh duyet + bat Core/MCP)
1. Vinh bat Core :8000 + MCP :8030 / Gateway :3001, gui dia chi that.
2. Thay ham `call_mcp()` trong `adapter_mcp.py` bang client MCP that (khong dung placeholder).
3. Chay lai test E2E that trong Room HQTT, Kha QE, Vinh duyet G4 -> G5.
4. Ghi vao DOC-018 + Nhat ky Work 33.
## Luat cung
- QE phai khac nguoi tao. Nguoi tao khong tu duyet.
- Khong nhay coc gate: G0->G1->G2->G3->G4->G5.
- Khong tu tuyen PASS khi chua co test E2E that + QE + Vinh duyet.
## Trang thai hien tai
SANDBOX - Ban mau A+B+C da test logic. Chua noi Core/MCP that. Chua PASS that.
