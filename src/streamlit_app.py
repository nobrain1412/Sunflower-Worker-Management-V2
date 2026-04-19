from __future__ import annotations

from io import BytesIO
from datetime import date

import pandas as pd
import streamlit as st

from src.config import settings
from src.services.ocr_service import CCCDOCRService
from src.services.sheets_repository import create_repository
from src.services.validators import is_valid_id_number, normalize_spaces, parse_date_text

st.set_page_config(page_title=settings.app_name, layout="wide")

repo = create_repository()
ocr_service = CCCDOCRService()

ROLE_LABELS = {
    "admin": "Admin",
    "hr": "HR",
    "accountant": "Accountant",
    "viewer": "Viewer",
}

ROLE_PERMISSIONS = {
    "admin": {"view_dashboard", "view_workers", "create_workers", "view_expenses", "create_expenses"},
    "hr": {"view_dashboard", "view_workers", "create_workers", "view_expenses"},
    "accountant": {"view_dashboard", "view_workers", "view_expenses", "create_expenses"},
    "viewer": {"view_dashboard", "view_workers", "view_expenses"},
}


def _has_perm(role: str, perm: str) -> bool:
    return perm in ROLE_PERMISSIONS.get(role, set())


def _to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def _to_excel_bytes(df: pd.DataFrame, sheet_name: str) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return output.getvalue()

