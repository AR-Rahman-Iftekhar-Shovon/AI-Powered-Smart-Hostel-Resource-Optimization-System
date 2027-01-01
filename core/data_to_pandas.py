import pandas as pd
from mysql.connector import Error
import os

try:
    from core.db_connection import create_connection
except ModuleNotFoundError:
    from db_connection import create_connection

def load_attendance_to_dataframe():
    connection = create_connection()
    if connection is None:
        return None
    
    query = """
    SELECT 
        da.date,
        da.meal_type,
        COUNT(da.student_id) AS students_present,
        COUNT(CASE WHEN da.is_present = 1 THEN 1 END) AS actual_attended
    FROM daily_attendance da
    GROUP BY da.date, da.meal_type
    ORDER BY da.date, da.meal_type
    """
    
    try:
        df = pd.read_sql(query, connection)
        print("\nAttendance Summary DataFrame:")
        print(df.head(10)) 
        print(f"\nTotal rows: {len(df)}")
        
        # Use relative path
        output_dir = "data"
        os.makedirs(output_dir, exist_ok=True)   # auto-create folder if missing
        output_path = os.path.join(output_dir, "attendance_summary.csv")
        
        df.to_csv(output_path, index=False)
        print(f"Data saved to {output_path}")
        
        return df
    
    except Error as e:
        print(f"Query error: {e}")
        return None
    
    finally:
        if connection.is_connected():
            connection.close()
            print("Connection closed")

def main():
    """Main function to load data"""
    df = load_attendance_to_dataframe()
    return df

if __name__ == "__main__":
    main()