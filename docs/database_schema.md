# Database design

Smart Hostel keeps its data in one MySQL database, `smart_hostel_db`. It stores the
students, who ate which meal, the weekly food menu and the public holidays. The forecast
model learns from these tables.

[schema.sql](../schema.sql) creates the database and all six tables. This page explains what
each table is for and why it is built that way.

> The project's demo data is simulated. No real student is in it.

## Tables at a glance

| Table | One row is | Used for |
|---|---|---|
| `students` | one student | the student list |
| `daily_attendance` | one student at one meal on one date | attendance, reports, training the model |
| `daily_meal_summary` | one meal on one date | meal totals, food weights, saved forecasts |
| `special_events` | one public holiday | the forecast, because fewer students eat on holidays |
| `menu_items` | one food, such as rice or egg | the amount to cook for one student |
| `weekly_menu` | one food at one meal of the week | the weekly menu and the cooking list |

## ER diagram

```mermaid
erDiagram
    students ||--o{ daily_attendance : "eats or skips"
    menu_items ||--o{ weekly_menu : "is served in"
    students {
        int Student_ID PK
        varchar Name
        varchar Room_NO
        varchar Department
        date Join_Date
    }
    daily_attendance {
        bigint Attendance_ID PK
        int Student_ID FK
        date Date
        enum Meal_Type
        tinyint Is_Present
        datetime Recorded_At
    }
    daily_meal_summary {
        bigint Summary_ID PK
        date Date
        enum Meal_Type
        int Total_Present
        decimal Food_Prepared_Kg
        decimal Food_Consumed_Kg
        decimal Wastage_Kg
        int Predicted_Students
        varchar Prediction_Model
        decimal Confidence_Score
        decimal Decision_Quantity
        datetime Created_At
    }
    special_events {
        int Event_ID PK
        date Event_Date
        varchar Event_Name
        decimal Impact_Factor
        text description
    }
    menu_items {
        int Item_ID PK
        varchar Name
        enum Unit
        decimal Amount_Per_Student
    }
    weekly_menu {
        int Menu_ID PK
        enum Day_Of_Week
        enum Meal_Type
        int Item_ID FK
    }
```

Two relationships are foreign keys, shown as lines. The other tables are matched by value:

- `daily_meal_summary` and `daily_attendance` share `Date` and `Meal_Type`.
- `special_events` is matched to a meal by its date.
- `weekly_menu` is matched to a meal by the day of the week and `Meal_Type`.

## Table details

### students

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Student_ID` | INT | primary key, automatic | Number of the student |
| `Name` | VARCHAR(100) | | Full name |
| `Room_NO` | VARCHAR(20) | | Room, such as A-101 |
| `Department` | VARCHAR(50) | | Department, such as CSE |
| `Join_Date` | DATE | | First day in the hostel |

The database allows these fields to be empty. The app checks that the name, room and
department are filled in before it adds a student.

### daily_attendance

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Attendance_ID` | BIGINT | primary key, automatic | Number of the record |
| `Student_ID` | INT | required, foreign key to `students` | Who |
| `Date` | DATE | required | Which day |
| `Meal_Type` | ENUM | required | Breakfast, Lunch or Dinner |
| `Is_Present` | TINYINT | default 1 | 1 = ate, 0 = did not eat |
| `Recorded_At` | DATETIME | default now | When it was recorded |

`Unique_Attendance (Student_ID, Date, Meal_Type)` allows only one row per student, date and
meal, so nobody is counted twice.

### daily_meal_summary

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Summary_ID` | BIGINT | primary key, automatic | Number of the row |
| `Date` | DATE | required | Which day |
| `Meal_Type` | ENUM | required | Breakfast, Lunch or Dinner |
| `Total_Present` | INT | required | Students who ate |
| `Food_Prepared_Kg` | DECIMAL(8,2) | | Food cooked |
| `Food_Consumed_Kg` | DECIMAL(8,2) | | Food eaten |
| `Wastage_Kg` | DECIMAL(8,2) | | Food left over: cooked minus eaten |
| `Predicted_Students` | INT | | Saved forecast |
| `Prediction_Model` | VARCHAR(50) | | Model that made the forecast |
| `Confidence_Score` | DECIMAL(5,4) | | Not used by the app |
| `Decision_Quantity` | DECIMAL(8,2) | | Not used by the app |
| `Created_At` | DATETIME | default now | When the row was made |

`Unique_Summary (Date, Meal_Type)` allows only one row per meal.

- A saved forecast can be in the table before the meal happens. `Total_Present` is then 0,
  which means "not recorded yet" and not "nobody ate".
- Forecasts are saved from the console menu. The web pages calculate them when they are opened.
- The food weights are entered on the Food Wastage page. The demo data has simulated ones. That page
  uses the saved forecast of a meal, or calculates one if none was saved.

### special_events

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Event_ID` | INT | primary key, automatic | Number of the event |
| `Event_Date` | DATE | required | Which day |
| `Event_Name` | VARCHAR(100) | required | Name of the holiday |
| `Impact_Factor` | DECIMAL(3,2) | default 1.00 | Below 1 means fewer students are expected |
| `description` | TEXT | | Notes |

