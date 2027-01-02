import mysql.connector
from mysql.connector import Error, errorcode
#from core.db_connection import create_connection, close_connection
try:
    from core.db_connection import create_connection, close_connection
except ModuleNotFoundError:
    from db_connection import create_connection, close_connection
from datetime import datetime

# print("="*60)
# print("CRUD OPERATIONS - DATABASE MANAGEMENT")
# print("="*60)

def refresh_meal_summary(cursor, Date, Meal_Type):
    """
    Keep daily_meal_summary equal to the attendance of one meal. The caller commits, so
    both tables change together or not at all. Food weights are never changed.
    """
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(Is_Present), 0) FROM daily_attendance "
                   "WHERE Date = %s AND Meal_Type = %s", (Date, Meal_Type))
    records, present = cursor.fetchone()
    if records == 0:
        # The last record was deleted. Keep the row only if it has other data.
        cursor.execute("DELETE FROM daily_meal_summary WHERE Date = %s AND Meal_Type = %s "
                       "AND Food_Prepared_Kg IS NULL AND Food_Consumed_Kg IS NULL "
                       "AND Predicted_Students IS NULL", (Date, Meal_Type))
        cursor.execute("UPDATE daily_meal_summary SET Total_Present = 0 "
                       "WHERE Date = %s AND Meal_Type = %s", (Date, Meal_Type))
        return
    cursor.execute("""
        INSERT INTO daily_meal_summary (Date, Meal_Type, Total_Present)
        VALUES (%s, %s, %s) AS new
        ON DUPLICATE KEY UPDATE Total_Present = new.Total_Present
    """, (Date, Meal_Type, int(present)))

# ==================== CREATE OPERATIONS ====================

