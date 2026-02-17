import streamlit as st
import psycopg2
import pandas as pd
import time

# تنظیمات اتصال (مشابه قبل)
DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "123"
}

# مقداردهی اولیه Session State برای ذخیره زمان‌ها و پلن‌ها
if 'before_time' not in st.session_state:
    st.session_state.before_time = None
if 'before_plan' not in st.session_state:
    st.session_state.before_plan = None
if 'after_time' not in st.session_state:
    st.session_state.after_time = None
if 'after_plan' not in st.session_state:
    st.session_state.after_plan = None

def run_query(sql):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(sql)
    if sql.strip().upper().startswith("SELECT") or "EXPLAIN" in sql.upper():
        data = cur.fetchall()
        colnames = [desc[0] for desc in cur.description]
        df = pd.DataFrame(data, columns=colnames)
        cur.close()
        conn.close()
        return df
    conn.commit()
    cur.close()
    conn.close()

st.title("🚀 تحلیل عملکرد ایندکس گذاری")

heavy_query = """
EXPLAIN ANALYZE
SELECT vehicle_type, SUM(booking_value) as total_revenue
FROM gold.dataset_gold
WHERE booking_timestamp BETWEEN '2024-01-01' AND '2024-12-31' and vehicle_type ='Auto' and booking_status='Completed'
GROUP BY vehicle_type;
"""

# --- مرحله ۱: قبل از ایندکس ---
st.subheader("۱. وضعیت قبل از ایندکس")
if st.button("اجرای کوئری (بدون ایندکس)"):
    start = time.time()
    res = run_query(heavy_query)
    st.session_state.before_time = time.time() - start
    st.session_state.before_plan = res.iloc[:, 0].str.cat(sep='\n')

if st.session_state.before_time:
    st.warning(f"⏱️ زمان اجرای قبلی: {st.session_state.before_time:.4f} ثانیه")
    #st.text_area("Plan Before:", st.session_state.before_plan, height=150, key="pb")

# --- مرحله ۲: ساخت ایندکس ---
st.subheader("۲. عملیات ایندکس‌گذاری")
if st.button("ساخت ایندکس (Composite Index)"):
    with st.spinner('در حال ساخت ایندکس...'):
        run_query("CREATE INDEX IF NOT EXISTS idx_test ON gold.dataset_gold (booking_timestamp, vehicle_type);")
    st.success("✅ ایندکس ساخته شد. حالا مرحله ۳ را اجرا کنید.")

# --- مرحله ۳: بعد از ایندکس ---
st.subheader("۳. وضعیت بعد از ایندکس")
if st.button("اجرای کوئری (با ایندکس)"):
    start = time.time()
    res = run_query(heavy_query)
    st.session_state.after_time = time.time() - start
    st.session_state.after_plan = res.iloc[:, 0].str.cat(sep='\n')

if st.session_state.after_time:
    st.success(f"🚀 زمان اجرای جدید: {st.session_state.after_time:.4f} ثانیه")
    #st.text_area("Plan After:", st.session_state.after_plan, height=150, key="pa")
    
    # محاسبه درصد بهبود
    improvement = ((st.session_state.before_time - st.session_state.after_time) / st.session_state.before_time) * 100
    st.metric("میزان بهبود عملکرد", f"{improvement:.2f}%")