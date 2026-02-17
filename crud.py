import os
import uuid
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

# اتصال به دیتابیس
engine = create_engine("postgresql+pg8000://postgres:123@localhost:5432/postgres")

def main():
    while True:
        print("\n--- 🚕 Gold Layer CRUD System ---")
        print("1. Create New Booking")
        print("2. Read Bookings (Filter by Customer ID)")
        print("3. Update Booking Status")
        print("4. Delete Booking")
        print("5. Exit")
        
        choice = input("\nSelect an option (1-5): ")

        if choice == '1':
            # دریافت ورودی از کاربر برای ایجاد
            v_type = input("Vehicle Type (e.g. Mini, Bike): ")
            val = float(input("Booking Value: "))
            dist = float(input("Ride Distance: "))
            pay = input("Payment Method (Cash/Online): ")
            rate_cust = float(input("Customer Rating (1-5): "))
            rate_driv = float(input("driver Rating (1-5): "))
            cust_id = input("Customer_id : ")
            
            booking_id = f"BOK-{uuid.uuid4().hex[:8].upper()}"
            revenue_per_km = float(val/dist)
            query = text("""
                INSERT INTO gold.dataset_gold 
                (booking_id, booking_timestamp, vehicle_type, booking_status, customer_id, booking_value,
                         ride_distance, revenue_per_km, payment_method, customer_rating, driver_rating)
                VALUES (:id, CURRENT_TIMESTAMP, :v_type, 'Completed', :cust_id, :val, :dist, :revenue_per_km, :pay, :rate_cust, :rate_driv)
            """)
            with engine.begin() as conn:
                conn.execute(query, {"id": booking_id, "v_type": v_type, "cust_id" : cust_id, "val": val, "dist": dist, 
                                     "revenue_per_km" : revenue_per_km, "pay": pay, "rate_cust": rate_cust, "rate_driv": rate_driv})
            print(f"✅ Successfully created! ID: {booking_id}")

        elif choice == '2':
            # دریافت ورودی برای فیلتر
            c_id = input("Enter Customer ID to filter (leave empty for all): ")
            if c_id:
                query = text("SELECT * FROM gold.dataset_gold WHERE customer_id = :c_id LIMIT 5")
                res = pd.read_sql(query, engine, params={"c_id": c_id})
            else:
                query = text("SELECT * FROM gold.dataset_gold ORDER BY booking_timestamp DESC LIMIT 5")
                res = pd.read_sql(query, engine)
            print(res)

        elif choice == '3':
            # دریافت ورودی برای آپدیت
            b_id = input("Enter Booking ID to update: ")
            new_status = input("Enter new status (e.g. Cancelled): ")
            
            query = text("UPDATE gold.dataset_gold SET booking_status = :status WHERE booking_id = :id")
            with engine.begin() as conn:
                result = conn.execute(query, {"status": new_status, "id": b_id})
                if result.rowcount > 0:
                    print("✅ Status updated successfully.")
                else:
                    print("⚠️ Booking ID not found.")

        elif choice == '4':
            # دریافت ورودی برای حذف
            b_id = input("Enter Booking ID to delete: ")
            query = text("DELETE FROM gold.dataset_gold WHERE booking_id = :id")
            with engine.begin() as conn:
                result = conn.execute(query, {"id": b_id})
                if result.rowcount > 0:
                    print("🗑️ Deleted successfully.")
                else:
                    print("⚠️ ID not found.")

        elif choice == '5':
            print("Exiting...")
            break
        else:
            print("Invalid choice. Try again.")

if __name__ == "__main__":
    main()