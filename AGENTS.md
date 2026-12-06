# AGENTS.md — Quy Ước Làm Việc Trên Repo LibraFlow

## 1. Cấu trúc tổng thể
- `backend/`: Python 3.13 + FastAPI + SQLite (`sqlite3`).
- `frontend/`: Next.js (App Router) + TypeScript + Tailwind CSS.
- `scripts/`: Script kiểm tra hệ thống khi chạy (`healthcheck.py`).
- `docs/`: Kế hoạch, phân công, quy ước code, API spec, hướng dẫn xử lý lỗi.
- `.github/skills/`: Bộ skill chuẩn của dự án (xem [SKILL.md](SKILL.md)).

## 2. Quy tắc bắt buộc
- **Không commit `.env`, `.env.local`, `data/library.db`, `node_modules/`, `__pycache__/`.**
- Mọi thay đổi API giữa Backend và Frontend phải khớp với [docs/API_SPEC.md](docs/API_SPEC.md).
- Mọi code mới phải tuân theo [docs/CODING_CONVENTIONS.md](docs/CODING_CONVENTIONS.md).
- Trước khi push lên `main`, chạy kiểm tra:
  - Backend: `python -m compileall backend` và `python -m unittest discover -s backend/tests -v`
  - Frontend: `npm run lint` và `npm run build` (trong `frontend/`)
- Dùng tiếng Việt cho thông báo lỗi trả về cho người dùng và giao diện UI.
