-- Smart Hostel database. Safe to run again: existing tables are never changed.
--
--     mysql -u root -p -e "source schema.sql"
--
-- It has no data. Add a starting menu and simulated demo data with:
--     python core/setup_menu.py
--     python core/generate_sample_data.py

CREATE DATABASE IF NOT EXISTS smart_hostel_db CHARACTER SET utf8mb4;
USE smart_hostel_db;

CREATE TABLE IF NOT EXISTS students (
    Student_ID INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Name       VARCHAR(100),
    Room_NO    VARCHAR(20),
    Department VARCHAR(50),
    Join_Date  DATE
);

-- One row per student, date and meal. A student with attendance cannot be deleted.
CREATE TABLE IF NOT EXISTS daily_attendance (
    Attendance_ID BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Student_ID    INT NOT NULL,
    Date          DATE NOT NULL,
    Meal_Type     ENUM('Breakfast', 'Lunch', 'Dinner') NOT NULL,
    Is_Present    TINYINT DEFAULT 1,
    Recorded_At   DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY Unique_Attendance (Student_ID, Date, Meal_Type),
    FOREIGN KEY (Student_ID) REFERENCES students (Student_ID)
);

CREATE TABLE IF NOT EXISTS daily_meal_summary (
    Summary_ID         BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Date               DATE NOT NULL,
    Meal_Type          ENUM('Breakfast', 'Lunch', 'Dinner') NOT NULL,
    Total_Present      INT NOT NULL,
    Food_Prepared_Kg   DECIMAL(8,2),
    Food_Consumed_Kg   DECIMAL(8,2),
    Wastage_Kg         DECIMAL(8,2),
    Predicted_Students INT,
    Prediction_Model   VARCHAR(50),
    Confidence_Score   DECIMAL(5,4),
    Decision_Quantity  DECIMAL(8,2),
    Created_At         DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY Unique_Summary (Date, Meal_Type)
);

-- An Impact_Factor below 1 marks a public holiday.
CREATE TABLE IF NOT EXISTS special_events (
    Event_ID      INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Event_Date    DATE NOT NULL,
    Event_Name    VARCHAR(100) NOT NULL,
    Impact_Factor DECIMAL(3,2) DEFAULT 1.00,
    description   TEXT
);

-- Amount_Per_Student is the raw weight (g) or number of pieces for one student.
CREATE TABLE IF NOT EXISTS menu_items (
    Item_ID            INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Name               VARCHAR(60) NOT NULL UNIQUE,
    Unit               ENUM('g', 'piece') NOT NULL,
    Amount_Per_Student DECIMAL(7,2) NOT NULL,
    CONSTRAINT Positive_Amount CHECK (Amount_Per_Student > 0)
);

CREATE TABLE IF NOT EXISTS weekly_menu (
    Menu_ID     INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    Day_Of_Week ENUM('Saturday', 'Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday') NOT NULL,
    Meal_Type   ENUM('Breakfast', 'Lunch', 'Dinner') NOT NULL,
    Item_ID     INT NOT NULL,
    UNIQUE KEY Unique_Menu_Item (Day_Of_Week, Meal_Type, Item_ID),
    FOREIGN KEY (Item_ID) REFERENCES menu_items (Item_ID)
);