def insert_student(Name, Room_NO, Department, Join_Date):
    """
    INSERT - Add new student to database
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        query = """
        INSERT INTO students (Name, Room_NO, Department, Join_Date)
        VALUES (%s, %s, %s, %s)
        """
        values = (Name, Room_NO, Department, Join_Date)
        cursor.execute(query, values)
        connection.commit()
        
        Student_ID = cursor.lastrowid
        print(f"Student added successfully! ID: {Student_ID}")
        return True
        
    except Error as e:
        print(f"Error inserting student: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

def insert_attendance(Student_ID, Date, Meal_Type, Is_Present=1):
    """
    INSERT - Record student attendance
    Raises ValueError if the student does not exist or this meal is already recorded.
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        query = """
        INSERT INTO daily_attendance (Student_ID, Date, Meal_Type, Is_Present)
        VALUES (%s, %s, %s, %s)
        """
        values = (Student_ID, Date, Meal_Type, Is_Present)
        cursor.execute(query, values)
        refresh_meal_summary(cursor, Date, Meal_Type)
        connection.commit()
        
        print(f"Attendance recorded for Student ID: {Student_ID}")
        return True
        
    except Error as e:
        if e.errno == errorcode.ER_DUP_ENTRY:
            raise ValueError(f'{Meal_Type} on {Date} is already recorded for this student. '
                             'To change it, delete the old record first.') from None
        if e.errno == errorcode.ER_NO_REFERENCED_ROW_2:
            raise ValueError('This student was not found. Choose a student from the list.') from None
        print(f"Error recording attendance: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

def save_meal_attendance(Date, Meal_Type, present_by_student):
    """
    INSERT or UPDATE - Record one meal for many students in one transaction.
    present_by_student maps each Student_ID to True (ate) or False.
    Raises ValueError if a student no longer exists; then nothing is saved.
    """
    connection = create_connection()
    if not connection:
        return False

    try:
        cursor = connection.cursor()
        cursor.executemany("""
            INSERT INTO daily_attendance (Student_ID, Date, Meal_Type, Is_Present)
            VALUES (%s, %s, %s, %s) AS new
            ON DUPLICATE KEY UPDATE Is_Present = new.Is_Present
        """, [(student_id, Date, Meal_Type, int(ate)) for student_id, ate in present_by_student.items()])
        refresh_meal_summary(cursor, Date, Meal_Type)
        connection.commit()
        return True
    except Error as e:
        connection.rollback()
        if e.errno == errorcode.ER_NO_REFERENCED_ROW_2:
            raise ValueError('A student in the list was deleted, so nothing was saved. Try again.') from None
        print(f"Error saving meal attendance: {e}")
        return False
    finally:
        close_connection(connection)

def save_predictions(forecasts, model_name=None):
    """
    INSERT or UPDATE - Save forecasts from predict_meal(), to compare with attendance later.
    A newer forecast replaces the older one for the same meal. Total_Present stays 0 until
    attendance is recorded.
    """
    connection = create_connection()
    if not connection:
        return False

    try:
        cursor = connection.cursor()
        cursor.executemany("""
            INSERT INTO daily_meal_summary (Date, Meal_Type, Total_Present, Predicted_Students, Prediction_Model)
            VALUES (%s, %s, 0, %s, %s) AS new
            ON DUPLICATE KEY UPDATE Predicted_Students = new.Predicted_Students,
                                    Prediction_Model = new.Prediction_Model
        """, [(f['date'], f['meal_type'], f['prediction'], model_name) for f in forecasts])
        connection.commit()
        return True
    except Error as e:
        connection.rollback()
        print(f"Error saving predictions: {e}")
        return False
    finally:
        close_connection(connection)

# ==================== READ OPERATIONS ====================

def get_meal_attendance(Date, Meal_Type):
    """
    SELECT - Every student who had joined by this date, ordered by room.
    Is_Present is None if the meal is not recorded yet. Returns None on failure.
    """
    connection = create_connection()
    if not connection:
        return None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.Student_ID, s.Name, s.Room_NO, da.Is_Present
            FROM students s
            LEFT JOIN daily_attendance da
                ON da.Student_ID = s.Student_ID AND da.Date = %s AND da.Meal_Type = %s
            WHERE s.Join_Date <= %s OR s.Join_Date IS NULL OR da.Attendance_ID IS NOT NULL
            ORDER BY s.Room_NO, s.Name
        """, (Date, Meal_Type, Date))
        return cursor.fetchall()
    except Error as e:
        print(f"Error fetching meal attendance: {e}")
        return None
    finally:
        close_connection(connection)

def get_student_by_id(Student_ID):
    """
    SELECT - Get specific student by ID
    """
    connection = create_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        # Table column name is Student_ID
        query = "SELECT * FROM students WHERE Student_ID = %s"
        cursor.execute(query, (Student_ID,))
        result = cursor.fetchone()
        
        if result:
            print(f"Student found: {result['Name']}")
        else:
            print(f"No student found with ID: {Student_ID}")
        
        return result
        
    except Error as e:
        print(f"Error fetching student: {e}")
        return None
    finally:
        cursor.close()
        close_connection(connection)

def get_all_students():
    """
    SELECT - Get all students from database. Returns None on failure.
    """
    connection = create_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        query = "SELECT * FROM students ORDER BY Student_ID ASC"
        cursor.execute(query)
        results = cursor.fetchall()
        return results
        
    except Error as e:
        print(f"Error fetching all students: {e}")
        return None
    finally:
        cursor.close()
        close_connection(connection)

def get_attendance_by_date(date):
    """
    SELECT - Get attendance for specific date
    """
    connection = create_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        # Ensure column names match SQL Schema exactly (Name, Room_NO, Date, Meal_Type)
        query = """
        SELECT da.*, s.Name, s.Room_NO
        FROM daily_attendance da
        JOIN students s ON da.Student_ID = s.Student_ID
        WHERE da.Date = %s
        ORDER BY da.Meal_Type, s.Name
        """
        cursor.execute(query, (date,))
        results = cursor.fetchall()
        
        print(f"\nFound {len(results)} attendance records for {date}")
        return results
        
    except Error as e:
        print(f"Error fetching attendance: {e}")
        return None
    finally:
        cursor.close()
        close_connection(connection)

def count_students():
    """
    SELECT - Count all students. Returns None if the database cannot be read.
    """
    connection = create_connection()
    if not connection:
        return None

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM students")
        return cursor.fetchone()[0]
    except Error as e:
        print(f"Error counting students: {e}")
        return None
    finally:
        if cursor:
            cursor.close()
        close_connection(connection)

def get_holidays():
    """
    SELECT - Dates (YYYY-MM-DD) of special events that lower attendance
    """
    connection = create_connection()
    if not connection:
        return set()

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT Event_Date FROM special_events WHERE Impact_Factor < 1")
        return {str(row[0]) for row in cursor.fetchall()}
    except Error as e:
        print(f"Error fetching holidays: {e}")
        return set()
    finally:
        if cursor:
            cursor.close()
        close_connection(connection)

# ==================== UPDATE OPERATIONS ====================

def update_student(Student_ID, Name=None, Room_NO=None, Department=None):
    """
    UPDATE - Modify student information
    Raises ValueError if the student does not exist.
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        
        updates = []
        values = []
        
        if Name:
            updates.append("Name = %s")
            values.append(Name)
        if Room_NO:
            updates.append("Room_NO = %s")
            values.append(Room_NO)
        if Department:
            updates.append("Department = %s")
            values.append(Department)
        
        if not updates:
            print("No fields to update")
            return False
        
        values.append(Student_ID)
        # Table column name is Student_ID
        query = f"UPDATE students SET {', '.join(updates)} WHERE Student_ID = %s"
        
        cursor.execute(query, tuple(values))
        connection.commit()
        
        if cursor.rowcount > 0:
            print(f"Student ID {Student_ID} updated successfully")
            return True
        else:
            # Check if student exists but data was identical
            check_cursor = connection.cursor()
            check_cursor.execute("SELECT Student_ID FROM students WHERE Student_ID = %s", (Student_ID,))
            if check_cursor.fetchone():
                print(f"Student ID {Student_ID} exists, but no changes were made (Same data).")
                return True
            else:
                raise ValueError(f'There is no student with ID {Student_ID}.')
        
    except Error as e:
        print(f"Error updating student: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

def update_attendance(Attendance_ID, Is_Present):
    """
    UPDATE - Modify attendance status
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        # Table column is Attendance_ID and Is_Present
        query = "UPDATE daily_attendance SET Is_Present = %s WHERE Attendance_ID = %s"
        cursor.execute(query, (Is_Present, Attendance_ID))
        changed = cursor.rowcount > 0
        if changed:
            cursor.execute("SELECT Date, Meal_Type FROM daily_attendance WHERE Attendance_ID = %s", (Attendance_ID,))
            refresh_meal_summary(cursor, *cursor.fetchone())
        connection.commit()
        
        if changed:
            print(f"Attendance ID {Attendance_ID} updated")
            return True
        else:
            print(f"No attendance found or no changes made for ID: {Attendance_ID}")
            return False
        
    except Error as e:
        print(f"Error updating attendance: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

# ==================== DELETE OPERATIONS ====================

def delete_student(student_id):
    """
    DELETE - Remove student from database
    Raises ValueError if the student does not exist or has attendance records (foreign key).
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        
        # First check if student exists
        cursor.execute("SELECT * FROM students WHERE student_id = %s OR Student_ID = %s", 
                      (student_id, student_id))
        existing = cursor.fetchone()
        
        if not existing:
            raise ValueError(f'There is no student with ID {student_id}.')
        
        # Try to delete
        query = "DELETE FROM students WHERE student_id = %s"
        cursor.execute(query, (student_id,))
        connection.commit()
        
        if cursor.rowcount > 0:
            print(f"Student ID {student_id} deleted successfully")
            return True
        else:
            print(f"Could not delete student ID {student_id}")
            return False
        
    except Error as e:
        if e.errno == errorcode.ER_ROW_IS_REFERENCED_2:
            raise ValueError('This student has attendance records, so the student cannot be deleted. '
                             'The records are needed for the reports and the forecast.') from None
        print(f"Error deleting student: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

def delete_attendance(Attendance_ID):
    """
    DELETE - Remove attendance record
    Raises ValueError if the record does not exist.
    """
    connection = create_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT Date, Meal_Type FROM daily_attendance WHERE Attendance_ID = %s", (Attendance_ID,))
        meal = cursor.fetchone()
        if not meal:
            raise ValueError('This attendance record was already deleted.')

        cursor.execute("DELETE FROM daily_attendance WHERE Attendance_ID = %s", (Attendance_ID,))
        refresh_meal_summary(cursor, *meal)
        connection.commit()
        print(f"Attendance ID {Attendance_ID} deleted")
        return True
        
    except Error as e:
        print(f"Error deleting attendance: {e}")
        return False
    finally:
        cursor.close()
        close_connection(connection)

# ==================== DEMO / TESTING ====================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("TESTING CRUD OPERATIONS")
    print("="*60)
    
    # 1. CREATE
    print("\n CREATE - Adding new student...")
    insert_student("Test Student", "999Z", "CSE", "2026-02-01")
    
    # 2. READ ALL
    print("\n READ - Getting all students...")
    students = get_all_students()
    if students:
        for student in students[:3]:
            # Keys must match SQL: Student_ID, Name, Room_NO, Department, Join_Date
            print(f"   ID: {student['Student_ID']}")
            print(f"   Name: {student['Name']}")
            print(f"   Room: {student['Room_NO']}")
            print(f"   Department: {student['Department']}")
            print(f"   Join Date: {student['Join_Date']}")
            print("-" * 40)
    
    # 3. READ ONE
    print("\n READ - Getting student by ID...")
    student = get_student_by_id(1)
    if student:
        print(f"   {student}")
    
    # 4. UPDATE
    print("\n UPDATE - Updating student room number...")
    update_student(1, Room_NO="101B")
    
    # 5. READ (Verify)
    print("\n READ - Verifying update...")
    get_student_by_id(1)
    
    # 6. READ ATTENDANCE
    print("\n READ - Getting attendance for 2024-12-25...")
    attendance = get_attendance_by_date("2024-12-25")
    if attendance:
        for record in attendance[:3]:
            # Keys match SQL: Name, Meal_Type, Is_Present
            print(f"   Student: {record['Name']}, Meal: {record['Meal_Type']}, Present: {record['Is_Present']}")
    
    print("\n" + "="*60)
    print("CRUD OPERATIONS TEST COMPLETE")
    print("="*60)