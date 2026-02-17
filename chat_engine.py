import os
import re
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI # تغییر به OpenAI برای سازگاری با OpenRouter
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

class SQLAssistant:
    def __init__(self):
        # تنظیمات برای اتصال به OpenRouter
        self.llm = ChatOpenAI(
            model="google/gemini-3-flash-preview", # مدل رایگان و قوی
            openai_api_key=os.getenv("OPENROUTER_API_KEY"),
            openai_api_base="https://openrouter.ai/api/v1",
            temperature=0,
            max_tokens=200
        )
        # معرفی ساختار جدول Gold به مدل (Schema Injection)
        self.schema = """
        Table: gold.dataset_gold
        Columns:
        - booking_timestamp (TIMESTAMP): Date and time of booking
        - booking_id (TEXT): Unique ID for each ride
        - booking_status (TEXT): Status (Completed, Cancelled by Driver, etc.)
        - vehicle_type (TEXT): Type of car (Prime Sedan, Mini, Bike, etc.)
        - booking_value (NUMERIC): Price of the ride
        - ride_distance (NUMERIC): Distance in km
        - driver_rating (NUMERIC): Rating given to driver (0-5)
        - customer_rating (NUMERIC): Rating given by customer (0-5)
        - payment_method (TEXT): Cash, Online, etc.
        - unified_cancellation_reason (TEXT): Reason for cancellation
        """

    def is_safe_query(self, query):
        """اعتبارسنجی و فیلتر دستورات مخرب"""
        forbidden_words = ["DROP", "DELETE", "UPDATE", "INSERT", "TRUNCATE", "ALTER"]
        upper_query = query.upper()
        
        if any(word in upper_query for word in forbidden_words):
            return False, "⚠️ دستورات تغییر در دیتابیس (DML/DDL) بلاک شدند."
        
        if "SELECT" not in upper_query:
            return False, "⚠️ فقط دستورات SELECT مجاز هستند."
            
        return True, ""

    def generate_sql(self, user_question):
        # فیلتر کردن سوالات غیرمرتبط
        off_topic_words = ['احوالپرسی', 'کد زدن', 'python', 'hello', 'how are you']
        if any(word in user_question.lower() for word in off_topic_words):
            return "NOT_RELATED"

        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a SQL expert. 
            Use this schema: {self.schema}
            Rules:
            1. ONLY return the raw SQL code. No markdown, no '```sql'.
            2. If the question is not about the data, return 'NOT_RELATED'.
            3. Always add 'LIMIT 10' at the end if no limit is specified.
            4. Only use SELECT statements."""),
            ("human", "{input}")
        ])
        
        chain = prompt | self.llm
        response = chain.invoke({"input": user_question}).content
        
        # تمیز کردن خروجی از تگ‌های احتمالی Markdown
        sql = re.sub(r'```sql|```', '', response).strip()
        
        # اضافه کردن LIMIT 10 اگر هوش مصنوعی فراموش کرده بود
        if "LIMIT" not in sql.upper() and "SELECT" in sql.upper():
            sql = sql.rstrip(';') + " LIMIT 10;"
            
        return sql

    def execute_query(self, sql, engine):
        """اجرای ایمن کوئری روی دیتابیس"""
        if sql == "NOT_RELATED":
            return "❌ من فقط برای پاسخ به سوالات مربوط به دیتابیس طراحی شده‌ام."
            
        is_safe, msg = self.is_safe_query(sql)
        if not is_safe:
            return msg
            
        try:
            import pandas as pd
            # اجرای کوئری و برگرداندن نتیجه به صورت DataFrame
            return pd.read_sql(sql, engine)
        except Exception as e:
            return f"❌ خطای SQL: {str(e)}"