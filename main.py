import os
import sys
from datetime import datetime, timedelta
from mysql.connector import Error

from core import db_connection
from core.crud_operations import insert_student, get_all_students, count_students, get_holidays, update_student, delete_student, refresh_meal_summary, save_predictions
from core.menu_operations import food_needed, get_weekly_menu
from core.validation import clean_student_field, parse_attendance_date, parse_date
from ml.forecasting import is_weekend, load_metrics, load_model, predict_meal


def print_cooking_list(forecast, menu, indent=''):
    """Print the food to prepare for one forecast meal."""
    if menu is None:
        print(f"{indent}The weekly menu could not be loaded.")
        return
    foods = food_needed([forecast], menu)
    if not foods:
        print(f"{indent}No food is chosen for this meal. Add it on the Weekly Menu page of the web app.")
    for food in foods:
        print(f"{indent}{food['name']:<20} {food['quantity']:>8} {food['unit']}")


def clear_screen():
    """Clear console screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    """Print application header"""
    print("=" * 70)
    print("         SMART HOSTEL FOOD MANAGEMENT SYSTEM")
    print("   Meal Demand Forecasting & Kitchen Planning System")
    print("=" * 70)

def print_menu():
    """Display main menu"""
    print("\n" + "=" * 70)
    print("MAIN MENU")
    print("=" * 70)
    print("\n--- STUDENT DATA MANAGEMENT ---")
    print("  [1] Add New Student")
    print("  [2] View All Students")
    print("  [3] Update Student Information")
    print("  [4] Delete Student")
    
    print("\n--- ATTENDANCE MANAGEMENT ---")
    print("  [5] Record Daily Attendance")
    print("  [6] View Attendance History")
    
    print("\n--- AI FOOD DEMAND PREDICTION ---")
    print("  [7] Predict Tomorrow's Demand")
    print("  [8] Predict Next 7 Days")
    
    print("\n--- REPORTS & ANALYTICS ---")
    print("  [9]  Daily Summary Report")
    print("  [10] View Past Predictions & Wastage")
    
    print("\n--- ADMIN SECTION ---")
    print("  [11] Train AI Model")
    print("  [12] Advanced Database Queries")
    print("\n--- SYSTEM INFORMATION ---")
    print("  [13] View System Status")
    
    print("\n  [0] Exit System")
    print("=" * 70)



def pause():
    """Pause and wait for user input"""
    input("\nPress Enter to continue...")
 
def handle_add_student():
    """Add new student - Interactive"""
    clear_screen()
    print_header()
    print("\n--- ADD NEW STUDENT ---")
    print("-" * 70)
    
    print("\nEnter student details:")
    name = input("  Name: ").strip()
    room_no = input("  Room Number: ").strip()
    department = input("  Department: ").strip()
    join_date = input("  Join Date (YYYY-MM-DD): ").strip()
    
    if not all([name, room_no, department, join_date]):
        print("\nError: All fields are required!")
        pause()
        return
    
    try:
        name = clean_student_field('name', name)
        room_no = clean_student_field('room number', room_no)
        department = clean_student_field('department', department)
        join_date = parse_date(join_date).isoformat()
    except ValueError as e:
        print(f"\nError: {e}")
        pause()
        return
    
    try:
        # Import CRUD function
        # try:
        #     from core.crud_operations import insert_student
        # except:
        #     from crud_operations import insert_student
        
        # Insert student
        success = insert_student(name, room_no, department, join_date)
        
        if success:
            print("\nSUCCESS: Student added successfully!")
            print("\nVerify in MySQL Workbench:")
            print("  Query: SELECT * FROM students ORDER BY student_id DESC LIMIT 5;")
        else:
            print("\nFAILED: Could not add student")
            
    except Exception as e:
        print(f"\nError: {e}")
    
    pause()

def handle_view_students():
    """View all students"""
    clear_screen()
    print_header()
    print("\n--- ALL STUDENTS ---")
    print("-" * 70)
    
    try:
        # try:
        #     from core.crud_operations import get_all_students
        # except:
        #     from crud_operations import get_all_students
        
        students = get_all_students()
        
        if students and len(students) > 0:
            print(f"\nTotal Students: {len(students)}\n")
            print(f"{'ID':<5} {'Name':<25} {'Room':<12} {'Department':<15}")
            print("-" * 70)
            
            for student in students:
                # Handle both lowercase and original case keys
                sid = student.get('student_id') or student.get('Student_ID', 'N/A')
                name = student.get('name') or student.get('Name', 'N/A')
                room = student.get('room_no') or student.get('Room_NO', 'N/A')
                dept = student.get('department') or student.get('Department', 'N/A')
                
                print(f"{sid:<5} {name:<25} {room:<12} {dept:<15}")
        else:
            print("\nNo students found in database")
            
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    
    pause()

def handle_update_student():
    """Update student information"""
    clear_screen()
    print_header()
    print("\n--- UPDATE STUDENT ---")
    print("-" * 70)
    
    try:
    
        student_id_input = input("\nEnter Student ID to update: ").strip()
        if not student_id_input:
            print("\nError: Student ID cannot be empty")
            pause()
            return
            
        if not student_id_input.isdecimal():
            raise ValueError('The student ID must be a number.')
        student_id = int(student_id_input)
        
        print("\nWhat do you want to update? (leave blank to skip)")
        name = input("  New Name: ").strip() or None
        room_no = input("  New Room Number: ").strip() or None
        department = input("  New Department: ").strip() or None
        
    
        if not any([name, room_no, department]):
            print("\nNo changes specified!")
            pause()
            return
        
        try:
            name = name and clean_student_field('name', name)
            room_no = room_no and clean_student_field('room number', room_no)
            department = department and clean_student_field('department', department)
        except ValueError as e:
            print(f"\nError: {e}")
            pause()
            return
        
        # try:
        #     from core.crud_operations import update_student
        # except ImportError:
        #     from crud_operations import update_student
        
        success = update_student(student_id, Name=name, Room_NO=room_no, Department=department)
        
        if success:
            print("\nSUCCESS: Student updated!")
        else:
            print("\nFAILED: The student was not updated. Check the database and try again.")
            
    except ValueError as e:
        print(f"\nError: {e}")
    except Exception as e:
        print(f"\nError: {e}")
    
    pause()

def handle_delete_student():
    """Delete student"""
    clear_screen()
    print_header()
    print("\n--- DELETE STUDENT ---")
    print("-" * 70)
    
    try:
        student_id_input = input("\nEnter Student ID to delete: ").strip()
        if not student_id_input.isdecimal():
            raise ValueError('The student ID must be a number.')
        Student_ID = int(student_id_input)
        
        confirm = input(f"\nAre you sure you want to delete student ID {Student_ID}? (yes/no): ").strip().lower()
        
        if confirm != 'yes':
            print("\nDeletion cancelled")
            pause()
            return
        
        # try:
        #     from core.crud_operations import delete_student
        # except:
        #     from crud_operations import delete_student
        
        success = delete_student(Student_ID)
        
        if success:
            print("\nSUCCESS: Student deleted!")
        else:
            print("\nFAILED: The student was not deleted. Check the database and try again.")
            
    except ValueError as e:
        print(f"\nError: {e}")
    except Exception as e:
        print(f"\nError: {e}")
    
    pause()
def handle_record_attendance():
    """Record today's or any day's attendance - Simple for everyone"""
    print("\n" + "="*60)
    print("          RECORD DAILY ATTENDANCE")
    print("="*60)
    
    connection = None
    try:
        # 1. Date selection
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        print(f"\nToday's date is: {today}")
        date_input = input(f"Enter date (YYYY-MM-DD) or press Enter for today: ").strip()
        
        try:
            selected_date = parse_attendance_date(date_input or today)
        except ValueError as e:
            print(f"\n{e}")
            input("\nPress Enter to continue...")
            return
        
        # 2. Meal type selection
        print("\nSelect Meal Type:")
        print("1. Breakfast")
        print("2. Lunch")
        print("3. Dinner")
        meal_choice = input("Enter choice (1-3): ").strip()
        
        meal_map = {"1": "Breakfast", "2": "Lunch", "3": "Dinner"}
        meal_type = meal_map.get(meal_choice)
        
        if not meal_type:
            print("Invalid meal choice!")
            input("\nPress Enter to continue...")
            return
        
        # 3. Get all students from database
        connection = db_connection.create_connection()
        if not connection:
            print("Database connection failed!")
            input("\nPress Enter to continue...")
            return
        
        cursor = connection.cursor()
        cursor.execute("""
            SELECT student_id, name, room_no, department FROM students
            WHERE student_id NOT IN (
                SELECT student_id FROM daily_attendance WHERE date = %s AND meal_type = %s
            )
            ORDER BY student_id
        """, (selected_date, meal_type))
        students = cursor.fetchall()
        
        if not students:
            print(f"\n{meal_type} on {selected_date} is already recorded for every student.")
            input("\nPress Enter to continue...")
            return
        
        print(f"\nRecording attendance for: {selected_date} - {meal_type}")
        print(f"Students not recorded yet: {len(students)}\n")
        
        attendance_records = []
        
        # 4. Ask for each student
        for student in students:
            student_id, name, room_no, department = student
            print(f"\nStudent: {name}  (Room: {room_no})")
            present = input("Did this student eat? (Y/N): ").strip().upper()
            
            is_present = 1 if present == "Y" else 0
            attendance_records.append((student_id, selected_date, meal_type, is_present))
        
        # 5. Insert into database
        insert_query = """
            INSERT INTO daily_attendance 
            (student_id, date, meal_type, is_present)
            VALUES (%s, %s, %s, %s)
        """
        cursor.executemany(insert_query, attendance_records)
        refresh_meal_summary(cursor, selected_date, meal_type)
        connection.commit()
        
        # 6. Success message
        print("\n" + "="*60)
        print("ATTENDANCE RECORDING SUCCESSFUL!")
        print("="*60)
        print(f"Date     : {selected_date}")
        print(f"Meal     : {meal_type}")
        print(f"Total Students Recorded : {len(attendance_records)}")
        print(f"Present  : {sum(1 for r in attendance_records if r[3] == 1)}")
        print(f"Absent   : {sum(1 for r in attendance_records if r[3] == 0)}")
        print("="*60)
        
    except Exception as e:
        print(f"\nError occurred: {e}")
    finally:
        if connection and connection.is_connected():
            connection.close()
    
    input("\nPress Enter to return to Main Menu...")
def handle_view_attendance():
  
    """View attendance history with date range info"""
    clear_screen()
    print_header()
    print("\n--- VIEW ATTENDANCE HISTORY ---")
    print("=" * 70)
    
    try:
        from core.db_connection import create_connection, close_connection
    except:
        from core.db_connection import create_connection, close_connection
    
    connection = create_connection()
    
    if not connection:
        print("\nError: Cannot connect to database")
        pause()
        return
    
    try:
        cursor = connection.cursor()
        
        # Get date range
        cursor.execute("""
            SELECT MIN(date) as min_date, MAX(date) as max_date,
                   COUNT(DISTINCT date) as total_days
            FROM daily_attendance
        """)
        date_range = cursor.fetchone()
        
        if not date_range or not date_range[0]:
            print("\nNo attendance data available in database")
            print("Please record attendance first (Option 5)")
            pause()
            return
        
        min_date, max_date, total_days = date_range
        
        print(f"\nData Available:")
        print(f"  From: {min_date}")
        print(f"  To: {max_date}")
        print(f"  Total Days: {total_days}")
        
        print("\n" + "-" * 70)
        print("\nOptions:")
        print("  [1] View specific date")
        print("  [2] List last 10 dates")
        print("  [3] Back to main menu")
        
        choice = input("\nYour choice (1-3): ").strip()
        
        if choice == '1':
            # View specific date
            date_input = input("\nEnter date (YYYY-MM-DD): ").strip()
            
            cursor.execute("""
                SELECT 
                    s.name,
                    s.room_no,
                    s.department,
                    MAX(CASE WHEN da.meal_type = 'Breakfast' THEN 
                        CASE WHEN da.is_present = 1 THEN 'Present' ELSE 'Absent' END 
                    END) as breakfast,
                    MAX(CASE WHEN da.meal_type = 'Lunch' THEN 
                        CASE WHEN da.is_present = 1 THEN 'Present' ELSE 'Absent' END 
                    END) as lunch,
                    MAX(CASE WHEN da.meal_type = 'Dinner' THEN 
                        CASE WHEN da.is_present = 1 THEN 'Present' ELSE 'Absent' END 
                    END) as dinner
                FROM students s
                LEFT JOIN daily_attendance da ON s.student_id = da.student_id 
                    AND da.date = %s
                GROUP BY s.student_id, s.name, s.room_no, s.department
                ORDER BY s.name
                LIMIT 20
            """, (date_input,))
            
            results = cursor.fetchall()
            
            if results:
                print(f"\n\nAttendance for {date_input}:")
                print("-" * 90)
                print(f"{'Name':<25} {'Room':<10} {'Dept':<8} {'Breakfast':<12} {'Lunch':<12} {'Dinner':<12}")
                print("-" * 90)
                
                for row in results:
                    name, room, dept, breakfast, lunch, dinner = row
                    breakfast = breakfast or '-'
                    lunch = lunch or '-'
                    dinner = dinner or '-'
                    print(f"{name:<25} {room:<10} {dept:<8} {breakfast:<12} {lunch:<12} {dinner:<12}")
                
                # Summary
                cursor.execute("""
                    SELECT meal_type, 
                           SUM(CASE WHEN is_present = 1 THEN 1 ELSE 0 END) as present_count
                    FROM daily_attendance
                    WHERE date = %s
                    GROUP BY meal_type
                """, (date_input,))
                
                summary = cursor.fetchall()
                
                if summary:
                    print("\n" + "-" * 90)
                    print("Summary:")
                    for meal, count in summary:
                        print(f"  {meal}: {count} students present")
            else:
                print(f"\nNo attendance records found for {date_input}")
        
        elif choice == '2':
            # List last 10 dates
            cursor.execute("""
                SELECT DISTINCT date
                FROM daily_attendance
                ORDER BY date DESC
                LIMIT 10
            """)
            
            dates = cursor.fetchall()
            
            print("\n\nLast 10 dates with attendance data:")
            print("-" * 70)
            
            for i, (date,) in enumerate(dates, 1):
                # Get count for this date
                cursor.execute("""
                    SELECT COUNT(DISTINCT student_id)
                    FROM daily_attendance
                    WHERE date = %s AND is_present = 1
                """, (date,))
                
                count = cursor.fetchone()[0]
                
                # Get day name
                cursor.execute("SELECT DAYNAME(%s)", (date,))
                day_name = cursor.fetchone()[0]
                
                print(f"  {i:2}. {date} ({day_name:<10}) - {count} students")
        
        elif choice == '3':
            return
        else:
            print("\nInvalid choice")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        cursor.close()
        close_connection(connection)
    
    pause()


def handle_daily_summary():
    """Show daily summary report by calculating from attendance"""
    print("\n" + "="*70)
    print("               DAILY SUMMARY REPORT")
    print("="*70)
    
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        print(f"\nToday's date is: {today}")
        date_input = input("Enter date (YYYY-MM-DD) or press Enter for today: ").strip()
        
        selected_date = date_input if date_input else today
        
        connection = db_connection.create_connection()
        if not connection:
            print("Error: Could not connect to database.")
            input("\nPress Enter to continue...")
            return
        
        cursor = connection.cursor(dictionary=True)
        
        # Calculate summary from daily_attendance table
        query = """
            SELECT 
                meal_type,
                COUNT(*) AS total_recorded,
                SUM(is_present) AS total_present
            FROM daily_attendance 
            WHERE date = %s
            GROUP BY meal_type
            ORDER BY 
                CASE 
                    WHEN meal_type = 'Breakfast' THEN 1
                    WHEN meal_type = 'Lunch' THEN 2
                    WHEN meal_type = 'Dinner' THEN 3
                END
        """
        
        cursor.execute(query, (selected_date,))
        records = cursor.fetchall()
        
        if not records:
            print(f"\nNo attendance records found for date: {selected_date}")
            print("Please first record attendance using Option [5].")
            input("\nPress Enter to continue...")
            return
        
        # Display Report
        print(f"\nDAILY SUMMARY REPORT - Date: {selected_date}")
        print("-" * 60)
        
        total_present_all = 0
        
        for row in records:
                meal = str(row['meal_type'])
                present = int(row['total_present']) if row['total_present'] else 0
                total_present_all += present
                print(f"{meal:12} : {present:3} students present")
        
        print("-" * 60)
        print(f"Total Students Served : {total_present_all}")
        print("="*70)
        
    except Exception as e:
        print(f"\nError occurred: {e}")
    finally:
        if 'connection' in locals() and connection.is_connected():
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    
    input("\nPress Enter to return to Main Menu...")

def handle_wastage_report():
    """View Past Predictions vs Actual Attendance and Wastage Analysis"""
    print("\n" + "="*80)
    print("           PAST PREDICTIONS & WASTAGE ANALYSIS")
    print("="*80)
    
    try:
        connection = db_connection.create_connection()
        if not connection:
            print("Error: Could not connect to database.")
            input("\nPress Enter to continue...")
            return
        
        cursor = connection.cursor(dictionary=True)
        
        # Query: Last 10 days predictions vs actual
        query = """
            SELECT 
                date,
                meal_type,
                predicted_students,
                total_present,
                EXISTS (SELECT 1 FROM daily_attendance da
                        WHERE da.date = dms.date AND da.meal_type = dms.meal_type) AS recorded
            FROM daily_meal_summary dms
            WHERE predicted_students IS NOT NULL
            ORDER BY date DESC, 
                CASE 
                    WHEN meal_type = 'Breakfast' THEN 1
                    WHEN meal_type = 'Lunch' THEN 2
                    WHEN meal_type = 'Dinner' THEN 3
                END
            LIMIT 30
        """
        
        cursor.execute(query)
        records = cursor.fetchall()
        
        if not records:
            print("\nNo prediction data found yet.")
            print("Predict with Option [7] and answer yes to save it.")
            input("\nPress Enter to continue...")
            return
        
        # Display Table
        print("\nLAST 30 SAVED PREDICTIONS vs ACTUAL")
        print("-" * 85)
        print(f"{'Date':<12} {'Meal':<10} {'Predicted':<10} {'Actual':<10} {'Diff':<8} {'Status':<15}")
        print("-" * 85)
        
        total_error = 0
        count = 0
        
        for row in records:
            predicted = int(row['predicted_students']) if row['predicted_students'] else 0
            if not row['recorded']:
                print(f"{str(row['date']):<12} {row['meal_type']:<10} {predicted:<10} {'Not yet':<10}")
                continue
            actual = int(row['total_present']) if row['total_present'] else 0
            difference = predicted - actual
            total_error += abs(difference)
            count += 1
            
            if difference > 5:
                status = "Over-predicted (Wastage)"
            elif difference < -5:
                status = "Under-predicted (Shortage)"
            else:
                status = "Accurate"
            
            print(f"{str(row['date']):<12} {row['meal_type']:<10} {predicted:<10} {actual:<10} "
                  f"{difference:+4d}   {status}")
        
        # Summary
        if count > 0:
            avg_error = total_error / count
            
            print("-" * 85)
            print("SUMMARY:")
            print(f"Total Records Analyzed     : {count}")
            print(f"Average Prediction Error   : {avg_error:.1f} students")
            
            if total_error > 0:
                print(f"Total Wastage/Shortage Impact: {total_error} students")
        
        print("="*80)
        
    except Exception as e:
        print(f"\nError occurred while generating wastage report: {e}")
    finally:
        if 'connection' in locals() and connection.is_connected():
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    
    input("\nPress Enter to return to Main Menu...")

def handle_train_model():
    """Train ML Model"""
    clear_screen()
    print_header()
    print("\n--- TRAIN AI MODEL ---")
    print("-" * 70)
    
    print("\nThis will retrain the prediction model with current data.")
    print("This takes a few seconds.\n")
    
    confirm = input("Continue? (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("\nTraining cancelled")
        pause()
        return
    
    print("\nTraining in progress...\n")
    
    try:
        from ml.pipeline import ExportError, retrain
        from ml.train_model import print_metrics

        try:
            result = retrain()
        except ExportError as e:
            print(f"\n{e} The current model was kept.")
            pause()
            return

        print()
        print_metrics()
        if result['skipped_meals']:
            print(f"Skipped {result['skipped_meals']} meals with incomplete attendance.")
        print("\nYou can now use updated predictions (Option 7)")

    except Exception as e:
        print(f"\nError: {e}")
    
    pause()

def handle_predict_tomorrow():
  
    """Predict tomorrow's attendance with detailed info"""
    clear_screen()
    print_header()
    print("\n--- PREDICT TOMORROW'S ATTENDANCE ---")
    print("=" * 70)
    
    import os
    from datetime import datetime, timedelta
    
    # Check if model exists
    model_path = 'ml/trained_model.pkl'
    if not os.path.exists(model_path):
        print("\nModel not found!")
        print("Please train the model first (Option 11)")
        pause()
        return
    
    try:
        # Get model info
        model_time = os.path.getmtime(model_path)
        model_date = datetime.fromtimestamp(model_time)
        
        print("\nMODEL INFORMATION:")
        print("-" * 70)
        print(f"  Last Trained: {model_date.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get training data range
        try:
            from core.db_connection import create_connection, close_connection
        except:
            from core.db_connection import create_connection, close_connection
        
        connection = create_connection()
        
        if connection:
            try:
                cursor = connection.cursor()
                cursor.execute("""
                    SELECT MIN(date), MAX(date), COUNT(DISTINCT date)
                    FROM daily_attendance
                """)
                min_date, max_date, total_days = cursor.fetchone()
                
                if min_date:
                    print(f"  Training Data: {min_date} to {max_date} ({total_days} days)")
                
                cursor.close()
                close_connection(connection)
            except:
                pass
        
        metrics = load_metrics()
        print(f"  Model Type: {metrics['model'] if metrics else 'Unknown'}")
        print(f"  Features: day_of_week, meal_type, is_weekend, is_holiday")
        
        # Get prediction date (tomorrow)
        tomorrow = datetime.now() + timedelta(days=1)
        tomorrow_str = tomorrow.strftime('%Y-%m-%d')
        day_name = tomorrow.strftime('%A')
        weekend = is_weekend(tomorrow)
        
        print("\n" + "=" * 70)
        print("PREDICTION REQUEST:")
        print("-" * 70)
        print(f"  Date: {tomorrow_str} ({day_name})")
        print(f"  Day Type: {'Weekend' if weekend else 'Weekday'}")
        
        # Ask for meal type
        print("\nSelect Meal Type:")
        print("  [1] Breakfast")
        print("  [2] Lunch")
        print("  [3] Dinner")
        print("  [4] All meals")
        
        choice = input("\nYour choice (1-4): ").strip()
        
        if choice not in ['1', '2', '3', '4']:
            print("\nInvalid choice")
            pause()
            return
        
        meal_map = {'1': 'Breakfast', '2': 'Lunch', '3': 'Dinner'}
        
        total_students = count_students()
        if total_students is None:
            print("\nCould not read the number of students from the database.")
            pause()
            return

        model = load_model()
        holidays = get_holidays()

        print("\n" + "=" * 70)
        print("PREDICTION RESULTS:")
        print("=" * 70)
        
        menu = get_weekly_menu()
        forecasts = []
        if choice == '4':
            # All meals
            for meal_num, meal_name in meal_map.items():
                forecast = predict_meal(model, tomorrow_str, meal_name, total_students, holidays)
                forecasts.append(forecast)
                pred = forecast['prediction']
                
                print(f"\n{meal_name}:")
                print(f"  Predicted Attendance: {pred} students")
                print("  Food to prepare (before cooking):")
                print_cooking_list(forecast, menu, indent='    ')
                
                # Historical pattern info
                if connection:
                    try:
                        connection = create_connection()
                        cursor = connection.cursor()
                        
                        # Get historical avg for this day and meal
                        cursor.execute("""
                            SELECT AVG(total_present), MIN(total_present), MAX(total_present)
                            FROM daily_meal_summary dms
                            WHERE DAYNAME(dms.date) = %s AND dms.meal_type = %s
                              AND EXISTS (SELECT 1 FROM daily_attendance da
                                          WHERE da.date = dms.date AND da.meal_type = dms.meal_type)
                            GROUP BY dms.meal_type
                        """, (day_name, meal_name))
                        
                        hist = cursor.fetchone()
                        if hist:
                            avg, min_val, max_val = hist
                            print(f"  Historical {day_name}s: {min_val}-{max_val} students (avg: {avg:.0f})")
                        
                        cursor.close()
                        close_connection(connection)
                    except:
                        pass
        else:
            # Single meal
            meal_name = meal_map[choice]
            forecast = predict_meal(model, tomorrow_str, meal_name, total_students, holidays)
            forecasts.append(forecast)
            pred = forecast['prediction']
            
            print(f"\nMeal: {meal_name}")
            print(f"Date: {tomorrow_str} ({day_name})")
            print(f"Day Type: {'Weekend' if weekend else 'Weekday'}")
            print("\n" + "-" * 70)
            print(f"PREDICTED ATTENDANCE: {pred} students")
            print("FOOD TO PREPARE (before cooking):")
            print_cooking_list(forecast, menu, indent='  ')
            print("-" * 70)
            
            metrics = load_metrics()
            if metrics:
                print(f"\nAverage error in tests: {metrics['test_mae']} students")
                print(f"  Based on {total_days} days of attendance")
            
            # Historical pattern
            if connection:
                try:
                    connection = create_connection()
                    cursor = connection.cursor()
                    
                    # Get historical data for similar days
                    cursor.execute("""
                        SELECT AVG(total_present), MIN(total_present), MAX(total_present), COUNT(*)
                        FROM daily_meal_summary dms
                        WHERE DAYNAME(dms.date) = %s AND dms.meal_type = %s
                          AND EXISTS (SELECT 1 FROM daily_attendance da
                                      WHERE da.date = dms.date AND da.meal_type = dms.meal_type)
                    """, (day_name, meal_name))
                    
                    hist = cursor.fetchone()
                    if hist and hist[3] > 0:
                        avg, min_val, max_val, count = hist
                        print(f"\nHistorical Pattern ({day_name} {meal_name}):")
                        print(f"  Past {count} occurrences: {min_val}-{max_val} students")
                        print(f"  Average: {avg:.0f} students")
                        
                        # Show if prediction is within range
                        if min_val <= pred <= max_val:
                            print(f"  Status: Prediction within historical range")
                        else:
                            print(f"  Status: Prediction outside typical range")
                    
                    cursor.close()
                    close_connection(connection)
                except Exception as e:
                    pass
            
            # Decision factors
            print(f"\nPrediction Based On:")
            print(f"  - Day of week pattern ({day_name})")
            print(f"  - Weekend/Weekday effect ({'Weekend' if weekend else 'Weekday'})")
            print(f"  - Public holiday ({'Yes' if tomorrow_str in holidays else 'No'})")
            print(f"  - Meal type preference ({meal_name})")
        
        # Save option
        print("\n" + "=" * 70)
        save = input("\nSave this prediction to database? (yes/no): ").strip().lower()
        
        if save in ('yes', 'y'):
            if save_predictions(forecasts, metrics['model'] if metrics else None):
                print("\nPrediction saved. After the meal is recorded, compare them with Option [10].")
            else:
                print("\nThe prediction could not be saved. Check the database and try again.")
        else:
            print("\nNot saved.")
        
    except Exception as e:
        print(f"\nError generating prediction: {e}")
        import traceback
        traceback.print_exc()
    
    pause()

def handle_7day_forecast():
    """7-day forecast"""
    clear_screen()
    print_header()
    print("\n--- 7-DAY ATTENDANCE FORECAST ---")
    print("-" * 70)
    
    try:
        import subprocess
        result = subprocess.run([sys.executable, 'ml/predict.py'], 
                              capture_output=False)
        if result.returncode == 0:
            print("\nForecast completed!")
        else:
            print("\nForecast failed!")
    except Exception as e:
        print(f"\nError: {e}")
    
    pause()



def handle_advanced_queries():

    """Handle advanced SQL queries"""
    clear_screen()
    print_header()
    print("\n Running Advanced SQL Queries...\n")
    
    try:
        import subprocess
        result = subprocess.run(['python', 'core/advanced_queries.py'], 
                              capture_output=False)
        if result.returncode == 0:
            print("\n Advanced queries completed!")
        else:
            print("\n Query execution failed!")
    except Exception as e:
        print(f" Error: {e}")
    
    pause()

def handle_system_info():
    """Display system information and status"""
    clear_screen()
    print_header()
    print("\n--- SYSTEM INFORMATION ---")
    print("=" * 70)
    
    try:
        from core.db_connection import create_connection, close_connection
    except:
        from core.db_connection import create_connection, close_connection
    
    connection = create_connection()
    
    if not connection:
        print("\nError: Cannot connect to database")
        pause()
        return
    
    try:
        cursor = connection.cursor()
        
        # Get database statistics
        print("\nDATABASE STATUS:")
        print("-" * 70)
        
        # Total students
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]
        print(f"  Total Students: {total_students}")
        
        # Total attendance records
        cursor.execute("SELECT COUNT(*) FROM daily_attendance")
        total_attendance = cursor.fetchone()[0]
        print(f"  Total Attendance Records: {total_attendance:,}")
        
        # Date range
        cursor.execute("""
            SELECT MIN(date) as min_date, MAX(date) as max_date, 
                   DATEDIFF(MAX(date), MIN(date)) + 1 as days
            FROM daily_attendance
        """)
        date_info = cursor.fetchone()
        
        if date_info and date_info[0]:
            print(f"  Data Range: {date_info[0]} to {date_info[1]} ({date_info[2]} days)")
        else:
            print(f"  Data Range: No attendance data")
        
        # Department distribution
        cursor.execute("""
            SELECT department, COUNT(*) as count
            FROM students
            GROUP BY department
            ORDER BY count DESC
            LIMIT 5
        """)
        departments = cursor.fetchall()
        
        if departments:
            print(f"\n  Top Departments:")
            for dept in departments:
                print(f"    - {dept[0]}: {dept[1]} students")
        
        # Model information
        print("\n" + "=" * 70)
        print("MODEL STATUS:")
        print("-" * 70)
        
        import os
        model_path = 'ml/trained_model.pkl'
        
        if os.path.exists(model_path):
            # Get model file timestamp
            import datetime
            model_time = os.path.getmtime(model_path)
            model_date = datetime.datetime.fromtimestamp(model_time)
            
            print(f"  Status: READY")
            print(f"  Last Trained: {model_date.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Get training data info from train_data.csv if exists
            train_data_path = 'data/train_data.csv'
            if os.path.exists(train_data_path):
                import pandas as pd
                try:
                    train_df = pd.read_csv(train_data_path)
                    print(f"  Training Records: {len(train_df)}")
                except:
                    pass
            
            metrics = load_metrics()
            print(f"  Model Type: {metrics['model'] if metrics else 'Unknown'}")
            print(f"  Features Used: day_of_week, meal_type, is_weekend, is_holiday")
            
        else:
            print(f"  Status: NOT TRAINED")
            print(f"  Action Required: Train model using Option 11")
        
        # Prediction capability
        print("\n" + "=" * 70)
        print("PREDICTION CAPABILITY:")
        print("-" * 70)
        
        if os.path.exists(model_path):
            print(f"  Tomorrow Prediction: AVAILABLE")
            print(f"  7-Day Forecast: AVAILABLE")
            print(f"  Custom Date Prediction: AVAILABLE")
        else:
            print(f"  Status: Model not trained - predictions unavailable")
        
        # Recent activity
        print("\n" + "=" * 70)
        print("RECENT ACTIVITY:")
        print("-" * 70)
        
        cursor.execute("""
            SELECT date, meal_type, total_present
        
            FROM daily_meal_summary dms
            WHERE EXISTS (SELECT 1 FROM daily_attendance da
                          WHERE da.date = dms.date AND da.meal_type = dms.meal_type)
            ORDER BY date DESC, meal_type
            LIMIT 5
        """)
        recent = cursor.fetchall()
        
        if recent:
            print(f"\n  Last 5 meal summaries:")
            for rec in recent:
                print(f"    {rec[0]} {rec[1]}: {rec[2]} students")
        else:
            print(f"\n  No meal summary data available")
        
    except Exception as e:
        print(f"\nError retrieving system information: {e}")
    
    finally:
        cursor.close()
        close_connection(connection)
    
    print("\n" + "=" * 70)
    pause()

def main():
    """Main application loop"""
    while True:
        clear_screen()
        print_header()
        print_menu()
        
        choice = input("\nEnter your choice (0-13): ").strip()
        
        if choice == '1':
            handle_add_student()
        elif choice == '2':
            handle_view_students()
        elif choice == '3':
            handle_update_student()
        elif choice == '4':
            handle_delete_student()
        elif choice == '5':
           handle_record_attendance()
        elif choice == '6':
            handle_view_attendance()
        elif choice == '7':
            handle_predict_tomorrow()
        elif choice == '8':
            handle_7day_forecast()
        elif choice == '9':
            handle_daily_summary()
        elif choice == '10':
            handle_wastage_report()
        elif choice == '11':
            handle_train_model()
        elif choice == '12':
            handle_advanced_queries()
        elif choice == '13':
            handle_system_info()
        elif choice == '0':
            clear_screen()
            print_header()
            print("\nThank you for using Smart Hostel Food Management System!")
            print("=" * 70)
            sys.exit(0)
        else:
            print("\nInvalid choice! Please enter 0-12")
            pause()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Program interrupted by user")
        print(" Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n Unexpected error: {e}")
        sys.exit(1)