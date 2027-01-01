import mysql.connector
from mysql.connector import Error
import random
from datetime import datetime, timedelta

# Import database connection
try:
    from core.db_connection import create_connection, close_connection
except:
    from db_connection import create_connection, close_connection

# Sample data
FIRST_NAMES = [
    "Rahim", "Karim", "Arif", "Imran", "Rakib", "Mehedi", "Shovon", "Fahim", "Tanvir", "Sadman",
    "Nusrat", "Fatema", "Sadia", "Ayesha", "Fahmida", "Tasnim", "Maisha", "Nabila", "Jannatul", "Tasnova",
    "Abir", "Sakib", "Tamim", "Mushfiq", "Mahmud", "Rafiq", "Shahriar", "Sabbir", "Mashrafe", "Rubel",
    "Salma", "Sumaiya", "Rumana", "Sharmin", "Anika", "Bristy", "Priya", "Lamia", "Rupa", "Shapla",
    "Asif", "Tareq", "Shakib", "Liton", "Soumya", "Mustafiz", "Miraz", "Naeem", "Saif", "Jubair",
    "Mim", "Puja", "Tisha", "Nabila", "Jarin", "Raisa", "Nadia", "Sabrina", "Tania", "Faria"
]

LAST_NAMES = [
    "Rahman", "Ahmed", "Khan", "Hossain", "Islam", "Chowdhury", "Alam", "Uddin", "Kabir", "Miah",
    "Begum", "Khatun", "Akter", "Parvin", "Sultana", "Jahan", "Nahar", "Yasmin", "Rani", "Nesa"
]

DEPARTMENTS = ["CSE", "EEE", "ME", "CE", "BBA", "ENG", "LAW", "SWE", "ARCH", "CHEM"]

def generate_students(count=200):
    """Generate student data"""
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        students_added = 0
        
        for i in range(count):
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            full_name = f"{first_name} {last_name}"
            
            building = random.randint(1, 5)
            floor = random.randint(1, 6)
            room = random.randint(1, 20)
            room_no = f"{building}{floor:02d}{room:02d}"
            
            department = random.choice(DEPARTMENTS)
            
            days_ago = random.randint(30, 730)
            join_date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
            
            query = "INSERT INTO students (name, room_no, department, join_date) VALUES (%s, %s, %s, %s)"
            
            try:
                cursor.execute(query, (full_name, room_no, department, join_date))
                students_added += 1
            except:
                pass
        
        connection.commit()
        print(f"Added {students_added} students")
        return True
        
    except Exception as e:
        print(f"Error: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)


def generate_attendance(days=30):
    """Generate attendance data"""
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT student_id FROM students")
        students = cursor.fetchall()
        student_ids = [s[0] for s in students]
        
        if not student_ids:
            print("No students found")
            return False
        
        records_added = 0
        start_date = datetime.now() - timedelta(days=days)
        
        for day in range(days):
            current_date = (start_date + timedelta(days=day)).date()
            day_of_week = current_date.weekday()
            
            if day_of_week in (4, 5):  # Friday and Saturday
                base_probability = 0.40
            else:
                base_probability = 0.85
            
            for meal_type in ['Breakfast', 'Lunch', 'Dinner']:
                if meal_type == 'Breakfast':
                    meal_probability = base_probability * 0.70
                elif meal_type == 'Lunch':
                    meal_probability = base_probability * 1.0
                else:
                    meal_probability = base_probability * 0.85
                
                for student_id in student_ids:
                    is_present = 1 if random.random() < meal_probability else 0
                    query = "INSERT INTO daily_attendance (student_id, date, meal_type, is_present) VALUES (%s, %s, %s, %s)"
                    
                    try:
                        cursor.execute(query, (student_id, current_date, meal_type, is_present))
                        records_added += 1
                    except:
                        pass
            
            connection.commit()
        
        print(f"Added {records_added} attendance records ({days} days)")
        return True
        
    except Exception as e:
        print(f"Error: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)


def generate_meal_summary():
    """Generate meal summary"""
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        
        query = """
        INSERT INTO daily_meal_summary (date, meal_type, total_present)
        SELECT date, meal_type, SUM(CASE WHEN is_present = 1 THEN 1 ELSE 0 END)
        FROM daily_attendance
        GROUP BY date, meal_type
        ON DUPLICATE KEY UPDATE total_present = VALUES(total_present)
        """
        
        cursor.execute(query)
        connection.commit()
        
        print(f"Generated meal summaries")
        return True
        
    except Exception as e:
        print(f"Error: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)


def main():
    """Main function"""
    print("\nSample Data Generator")
    print("-" * 50)
    
    confirm = input("Generate sample data? (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("Cancelled")
        return
    
    print("\nGenerating data...")
    
    generate_students(200)
    generate_attendance(30)
    generate_meal_summary()
    
    print("\nComplete!")
    print("-" * 50)


if __name__ == "__main__":
    main()