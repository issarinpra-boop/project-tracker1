import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="ระบบติดตามโครงการ งป.70",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- ปรับสไตล์มินิมอล + รองรับมือถือ ----------
st.markdown("""
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 100%;}
    div[data-testid="stMetric"] {
        background: #f8f9fa; border-radius: 12px; padding: 14px 16px;
        border-left: 5px solid #1f77b4;
    }
    table td {font-size: 0.9rem;}
</style>
""", unsafe_allow_html=True)

st.title("📊 ระบบติดตามโครงการและงบประมาณ บก.ทท. ปีงบฯ 2570")
st.caption("อัปโหลดไฟล์ Excel โครงสร้างตารางราบ (ลำดับ | ชื่อโครงการ | หน่วยงาน | วงเงิน | สถานะ | หมายเหตุ)")

# ---------- 1. File Uploader ----------
uploaded = st.file_uploader(
    "📎 เลือกไฟล์ Excel (.xlsx)",
    type=["xlsx"],
    accept_multiple_files=False,
)

if uploaded is None:
    st.info("⬆️ กรุณาอัปโหลดไฟล์ Excel เพื่อเริ่มใช้งานแดชบอร์ด")
    st.stop()

try:
    df = pd.read_excel(uploaded)
except Exception as e:
    st.error(f"อ่านไฟล์ไม่สำเร็จ: {e}")
    st.stop()

if df.empty:
    st.error("ไฟล์ว่างเปล่า ไม่มีข้อมูล")
    st.stop()

# ---------- ตรวจหาคอลัมน์อัตโนมัติ ----------
def find_col(keywords):
    for c in df.columns:
        if any(k in str(c) for k in keywords):
            return c
    return None

col_name = find_col(["ชื่อโครงการ", "ชื่องาน", "งาน", "ชื่อ"]) or df.columns[1]
col_unit = find_col(["หน่วย"]) or df.columns[2]
col_amt  = find_col(["วงเงิน", "งบ"]) or df.columns[3]
col_stat = find_col(["สถานะ"]) or df.columns[4]
col_note = find_col(["หมายเหตุ", "ปัญหา", "Note"])

df["_ชื่อ"] = df[col_name].astype(str)
# แปลงหน่วยงานเป็น String ป้องกัน Type Error
df["_หน่วย"] = df[col_unit].fillna("-").astype(str).str.strip()
df["_สถานะ"] = df[col_stat].fillna("").astype(str).str.strip() if col_stat else ""

# แปลงวงเงินเป็นตัวเลข (รองรับลูกน้ำ / ข้อความ)
df["_วงเงิน"] = (
    pd.to_numeric(
        df[col_amt].astype(str).str.replace(",", "").str.extract(r"([\d]+\.?\d*)")[0],
        errors="coerce",
    ).fillna(0)
)
df["_หมายเหตุ"] = df[col_note].fillna("").astype(str).str.strip() if col_note else ""
df = df[df["_ชื่อ"].str.strip().isin(["", "nan"]) == False].reset_index(drop=True)

# ---------- แปลงสถานะให้เป็นมาตรฐาน 1-5 อัตโนมัติ ----------
STATUS_ORDER = [
    "1. เตรียมการ", "2. ตรวจเอกสาร", "3. รออนุมัติแผน",
    "4. ลงนามแล้ว", "5. อนุมัติแล้ว",
]

def normalize_status(s):
    s = str(s).strip()
    if s.startswith(("1", "เตรียม", "หน่วยดำเนิน", "draft", "Draft")):
        return "1. เตรียมการ"
    if s.startswith(("2", "ตรวจ")):
        return "2. ตรวจเอกสาร"
    if s.startswith(("3", "รอ", "เสนอ")):
        return "3. รออนุมัติแผน"
    if s.startswith(("4", "ลงนาม", "นำเรียน")):
        return "4. ลงนามแล้ว"
    if s.startswith(("5", "อนุมัติ")):
        return "5. อนุมัติแล้ว"
    return "1. เตรียมการ"

