# Ke hoach trien khai du an SWM HR WebApp

## 1) Muc tieu
- Quan ly thong tin cong nhan tren webapp Streamlit.
- Tu dong doc thong tin CCCD bang EasyOCR de giam nhap tay.
- Su dung Google Sheets lam database van hanh nhe.
- Bo sung Telegram bot de nhap chi tieu va them cong nhan nhanh.

## 2) Pham vi MVP
- Web:
  - Dang nhap co ban (password hoac allowlist user).
  - CRUD cong nhan.
  - Upload CCCD -> OCR -> nguoi dung xac nhan -> luu Sheets.
  - Danh sach chi tieu co tim kiem theo ngay/nguoi lap.
- Telegram:
  - `/add_worker` (nhap nhanh + xac nhan)
  - `/add_expense` (danh muc, so tien, ghi chu, ngay)
  - `/cancel` de huy luong dang nhap.
- Data:
  - Sheet `Workers`, `Expenses`, `AuditLog`.
  - Co cot `created_at`, `updated_at`, `source` (web/telegram).

## 3) Ke hoach theo giai doan

### Giai doan 0 - Khoi tao (0.5 ngay)
- Tao repo + cau truc thu muc.
- Tao service account Google va cap quyen sheet.
- Quan ly secret bang `.env` (khong commit).
- Deliverable: project chay duoc skeleton Streamlit.

### Giai doan 1 - Chot nghiep vu + kien truc (1 ngay)
- Agent a1 + a2 lam viec song song.
- Chot data contract va validation rule.
- Deliverable: BRD nhe + architecture doc + schema sheet.

### Giai doan 2 - Trien khai cot loi (2-3 ngay)
- Agent a5 lam data layer truoc.
- Agent a3 tao OCR pipeline voi bo anh test.
- Agent a4 tao form Streamlit va tich hop OCR + Sheets.
- Deliverable: them cong nhan qua web va OCR hoat dong.

### Giai doan 3 - Telegram bot (1-1.5 ngay)
- Agent a6 dung chung data layer.
- Hoan thien conversation flow + role check.
- Deliverable: ghi chi tieu va them cong nhan qua Telegram.

### Giai doan 4 - QA, bao mat, release (1 ngay)
- Agent a7 chay test E2E + security checklist.
- Sua loi quan trong, chot release note.
- Deliverable: ban MVP san sang su dung noi bo.

## 4) Phan cong agent
- Danh sach chi tiet nam trong `agents/agents.yaml`.
- Dieu phoi chinh: `release_orchestrator`.
- Quy tac:
  - Moi agent tao PR rieng.
  - Bat buoc test qua truoc khi merge.
  - Khong thay doi data contract khi chua duoc architect approve.

## 5) Rui ro va giam thieu
- OCR sai do chat luong anh:
  - Giai phap: preprocessing + man xac nhan thu cong.
- Gioi han API Google Sheets:
  - Giai phap: batch write + retry exponential backoff.
- Telegram input sai format:
  - Giai phap: buoc xac nhan truoc khi commit du lieu.
- Lo token:
  - Giai phap: dung env secret + rotate key theo ky.

## 6) KPI nghiem thu MVP
- 95% giao dich nhap lieu khong can sua sau khi luu.
- 90% ban ghi OCR CCCD dung cac truong chinh.
- Uptime app gio hanh chinh >= 99%.
- Khong co su co mat du lieu sau 2 tuan pilot.

## 7) Checklist bat dau ngay
- Tao Google Sheet va cac tab `Workers`, `Expenses`, `AuditLog`.
- Tao Telegram bot token va cho vao `.env`.
- Thu nghiem 20 anh CCCD mau de benchmark OCR.
- Chay smoke test web + bot truoc khi onboarding user.
