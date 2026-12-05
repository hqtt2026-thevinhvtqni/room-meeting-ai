"""W33 CLI - sandbox."""
import argparse, json
from pathlib import Path
from w33_store import EvidenceStore
from adapter_mcp import RoomAdapter
from gate_w70 import move_gate, can_pass

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root", default="./w33-data")
    sub=p.add_subparsers(dest="cmd", required=True)
    s1=sub.add_parser("save"); s1.add_argument("--work", required=True); s1.add_argument("--title", required=True); s1.add_argument("--text"); s1.add_argument("--file"); s1.add_argument("--author", default="Vinh")
    s2=sub.add_parser("list"); s2.add_argument("--work")
    s3=sub.add_parser("verify"); s3.add_argument("eid")
    s4=sub.add_parser("room-save"); s4.add_argument("--work", required=True); s4.add_argument("--title", required=True); s4.add_argument("--text"); s4.add_argument("--author", default="Vinh")
    s5=sub.add_parser("gate"); s5.add_argument("eid"); s5.add_argument("--to", required=True); s5.add_argument("--actor", required=True); s5.add_argument("--qe"); s5.add_argument("--founder", action="store_true"); s5.add_argument("--note", default="")
    args=p.parse_args()
    store=EvidenceStore(args.root)
    if args.cmd=="save":
        m=store.save(work_id=args.work, title=args.title, content=args.text, source_path=args.file, author=args.author)
        print(json.dumps(m, ensure_ascii=False, indent=2))
    elif args.cmd=="list":
        print(json.dumps(store.list(args.work), ensure_ascii=False, indent=2))
    elif args.cmd=="verify":
        print(json.dumps(store.verify(args.eid), ensure_ascii=False, indent=2))
    elif args.cmd=="room-save":
        a=RoomAdapter(store)
        r=a.save_from_room(work_id=args.work, title=args.title, content=args.text, author=args.author)
        print(json.dumps(r, ensure_ascii=False, indent=2))
    elif args.cmd=="gate":
        m=move_gate(store, args.eid, actor=args.actor, to_gate=args.to, qe_verdict=args.qe, founder_confirm=args.founder, note=args.note)
        print(json.dumps({"meta":m, "can_pass":can_pass(m)}, ensure_ascii=False, indent=2))

if __name__=="__main__":
    main()
