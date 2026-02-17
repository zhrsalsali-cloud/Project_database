import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import plotly.express as px

# تنظیمات صفحه
st.set_page_config(
    page_title="Ride Sharing BI Dashboard",
    layout="wide"
)

# ✅ اتصال به PostgreSQL
engine = create_engine(
    "postgresql+pg8000://postgres:123@localhost:5432/postgres"
)

@st.cache_data
def load_gold():
    query = "SELECT * FROM gold.dataset_gold"
    return pd.read_sql(query, engine)

# بارگذاری داده‌ها
df_raw = load_gold()

# پیش‌پردازش ستون زمان
df_raw['booking_timestamp'] = pd.to_datetime(df_raw['booking_timestamp'])

# --- 🛠️ بخش فیلترها در Sidebar ---
st.sidebar.header("🔍 فیلترهای گزارش")

# ۱. فیلتر بازه زمانی
min_date = df_raw['booking_timestamp'].min().date()
max_date = df_raw['booking_timestamp'].max().date()

start_date, end_date = st.sidebar.date_input(
    "انتخاب بازه زمانی:",
    value=[min_date, max_date],
    min_value=min_date,
    max_value=max_date
)

# ۲. فیلتر نوع خودرو
vehicle_options = ["All"] + list(df_raw['vehicle_type'].unique())
selected_vehicle = st.sidebar.selectbox("انتخاب نوع خودرو:", vehicle_options)

# --- ⚡ اعمال فیلترها بر روی DataFrame ---
# فیلتر تاریخ
mask = (df_raw['booking_timestamp'].dt.date >= start_date) & \
       (df_raw['booking_timestamp'].dt.date <= end_date)
df = df_raw.loc[mask]

# فیلتر نوع خودرو
if selected_vehicle != "All":
    df = df[df['vehicle_type'] == selected_vehicle]

# --- 📊 محاسبات شاخص‌ها (پس از فیلتر) ---
total_bookings = len(df)
if total_bookings > 0:
    successful_bookings = df[df['booking_status'] == 'Completed'].shape[0]
    total_revenue = df[df['booking_status'] == 'Completed']['booking_value'].sum()
    trip_success_rate = (successful_bookings / total_bookings) * 100
else:
    successful_bookings = total_revenue = trip_success_rate = 0

# --- 🖥️ نمایش هدر و کارت‌های KPI ---
st.title("🚕 Ride Sharing – Business Intelligence Dashboard")
st.info(f"نمایش داده‌ها از {start_date} تا {end_date} | نوع خودرو: {selected_vehicle}")
st.markdown("---")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Bookings", f"{total_bookings:,}")
c2.metric("Successful Bookings", f"{successful_bookings:,}")
c3.metric("Total Revenue", f"${total_revenue:,.0f}")
c4.metric("Success Rate", f"{trip_success_rate:.1f}%")

st.markdown("---")

# --- 🥧 ردیف اول نمودارها (Pie Charts) ---
if total_bookings > 0:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("❌ دلایل لغو سفر")
        cancel_df = df[df['booking_status'] != 'Completed']
        if not cancel_df.empty:
            fig_pie_cancel = px.pie(cancel_df, names='unified_cancellation_reason', hole=0.4)
            st.plotly_chart(fig_pie_cancel, use_container_width=True)
        else:
            st.write("داده‌ای برای کنسلی در این بازه وجود ندارد.")

    with col2:
        st.subheader("💳 توزیع روش‌های پرداخت")
        fig_pie_payment = px.pie(df, names='payment_method', color_discrete_sequence=px.colors.sequential.RdBu)
        st.plotly_chart(fig_pie_payment, use_container_width=True)

    # --- 📊 ردیف دوم نمودارها (Bar Charts) ---
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("🚗 تعداد سفرها بر اساس نوع خودرو")
        rides_per_vehicle = df['vehicle_type'].value_counts().reset_index()
        rides_per_vehicle.columns = ['Vehicle Type', 'Count']
        fig_bar_vehicle = px.bar(rides_per_vehicle, x='Vehicle Type', y='Count', color='Vehicle Type')
        st.plotly_chart(fig_bar_vehicle, use_container_width=True)

    with col4:
        st.subheader("⭐ میانگین امتیاز راننده/مشتری")
        avg_rating = df.groupby('vehicle_type')[['driver_rating', 'customer_rating']].mean().reset_index()
        fig_rating = px.bar(avg_rating, x='vehicle_type', y=['driver_rating', 'customer_rating'], barmode='group')
        st.plotly_chart(fig_rating, use_container_width=True)

    # --- 📈 ردیف سوم نمودارها (تحلیل زمانی) ---
    st.markdown("---")
    st.subheader("📈 تحلیل زمان‌های پرتردد")
    col5, col6 = st.columns(2)

    with col5:
        st.write("**تعداد سفر در ساعات شبانه‌روز**")
        df['hour'] = df['booking_timestamp'].dt.hour
        hourly_trends = df.groupby('hour').size().reset_index(name='ride_count')
        fig_line_hour = px.line(hourly_trends, x='hour', y='ride_count', markers=True)
        st.plotly_chart(fig_line_hour, use_container_width=True)

    with col6:
        st.write("**تعداد سفر در روزهای هفته**")
        df['day_name'] = df['booking_timestamp'].dt.day_name()
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        daily_trends = df.groupby('day_name').size().reindex(day_order).reset_index(name='ride_count')
        fig_line_day = px.line(daily_trends, x='day_name', y='ride_count', markers=True)
        st.plotly_chart(fig_line_day, use_container_width=True)
else:
    st.warning("در بازه زمانی و فیلتر انتخاب شده، هیچ داده‌ای یافت نشد.")


