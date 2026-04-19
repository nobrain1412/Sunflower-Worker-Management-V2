# Huong dan khoi chay bo agent

Tai lieu nay giup ban giao task cho tung agent dung thu tu de dat MVP nhanh.

## 1) Chuan bi input chung
- Muc tieu du an: quan ly cong nhan + chi tieu.
- Tech stack: Streamlit, Google Sheets, EasyOCR, Telegram bot.
- Constraint: uu tien MVP, de deploy, de van hanh.
- Tai lieu lien quan:
  - `agents/agents.yaml`
  - `docs/implementation-plan.md`

## 2) Thu tu goi agent
1. Goi `a1_product_analyst` va `a2_solution_architect` song song.
2. Khi co schema/data contract, goi song song:
   - `a5_sheets_data_engineer`
   - `a3_ocr_engineer`
   - `a4_streamlit_engineer`
3. Goi `a6_telegram_bot_engineer` sau khi data layer on dinh.
4. Cuoi cung goi `a7_qa_security_release`.

## 3) Prompt mau cho tung agent

### a1_product_analyst
```
Muc tieu: Chot nghiep vu MVP quan ly cong nhan va nhap chi tieu.
Can ban giao:
1) User flow day du cho web va telegram
2) Validation rule bat buoc
3) Acceptance criteria co the test
Ngu canh: Streamlit + Google Sheets + EasyOCR + Telegram
```

### a2_solution_architect
```
Thiet ke kien truc MVP va data contract.
Can ban giao:
1) So do module
2) Schema chi tiet cho Workers/Expenses/AuditLog
3) Quy tac retry, logging, backup
Khong mo rong qua pham vi MVP.
```

### a3_ocr_engineer
```
Xay OCR service cho CCCD bang EasyOCR.
Can ban giao:
1) Tien xu ly anh + OCR + mapping field
2) Confidence score va fallback verify
3) Unit test voi anh mau
```

### a4_streamlit_engineer
```
Xay app Streamlit cho CRUD cong nhan va duyet OCR.
Can ban giao:
1) Form them cong nhan + upload CCCD
2) Man hinh xac nhan OCR truoc khi luu
3) Trang list/tim kiem cong nhan va chi tieu
```

### a5_sheets_data_engineer
```
Xay data access layer cho Google Sheets.
Can ban giao:
1) CRUD workers/expenses/audit log
2) Init schema script
3) Retry + tranh ghi de du lieu
```

### a6_telegram_bot_engineer
```
Xay Telegram bot nhap lieu.
Can ban giao:
1) /add_worker /add_expense /cancel
2) Conversation flow co xac nhan cuoi
3) Ghi data qua layer chung, khong viet truc tiep
```

### a7_qa_security_release
```
Kiem thu E2E va chot release.
Can ban giao:
1) Test report
2) Risk bao mat va secret handling
3) Release checklist + rollback plan
```

## 4) Quy tac review output
- Output nao khong co test case -> tra lai agent.
- Output nao thay doi schema -> bat buoc architect duyet lai.
- Loi P0/P1 phai fix truoc khi cho phep pilot.

## 5) Moc phe duyet
- Gate 1: Chot BRD + architecture.
- Gate 2: Web + OCR + Sheets chay E2E.
- Gate 3: Telegram bot ghi du lieu dung.
- Gate 4: QA sign-off va release.