st.markdown(
    """
    <style>
        .app-header {
            border: 1px solid #2f3d57;
            border-radius: 12px;
            padding: 14px 18px;
            margin-bottom: 18px;
            background: #111827;
        }
        .metric-card {
            border: 1px solid #253047;
            border-radius: 10px;
            padding: 10px 12px;
            background: #0f172a;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

if "is_authed" not in st.session_state:
    st.session_state.is_authed = not (bool(settings.streamlit_password) or bool(settings.app_users))
if "auth_user" not in st.session_state:
    st.session_state.auth_user = "local-admin" if st.session_state.is_authed else ""
if "auth_role" not in st.session_state:
    st.session_state.auth_role = "admin" if st.session_state.is_authed else "viewer"
if "ocr_fields" not in st.session_state:
    st.session_state.ocr_fields = {"full_name": "", "id_number": "", "dob": "", "address": ""}

with st.sidebar:
    st.header("SWM Console")
    st.caption(f"Mode: {settings.sheets_mode}")
    st.caption(f"OCR enabled: {ocr_service.enabled}")

    if not st.session_state.is_authed:
        if settings.app_users:
            with st.form("login_form_users"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                login = st.form_submit_button("Dang nhap")
            if login:
                matched = next(
                    (
                        user
                        for user in settings.app_users
                        if user.username == username.strip() and user.password == password
                    ),
                    None,
                )
                if matched:
                    st.session_state.is_authed = True
                    st.session_state.auth_user = matched.username
                    st.session_state.auth_role = matched.role
                    st.success("Dang nhap thanh cong.")
                else:
                    st.error("Sai username hoac mat khau.")
        elif settings.streamlit_password:
            with st.form("login_form_password"):
                password = st.text_input("Password", type="password")
                login = st.form_submit_button("Dang nhap")
            if login:
                if password == settings.streamlit_password:
                    st.session_state.is_authed = True
                    st.session_state.auth_user = "single-user"
                    st.session_state.auth_role = "admin"
                    st.success("Dang nhap thanh cong.")
                else:
                    st.error("Sai mat khau.")

    page_options = []
    role = st.session_state.auth_role
    if _has_perm(role, "view_dashboard"):
        page_options.append("Dashboard")
    if _has_perm(role, "view_workers"):
        page_options.append("Cong nhan")
    if _has_perm(role, "view_expenses"):
        page_options.append("Chi tieu")

    page = st.radio("Dieu huong", page_options if page_options else ["Dashboard"], disabled=not st.session_state.is_authed)
    if st.session_state.is_authed and st.button("Dang xuat"):
        st.session_state.is_authed = False
        st.session_state.auth_user = ""
        st.session_state.auth_role = "viewer"

if not st.session_state.is_authed:
    st.title(settings.app_name)
    st.info("Nhap mat khau o sidebar de su dung he thong.")
    st.stop()

workers = repo.list_workers()
expenses = repo.list_expenses()
role = st.session_state.auth_role

st.markdown(
    f"<div class='app-header'><h2>{settings.app_name}</h2><div>User: {st.session_state.auth_user} | Role: {ROLE_LABELS.get(role, role)}</div></div>",
    unsafe_allow_html=True,
)

if page == "Dashboard":
    total_expense = sum(float(item.get("amount", 0) or 0) for item in expenses)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("<div class='metric-card'>Tong cong nhan</div>", unsafe_allow_html=True)
        st.metric("Workers", len(workers))
    with col2:
        st.markdown("<div class='metric-card'>Tong giao dich chi</div>", unsafe_allow_html=True)
        st.metric("Expenses", len(expenses))
    with col3:
        st.markdown("<div class='metric-card'>Tong so tien chi</div>", unsafe_allow_html=True)
        st.metric("VND", f"{total_expense:,.0f}")

    workers_df = pd.DataFrame(workers)
    expenses_df = pd.DataFrame(expenses)

    st.subheader("Cong nhan moi nhat")
    st.dataframe(workers_df.tail(10) if not workers_df.empty else pd.DataFrame(), use_container_width=True)

    st.subheader("Chi tieu moi nhat")
    st.dataframe(expenses_df.tail(10) if not expenses_df.empty else pd.DataFrame(), use_container_width=True)

elif page == "Cong nhan":
    if _has_perm(role, "create_workers"):
        st.subheader("Them cong nhan")
        upload = st.file_uploader("Upload anh CCCD", type=["png", "jpg", "jpeg"], key="cccd_upload")
        if upload is not None and st.button("Doc OCR", type="secondary"):
            result = ocr_service.extract_from_image(upload.getvalue())
            if result.fields:
                st.session_state.ocr_fields = {**st.session_state.ocr_fields, **result.fields}
                st.success(f"OCR done. Confidence: {result.confidence}")
            else:
                st.warning("OCR chua tra ve du lieu. Ban co the nhap tay.")

        with st.form("worker_form", clear_on_submit=True):
            full_name = st.text_input("Ho va ten", value=st.session_state.ocr_fields.get("full_name", ""))
            id_number = st.text_input("So CCCD (12 so)", value=st.session_state.ocr_fields.get("id_number", ""))
            dob = st.text_input(
                "Ngay sinh (dd/mm/yyyy hoac yyyy-mm-dd)", value=st.session_state.ocr_fields.get("dob", "")
            )
            address = st.text_area("Dia chi", value=st.session_state.ocr_fields.get("address", ""))
            submitted = st.form_submit_button("Luu cong nhan", type="primary")

            if submitted:
                normalized_name = normalize_spaces(full_name)
                normalized_id = normalize_spaces(id_number)
                normalized_dob = parse_date_text(dob) if dob else ""
                normalized_address = normalize_spaces(address)

                if not normalized_name:
                    st.error("Ho ten la bat buoc.")
                elif not is_valid_id_number(normalized_id):
                    st.error("So CCCD phai gom dung 12 chu so.")
                elif dob and not normalized_dob:
                    st.error("Ngay sinh khong hop le.")
                else:
                    created = repo.add_worker(
                        {
                            "full_name": normalized_name,
                            "id_number": normalized_id,
                            "dob": normalized_dob or "",
                            "address": normalized_address,
                        },
                        source="web",
                    )
                    st.success(f"Da tao cong nhan: {created['worker_id']}")
                    st.session_state.ocr_fields = {"full_name": "", "id_number": "", "dob": "", "address": ""}
    else:
        st.info("Role hien tai chi co quyen xem du lieu cong nhan.")

    st.subheader("Danh sach cong nhan")
    workers_df = pd.DataFrame(workers) if workers else pd.DataFrame()
    query = st.text_input("Tim theo ten/CCCD", key="worker_search")
    if not workers_df.empty and query.strip():
        q = query.strip().lower()
        workers_df = workers_df[
            workers_df["full_name"].astype(str).str.lower().str.contains(q)
            | workers_df["id_number"].astype(str).str.contains(q)
        ]
    st.dataframe(workers_df, use_container_width=True)

    if not workers_df.empty:
        col_a, col_b = st.columns(2)
        with col_a:
            st.download_button(
                "Export Workers CSV",
                data=_to_csv_bytes(workers_df),
                file_name="workers.csv",
                mime="text/csv",
            )
        with col_b:
            st.download_button(
                "Export Workers Excel",
                data=_to_excel_bytes(workers_df, "Workers"),
                file_name="workers.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

else:
    if _has_perm(role, "create_expenses"):
        st.subheader("Them chi tieu")
        worker_ids = [w["worker_id"] for w in workers]

        with st.form("expense_form", clear_on_submit=True):
            worker_id = st.selectbox("Worker ID", options=worker_ids if worker_ids else [""])
            category = st.text_input("Danh muc", placeholder="xang xe / vat tu / luong tam ung ...")
            amount = st.number_input("So tien", min_value=0.0, value=0.0, step=1000.0)
            note = st.text_area("Ghi chu")
            expense_date = st.date_input("Ngay chi", value=date.today())
            submitted = st.form_submit_button("Luu chi tieu", type="primary")

            if submitted:
                if not worker_id:
                    st.error("Vui long tao cong nhan truoc khi nhap chi tieu.")
                elif not normalize_spaces(category):
                    st.error("Danh muc la bat buoc.")
                else:
                    created = repo.add_expense(
                        {
                            "worker_id": worker_id,
                            "category": normalize_spaces(category),
                            "amount": float(amount),
                            "note": normalize_spaces(note),
                            "expense_date": expense_date.strftime("%Y-%m-%d"),
                        },
                        source="web",
                    )
                    st.success(f"Da tao chi tieu: {created['expense_id']}")
    else:
        st.info("Role hien tai chi co quyen xem du lieu chi tieu.")

    st.subheader("Danh sach chi tieu")
    expenses_df = pd.DataFrame(expenses) if expenses else pd.DataFrame()
    if not expenses_df.empty:
        col1, col2, col3 = st.columns(3)
        with col1:
            cat_filter = st.selectbox("Loc danh muc", ["Tat ca"] + sorted(expenses_df["category"].astype(str).unique()))
        with col2:
            from_date = st.date_input("Tu ngay", value=date(2000, 1, 1), key="from_date")
        with col3:
            to_date = st.date_input("Den ngay", value=date.today(), key="to_date")

        filtered = expenses_df.copy()
        filtered["expense_date"] = pd.to_datetime(filtered["expense_date"], errors="coerce")
        if cat_filter != "Tat ca":
            filtered = filtered[filtered["category"] == cat_filter]
        filtered = filtered[
            (filtered["expense_date"].dt.date >= from_date) & (filtered["expense_date"].dt.date <= to_date)
        ]
        st.dataframe(filtered, use_container_width=True)

        col_a, col_b = st.columns(2)
        with col_a:
            st.download_button(
                "Export Expenses CSV",
                data=_to_csv_bytes(filtered),
                file_name="expenses.csv",
                mime="text/csv",
            )
        with col_b:
            st.download_button(
                "Export Expenses Excel",
                data=_to_excel_bytes(filtered, "Expenses"),
                file_name="expenses.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
    else:
        st.dataframe(pd.DataFrame(), use_container_width=True)
