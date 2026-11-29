import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="ระบบติดตามโครงการ งป.70",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 100%;}
    div[data-testid="stMetric"] {
        background: #f8f9fa; border-radius: 12px; padding: 14px 16px;
        border-left: 5px solid #1f77b4;
    }
</style>
""", unsafe_allow_html=True)

st.title("📊 ระบบติดตามโครงการและงบประมาณ บก.ทท. ปีงบฯ 2570")
st.caption("ระบบแดชบอร์ดติดตามโครงการอัตโนมัติ รองรับโครงสร้างรายงานทางการ")

uploaded = st.file_uploader(
    "📎 อัปโหลดไฟล์ Excel งป.70 (.xlsx)",
    type=["xlsx"],
    accept_multiple_files=False,
)

if uploaded is None:
    st.info("⬆️ กรุณาอัปโหลดไฟล์ Excel ของโครงการเพื่อเริ่มต้นใช้งาน")
    st.stop()

@st.cache_data
def load_data(file):
    # อ่านชีตแรกและข้ามแถวหัวรายงานด้านบน (Header อยู่แถวที่ 1 ตามโครงสร้างจริง)
    df = pd.read_excel(file, sheet_name=0, header=1)
    return df

try:
    df_raw = load_data(uploaded)
except Exception as e:
    st.error(f"เกิดข้อผิดพลาดในการอ่านไฟล์: {e}")
    st.stop()

if df_raw.empty:
    st.error("ไฟล์ Excel ไม่มีข้อมูล")
    st.stop()

# ทำความสะอาดชื่อคอลัมน์และตัดแถวว่างหัวตาราง
df_raw.columns = [str(c).strip() for c in df_raw.columns]

# ค้นหาคอลัมน์สำคัญตามชื่อหัวตารางจริง
cols = list(df_raw.columns)
def get_col(keywords):
    for idx, c in enumerate(cols):
        if any(k in c for k in keywords):
            return c
    return None

c_no = get_col(["ลำดับ"]) or cols[0]
c_name = get_col(["ชื่องานโครงการ", "ชื่องาน", "โครงการ"]) or cols[1]
c_unit = get_col(["หน่วย"]) or cols[2]
c_amt = get_col(["วงเงิน"]) or (cols[8] if len(cols) > 8 else cols[3])
c_note = get_col(["หมายเหตุ"]) or (cols[15] if len(cols) > 15 else cols[-1])

# สร้าง DataFrame สะอาดพร้อมวิเคราะห์
df = pd.DataFrame()
df["_ลำดับ"] = df_raw[c_no]
df["_ชื่อ"] = df_raw[c_name].astype(str)
df["_หน่วย"] = df_raw[c_unit].fillna("-").astype(str).str.strip()
df["_วงเงิน"] = pd.to_numeric(
    df_raw[c_amt].astype(str).str.replace(",", "").str.extract(r"([\d]+\.?\d*)")[0],
    errors="coerce"
).fillna(0)
df["_หมายเหตุ"] = df_raw[c_note].fillna("").astype(str).str.strip()

# กรองแถวขยะออก (แถวหัวตารางซ้ำหรือแถวว่าง)
exclude_keywords = ["ชื่องานโครงการ", "ลำดับ", "nan", "None", ""]
df = df[~df["_ชื่อ"].isin(exclude_keywords) & df["_ชื่อ"].str.strip().ne("")].reset_index(drop=True)

st.divider()

# ---------- แผงตัวกรองข้อมูล (Filters) ----------
units = ["ทั้งหมด"] + sorted([str(x) for x in df["_หน่วย"].unique().tolist() if x and x != "-"])
f1, f2 = st.columns([2, 2])
with f1:
    sel_unit = st.selectbox("🏛️ กรองตามหน่วยงาน", units)
with f2:
    keyword = st.text_input("🔍 ค้นหาชื่องาน / หมายเหตุ", "")

view = df.copy()
if sel_unit != "ทั้งหมด":
    view = view[view["_หน่วย"] == sel_unit]
if keyword:
    mask = view["_ชื่อ"].str.contains(keyword, na=False) | view["_หมายเหตุ"].str.contains(keyword, na=False)
    view = view[mask]

st.divider()

# ---------- สรุปตัวเลข KPI ----------
total_amt = view["_วงเงิน"].sum()
k1, k2 = st.columns(2)
with k1:
    st.metric("💰 วงเงินรวมทั้งสิ้น", f"{total_amt:,.0f} บาท")
with k2:
    st.metric("📋 จำนวนโครงการที่แสดง", f"{len(view):,} รายการ")

st.divider()

# ---------- กราฟและตารางสรุป ----------
st.subheader("🏛️ สรุปวงเงินและจำนวนงานแยกตามหน่วยงาน")
if len(view) == 0:
    st.warning("ไม่พบข้อมูลที่ตรงกับเงื่อนไขการค้นหา")
else:
    summary = view.groupby("_หน่วย").agg(
        จำนวนโครงการ=("_ชื่อ", "count"),
        วงเงินรวม=("_วงเงิน", "sum")
    ).reset_index().sort_values("วงเงินรวม", ascending=False)
    
    st.dataframe(summary, use_container_width=True)
    st.bar_chart(summary.set_index("_หน่วย")["วงเงินรวม"])

st.divider()

# ---------- ตารางรายการที่มีปัญหา/หมายเหตุ ----------
st.subheader("🚨 รายการที่มีหมายเหตุ / ต้องติดตามเป็นพิเศษ")
issues = view[view["_หมายเหตุ"] != ""].copy()
if issues.empty:
    st.success("✅ ไม่พบรายการที่มีหมายเหตุในชุดข้อมูลนี้")
else:
    issue_display = issues[["_ลำดับ", "_ชื่อ", "_หน่วย", "_วงเงิน", "_หมายเหตุ"]].copy()
    issue_display.columns = ["ลำดับ", "ชื่องานโครงการ", "หน่วยงาน", "วงเงิน (บาท)", "หมายเหตุ"]
    st.dataframe(issue_display, use_container_width=True, height=400)
    st.caption(f"พบทั้งหมด {len(issue_display)} รายการ")