The app treats a date as a public holiday when `Impact_Factor` is below 1. The size of the
number is not used. The model learns the effect of holidays from the attendance.

### menu_items

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Item_ID` | INT | primary key, automatic | Number of the food |
| `Name` | VARCHAR(60) | required, unique | Name of the food |
| `Unit` | ENUM | required | `g` or `piece` |
| `Amount_Per_Student` | DECIMAL(7,2) | required, more than 0 | Raw weight or pieces for one student |

### weekly_menu

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `Menu_ID` | INT | primary key, automatic | Number of the row |
| `Day_Of_Week` | ENUM | required | Saturday to Friday |
| `Meal_Type` | ENUM | required | Breakfast, Lunch or Dinner |
| `Item_ID` | INT | required, foreign key to `menu_items` | Food that is served |

`Unique_Menu_Item (Day_Of_Week, Meal_Type, Item_ID)` stops the same food from being added to
a meal twice.

## How the database protects the data

| Mistake | What stops it |
|---|---|
| Recording the same meal twice for a student | `Unique_Attendance` |
| Attendance for a student who does not exist | Foreign key on `Student_ID` |
| Deleting a student who has attendance | The same foreign key. There is no cascade, so the history is kept. |
| Deleting a food that is on the menu | Foreign key on `Item_ID` |
| A food with an amount of 0 or less | `Positive_Amount` check |
| An unknown meal, day or unit | `ENUM` types |
| A total that does not match the attendance | Both tables are saved in one transaction |

Values from forms are sent as parameters (`%s`) and are never joined into the SQL text. This
prevents SQL injection.

## Normalization

- **First normal form:** every column holds one value. A meal with five foods is five rows in
  `weekly_menu`, not a list in one column.
- **Second normal form:** every table has a single-column primary key, and no column depends on
  only part of a unique key. The name of a student is only in `students`.
- **Third normal form:** in five tables, no column depends on another column that is not a key.
  The amount of a food is only in `menu_items`, so changing it once changes every meal.

`daily_meal_summary` breaks the third normal form on purpose. `Total_Present` can be counted
from `daily_attendance`, and `Wastage_Kg` can be calculated from the other two weights. Keeping
them makes reports simple. The risk is that a total becomes wrong, so every change to
attendance also updates `Total_Present` before the commit (`refresh_meal_summary()`).

## Indexes

MySQL makes an index for every primary key and unique key:

- `Unique_Attendance (Student_ID, Date, Meal_Type)` also serves the foreign key and makes the
  attendance of one student fast to find.
- `Unique_Summary (Date, Meal_Type)` finds one meal directly.
- `Unique_Menu_Item (Day_Of_Week, Meal_Type, Item_ID)` finds the menu of one meal directly.
- `weekly_menu` also has an index on `Item_ID` for its foreign key.

There is no index that starts with `Date` in `daily_attendance`. It is not needed for the
present amount of data. A much larger hostel could add one.

## How the code uses the database

| File | What it does |
|---|---|
| `core/db_connection.py` | Opens and closes connections. Each function opens its own. There is no connection pool. |
| `core/crud_operations.py` | Adds, reads, changes and deletes students and attendance. Saves forecasts. |
| `core/food_records.py` | Saves the food weights of a meal and compares them with the forecast |
| `core/menu_operations.py` | Reads and changes the menu, and works out the food to cook |
| `core/advanced_queries.py` | Report queries with joins, grouping, `HAVING`, `CASE` and a subquery |
| `core/data_to_pandas.py` | Turns attendance into the training data for the model |

From attendance to forecast:

1. Attendance is saved in `daily_attendance`.
2. Training reads it with pandas and learns the share of students who eat at each kind of meal.
3. The model predicts that share for the coming days. It is multiplied by the current number of
   students.
4. The forecast is multiplied by the amounts in `menu_items`. The result is the cooking list.

## Example queries

Students who ate less than 60% of their meals, as on the Reports page:

```sql
SELECT s.Name,
       AVG(da.Is_Present) * 100 AS attendance_rate
FROM students s
JOIN daily_attendance da ON da.Student_ID = s.Student_ID
GROUP BY s.Student_ID, s.Name
HAVING attendance_rate < 60
ORDER BY attendance_rate;
```

The average number of students at each meal:

```sql
SELECT Meal_Type, ROUND(AVG(present)) AS average_students
FROM (
    SELECT Date, Meal_Type, SUM(Is_Present) AS present
    FROM daily_attendance
    GROUP BY Date, Meal_Type
) AS meals
GROUP BY Meal_Type;
```

Everything served on Sunday:

```sql
SELECT wm.Meal_Type, mi.Name, mi.Amount_Per_Student, mi.Unit
FROM weekly_menu wm
JOIN menu_items mi ON mi.Item_ID = wm.Item_ID
WHERE wm.Day_Of_Week = 'Sunday'
ORDER BY wm.Meal_Type, mi.Name;
```

---

Designed by AR Rahman Iftekhar Shovon for the courses Database Management Systems and Software
Development Project, February 2026. Last updated January 2027.
