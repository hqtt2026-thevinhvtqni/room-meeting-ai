# WORK: VIDEO-WORKFLOW

Workflow tao video 10s tu 1 anh tinh cho ROOM-HOP.

## Chay thu ngay (khong can GPU)
```bash
python src/main.py --image input.jpg --motion "robot vay tay" --camera zoom_in --duration 10 --ratio 9:16 --out output.mp4
```
Engine mac dinh `ffmpeg` tao chuyen dong camera that (zoom/lia) de kiem chung toan luong E2E.
Khi co ComfyUI + Wan, doi config engine=comfyui, workflow_runner se gui workflow.json qua API ComfyUI.

## Kien truc
Room -> Core (job) -> MCP tool -> workflow_runner -> engine (ffmpeg/comfyui) -> Adapter luu Drive -> Core cap nhat trang thai.
Workflow khong goi Drive truc tiep.
