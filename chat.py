import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from chat_engine import SQLAssistant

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
def get_sample_data():
    # فقط ۵ ردیف برای اینکه کاربر بداند داده‌ها چه شکلی هستند
    query = "SELECT * FROM gold.dataset_gold LIMIT 5"
    return pd.read_sql(query, engine)

# بارگذاری داده‌ها
df_sample = get_sample_data()

# ... کدهای قبلی دیتابیس ...

st.markdown("---")
st.header("🤖 Smart SQL Assistant")
st.caption("سوالات خود را به انگلیسی بپرسید (مثلاً: What is the total revenue for Prime Sedan?)")

if 'assistant' not in st.session_state:
    st.session_state.assistant = SQLAssistant()

user_input = st.chat_input("Ask a question about your data...")

if user_input:
    with st.chat_message("user"):
        st.write(user_input)
        
    with st.chat_message("assistant"):
        # ۱. تبدیل متن به SQL
        sql_code = st.session_state.assistant.generate_sql(user_input)
        
        if sql_code != "NOT_RELATED":
            st.text(sql_code) # نمایش کد تولید شده برای شفافیت
            
            try:
                # اطمینان از اینکه LIMIT در کوئری هست (یک لایه محافظتی اضافه)
                if "LIMIT" not in sql_code.upper():
                    sql_code = sql_code.rstrip(';') + " LIMIT 10;"
                
                result = pd.read_sql(sql_code, engine)
                
                if not result.empty:
                    st.dataframe(result)
                else:
                    st.info("No data found for this query.")
                    
            except Exception as e:
                st.error(f"Error executing query: {e}")
            
            # 🧹 آزاد کردن حافظه
            del result
            # ۲. اجرا و نمایش نتیجه
            #result = st.session_state.assistant.execute_query(sql_code, engine)
            
            #if isinstance(result, pd.DataFrame):
                #st.dataframe(result)
            #else:
                #st.warning(result)
        else:
            st.info("Please ask questions related to the business data.")