df["_สถานะ"] = df["_สถานะ"].apply(normalize_status)

# ---------- 2. Interactive Filters (แปลงข้อมูลเป็น String ทั้งหมดก่อน sorted) ----------
units = ["ทั้งหมด"] + sorted([str(x) for x in df["_หน่วย"].unique().tolist() if x and x != "nan"])
c1, c2, c3 = st.columns([2, 2, 2])
with c1:
    sel_unit = st.selectbox("🏛️ หน่วยงาน", units)
with c2:
    sel_status = st.selectbox("📌 สถานะ", ["ทั้งหมด"] + STATUS_ORDER)
with c3:
    keyword = st.text_input("🔍 ค้นหาชื่อโครงการ/หมายเหตุ", "")

view = df.copy()
if sel_unit != "ทั้งหมด":
    view = view[view["_หน่วย"] == sel_unit]
if sel_status != "ทั้งหมด":
    view = view[view["_สถานะ"] == sel_status]
if keyword:
    mask = view["_ชื่อ"].str.contains(keyword, na=False) | view["_หมายเหตุ"].str.contains(keyword, na=False)
    view = view[mask]

st.divider()

# ---------- 3. KPI Strip ----------
total_amt = view["_วงเงิน"].sum()
approved = view[view["_สถานะ"] == "5. อนุมัติแล้ว"]

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("💰 วงเงินรวม (บาท)", f"{total_amt:,.0f}")
with k2:
    st.metric("📋 จำนวนงาน", f"{len(view):,}")
with k3:
    st.metric("✅ อนุมัติแล้ว", f"{len(approved):,} งาน / {approved['_วงเงิน'].sum():,.0f} ฿")
with k4:
    st.metric("⏳ ยังไม่ผ่านอนุมัติ", f"{len(view) - len(approved):,} งาน")

st.divider()

# ---------- 4. Visualizations ----------
t1, t2 = st.tabs(["📈 ตามขั้นตอน (Funnel)", "🏛️ ตามหน่วยงาน"])

with t1:
    if len(view) == 0:
        st.warning("ไม่มีข้อมูลตรงกับตัวกรองที่เลือก")
    else:
        g = view.groupby("_สถานะ").agg(
            จำนวนงาน=("_ชื่อ", "count"), วงเงิน=("_วงเงิน", "sum"),
        ).reindex(STATUS_ORDER).fillna(0)
        st.bar_chart(g[["จำนวนงาน"]], horizontal=True)
        st.bar_chart(g[["วงเงิน"]], horizontal=True)
        st.dataframe(g, use_container_width=True)

with t2:
    if len(view) == 0:
        st.warning("ไม่มีข้อมูลตรงกับตัวกรองที่เลือก")
    else:
        g2 = view.groupby("_หน่วย").agg(
            จำนวนงาน=("_ชื่อ", "count"), วงเงิน=("_วงเงิน", "sum"),
        ).sort_values("วงเงิน", ascending=False)
        st.bar_chart(g2[["วงเงิน"]], horizontal=True)
        st.dataframe(g2, use_container_width=True)

st.divider()

# ---------- 5. Issue Log Table ----------
st.subheader("🚨 รายการต้องติดตาม (มีปัญหา/หมายเหตุ)")

issue = view[view["_หมายเหตุ"].str.strip() != ""].copy()
if issue.empty:
    st.success("✅ ไม่พบรายการที่มีหมายเหตุปัญหาในข้อมูลที่กรองอยู่")
else:
    issue_out = issue[["_ชื่อ", "_หน่วย", "_สถานะ", "_วงเงิน", "_หมายเหตุ"]].copy()
    issue_out.columns = ["ชื่องาน", "หน่วย", "สถานะ", "วงเงิน (บาท)", "หมายเหตุ/ปัญหา"]
    st.dataframe(issue_out, use_container_width=True, height=400)
    st.caption(f"พบ {len(issue_out)} รายการที่มีหมายเหตุปัญหา")
