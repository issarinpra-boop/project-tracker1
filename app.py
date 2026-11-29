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
    xls = pd.ExcelFile(uploaded)
    sheet_name = st.selectbox("📂 เลือกชีต (Sheet) ในไฟล์ Excel", xls.sheet_names)
    df = pd.read_excel(uploaded, sheet_name=sheet_name)
except Exception as e:
    st.error(f"อ่านไฟล์ไม่สำเร็จ: {e}")
    st.stop()

if df.empty:
    st.error("ไฟล์ว่างเปล่า ไม่มีข้อมูล")
    st.stop()

df.columns = [str(c).strip() for c in df.columns]

st.write("---")
st.subheader("⚙️ กำหนดคอลัมน์ข้อมูลให้ตรงกับตารางของคุณ")
cols = list(df.columns)

c_a, c_b, c_c, c_d, c_e = st.columns(5)
with c_a:
    col_name = st.selectbox("ชื่องาน / โครงการ", cols, index=1 if len(cols)>1 else 0)
with c_b:
    col_unit = st.selectbox("หน่วยงาน", cols, index=2 if len(cols)>2 else 0)
with c_c:
    col_amt = st.selectbox("วงเงิน / งบประมาณ", cols, index=3 if len(cols)>3 else 0)
with c_d:
    col_stat = st.selectbox("สถานะโครงการ", cols, index=4 if len(cols)>4 else 0)
with c_e:
    col_note = st.selectbox("หมายเหตุ / ปัญหา", cols, index=5 if len(cols)>5 else 0)

# แปลงข้อมูลเตรียมประมวลผล
df["_ชื่อ"] = df[col_name].astype(str)
df["_หน่วย"] = df[col_unit].fillna("-").astype(str).str.strip()
df["_สถานะ"] = df[col_stat].fillna("ไม่ระบุ").astype(str).str.strip() if col_stat else "ไม่ระบุ"

df["_วงเงิน"] = (
    pd.to_numeric(
        df[col_amt].astype(str).str.replace(",", "").str.extract(r"([\d]+\.?\d*)")[0],
        errors="coerce",
    ).fillna(0)
)
df["_หมายเหตุ"] = df[col_note].fillna("").astype(str).str.strip() if col_note else ""
df = df[df["_ชื่อ"].str.strip().isin(["", "nan", "None"]) == False].reset_index(drop=True)

st.divider()

# ---------- 2. Interactive Filters ----------
units = ["ทั้งหมด"] + sorted([str(x) for x in df["_หน่วย"].unique().tolist() if x and x != "nan"])
statuses = ["ทั้งหมด"] + sorted([str(x) for x in df["_สถานะ"].unique().tolist() if x and x != "nan"])

f1, f2, f3 = st.columns([2, 2, 2])
with f1:
    sel_unit = st.selectbox("🏛️ กรองตามหน่วยงาน", units)
with f2:
    sel_status = st.selectbox("📌 กรองตามสถานะ", statuses)
with f3:
    keyword = st.text_input("🔍 ค้นหาคำในชื่องาน/หมายเหตุ", "")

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
approved = view[view["_สถานะ"].str.contains("อนุมัติ", na=False)]

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("💰 วงเงินรวม", f"{total_amt:,.0f} ฿")
with k2:
    st.metric("📋 จำนวนงาน", f"{len(view):,} รายการ")
with k3:
    st.metric("✅ อนุมัติแล้ว", f"{len(approved):,} งาน")
with k4:
    st.metric("⏳ ยังไม่ผ่าน", f"{len(view) - len(approved):,} งาน")

st.divider()

# ---------- 4. Visualizations (ปลอดภัย 100% ไม่พึ่งฟังก์ชันย่อ) ----------
t1, t2 = st.tabs(["📈 สรุปตามสถานะ", "🏛️ สรุปตามหน่วยงาน"])

with t1:
    if len(view) == 0:
        st.warning("ไม่มีข้อมูลตรงกับตัวกรองที่เลือก")
    else:
        g = view.groupby("_สถานะ").agg(
            จำนวนงาน=("_ชื่อ", "count"), 
            วงเงินรวม=("_วงเงิน", "sum")
        ).reset_index()
        
        st.subheader("📊 ตารางและสัดส่วนแยกตามสถานะ")
        st.dataframe(g, use_container_width=True)
        
        # ใช้แท่งกราฟแบบตรง ป้องกัน KeyError ขาดคอลัมน์
        chart_data = g.set_index("_สถานะ")
        st.bar_chart(chart_data[["จำนวนงาน"]])
        st.bar_chart(chart_data[["วงเงินรวม"]])

with t2:
    if len(view) == 0:
        st.warning("ไม่มีข้อมูลตรงกับตัวกรองที่เลือก")
    else:
        g2 = view.groupby("_หน่วย").agg(
            จำนวนงาน=("_ชื่อ", "count"), 
            วงเงินรวม=("_วงเงิน", "sum")
        ).reset_index().sort_values("วงเงินรวม", ascending=False)
        
        st.subheader("🏛️ ตารางและสัดส่วนแยกตามหน่วยงาน")
        st.dataframe(g2, use_container_width=True)
        
        chart_data2 = g2.set_index("_หน่วย")
        st.bar_chart(chart_data2[["วงเงินรวม"]])

st.divider()

# ---------- 5. Issue Log Table ----------
st.subheader("🚨 รายการต้องติดตาม (มีหมายเหตุ/ปัญหา)")
issue = view[view["_หมายเหตุ"].str.strip() != ""].copy()
if issue.empty:
    st.success("✅ ไม่พบรายการที่มีหมายเหตุปัญหา")
else:
    issue_out = issue[[col_name, col_unit, "_สถานะ", col_amt, col_note]].copy()
    issue_out.columns = ["ชื่องาน", "หน่วย", "สถานะ", "วงเงิน", "หมายเหตุ/ปัญหา"]
    st.dataframe(issue_out, use_container_width=True, height=400)
    st.caption(f"พบ {len(issue_out)} รายการที่มีหมายเหตุ")
