<p align="center">
  <img src="docs/images/banner.png" alt="SmartHostel AI: AI meal demand forecasting. The dashboard is shown on a computer and on a phone." width="100%">
</p>

<h1 align="center">SmartHostel AI: Meal Demand Forecasting &amp; Kitchen Planning System</h1>

<p align="center">
  A web app that predicts how many students will eat each hostel meal,<br>
  then tells the kitchen how much rice, dal, fish and vegetables to cook.
</p>

<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-F5A623?logo=python&logoColor=white">
  <img alt="Flask 3.1" src="https://img.shields.io/badge/Flask-3.1-1A1D27?logo=flask&logoColor=white">
  <img alt="MySQL 8" src="https://img.shields.io/badge/MySQL-8-14968A?logo=mysql&logoColor=white">
  <img alt="scikit-learn 1.9" src="https://img.shields.io/badge/scikit--learn-1.9-F5A623?logo=scikitlearn&logoColor=white">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-14968A"></a>
</p>

<p align="center">
  <a href="#screenshots">Screenshots</a> |
  <a href="#how-it-works">How it works</a> |
  <a href="#results">Results</a> |
  <a href="#run-it-on-your-computer">Run it</a> |
  <a href="#project-structure">Structure</a>
</p>

## The problem

A hostel kitchen has to decide how much to cook before it knows who will eat. Many students
go home at the weekend or on a holiday, and some skip breakfast. Cook too much and food is
thrown away. Cook too little and students go hungry.

SmartHostel AI learns from past attendance and gives the mess manager a cooking list for
tomorrow: the number of students expected at each meal, and the kilograms and pieces of
each food to prepare.

> [!NOTE]
> All students, attendance and food records in this project are **simulated**. Only the public
> holiday dates are real (Bangladesh). See [data/README.md](data/README.md).

## Screenshots

**Dashboard.** Tomorrow's cooking list is the first thing the manager sees.

<img src="static/images/app-dashboard.webp" alt="Dashboard with the cooking list for tomorrow: expected students and food amounts for breakfast, lunch and dinner" width="100%">

<table>
  <tr>
    <td width="50%" valign="top">
      <b>Seven-day forecast</b><br>Expected students for every meal of the coming week.<br><br>
      <img src="static/images/app-predict.webp" alt="Bar chart and daily cards with the expected students for the next seven days">
    </td>
    <td width="50%" valign="top">
      <b>Record a meal</b><br>Tick who ate and save the whole hostel at once.<br><br>
      <img src="static/images/app-record-meal.webp" alt="List of students with a tick box for each one who ate lunch">
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <b>Weekly menu</b><br>Choose the food for each meal and the amount per student.<br><br>
      <img src="static/images/app-menu.webp" alt="Weekly menu with the food for each day and meal">
    </td>
    <td width="50%" valign="top">
      <b>Reports</b><br>See attendance by meal and by student.<br><br>
      <img src="static/images/app-reports.webp" alt="Reports page with attendance charts">
    </td>
  </tr>
  <tr>
    <td colspan="2" valign="top">
      <b>Food wastage</b><br>See what was left over, and what cooking for the forecast would have saved or left short.<br><br>
      <img src="static/images/app-wastage.webp" alt="Food wastage page: weights of each meal compared with the food needed for the forecast">
    </td>
  </tr>
</table>

<table>
  <tr>
    <td width="72%" valign="top">
      <b>Dark theme</b><br>Light is the default. One click switches.<br><br>
      <img src="docs/images/dark-theme.webp" alt="Prediction page in the dark theme">
    </td>
    <td width="28%" valign="top">
      <b>On a phone</b><br>Every page fits a small screen.<br><br>
      <img src="static/images/app-phone.webp" alt="Dashboard on a phone">
    </td>
  </tr>
</table>

## Features

- **Cooking list:** turns the forecast and the weekly menu into kilograms and pieces.
- **Forecast:** breakfast, lunch and dinner for the next seven days, aware of weekends and public holidays.
- **Students:** add, edit, delete, search and filter.
- **Attendance:** record a whole meal at once or one student at a time, and correct mistakes later.
- **Food wastage:** record what was cooked and left over, and see what cooking for the forecast would have saved or left short.
- **Reports:** attendance by meal and by student, and who eats least often. Every report downloads as a CSV file for Excel.
- **Retraining:** one button trains the model again on the latest attendance.
- **Safe by default:** login with a hashed password, CSRF protection, input checks on the server and clear error messages.
- **Console menu:** the main tasks also work without a browser.

## How it works

```mermaid
flowchart LR
    A[Record who ate] --> B[(MySQL)]
    B --> C[Prepare the data]
    C --> D[Compare 4 models]
    D --> E[Keep the best one]
    E --> F[Expected students]
    G[Weekly menu] --> H[Cooking list]
    F --> H
```

1. **Input.** The model looks at four things: the weekday, the meal, whether it is the weekend
   (Friday and Saturday) and whether it is a public holiday.
2. **Output.** It predicts the *share* of students who will eat, from 0 to 1. That share is
   multiplied by the number of students registered today, so the forecast follows the hostel
   as it grows and can never be negative or larger than the hostel.
3. **Choosing a model.** Four models are compared on days that come *after* the days they
   learned from, as in real use. A more complex model must be at least 5% better to be chosen.
4. **Cooking list.** Expected students x amount per student = food to prepare.

## Results

The chosen model is **Ridge Regression**. On 111 meals it had never seen
(25 November to 31 December 2026), it was off by about **5 students per meal**, when about
110 students ate on average.

| Test on unseen days | Average error |
|---|---|
| Always guessing the average | 26.86 students |
| **SmartHostel AI** | **5.45 students** |

The model explains about 96% of the ups and downs in attendance (R² = 0.956).

<details>
<summary><b>How the four models compared</b></summary>

Average error in cross-validation on the 441 training meals. Lower is better.

| Model | Average error |
|---|---|
| Overall average (baseline) | 27.03 students |
| Linear Regression | 10.01 students |
| Random Forest | 8.94 students |
| **Ridge Regression** with feature pairs | **8.23 students** |

Ridge Regression also learns pairs such as "Friday breakfast" or "holiday lunch", which plain
Linear Regression cannot.

</details>

These scores come from simulated data. They show that the system works, not how accurate it
would be in a real hostel. Every training run saves its scores in
[ml/model_metrics.json](ml/model_metrics.json).

## Run it on your computer

You need [Python 3.12](https://www.python.org/downloads/), [MySQL 8](https://dev.mysql.com/downloads/) and Git.

**1. Get the code**

```bash
git clone https://github.com/AR-Rahman-Iftekhar-Shovon/AI-Powered-Smart-Hostel-Meal-Demand-Forecasting.git
cd AI-Powered-Smart-Hostel-Meal-Demand-Forecasting
```

**2. Install the packages**

On Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**3. Create the tables**

```bash
mysql -u root -p -e "source schema.sql"
```

If `mysql` is not found, open [schema.sql](schema.sql) in MySQL Workbench and run it.

**4. Add your settings**

Copy `core/config.py.example` to `core/config.py`, then fill in:

| Setting | Value |
|---|---|
| `password` | Your MySQL password |
| `SECRET_KEY` | The output of `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_PASSWORD_HASH` | The output of the command below, which asks you to choose a login password |

```bash
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass()))"
```

Git ignores `core/config.py`, so your passwords stay on your computer.

**5. Add the menu and demo data, then train**

```bash
python core/setup_menu.py
python core/generate_sample_data.py
python ml/pipeline.py
```

> [!WARNING]
> `generate_sample_data.py` replaces all students and attendance in the database. It asks you
> to type `replace` first.

**6. Start the app**

```bash
python app.py
```

Open http://localhost:5000 and log in as `admin` with the password you chose.

<details>
<summary><b>Other commands</b></summary>

| Command | What it does |
|---|---|
| `python main.py` | Console menu |
| `python ml/predict.py` | Print the forecast and food for the next 7 days |
| `python ml/pipeline.py` | Retrain on the latest attendance |

</details>

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests cover login, every page, the forms, the forecast rules and training. They create
their own database, `smart_hostel_pytest`, and remove it afterwards, so your data is never changed.

## Database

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
    special_events {
        int Event_ID PK
        date Event_Date
        varchar Event_Name
        decimal Impact_Factor
    }
```

Each student has one attendance row per date and meal. Public holidays are stored in
`special_events`. A sixth table, `daily_meal_summary`, keeps meal totals and food weights.
All tables are in [schema.sql](schema.sql), and
[docs/database_schema.md](docs/database_schema.md) explains every table and design choice.

## Project structure

```text
app.py              Web app: every page and form
main.py             Console menu
schema.sql          Database tables
core/               Database access, input checks, menu and demo data
ml/                 Data preparation, training, forecasting and the saved model
analytics/          Data exploration
data/               Simulated training and test data
templates/          HTML pages
static/             CSS, JavaScript and images
docs/               Database notes and README images
tests/              Automated tests
```

**Built with** Python, Flask, MySQL, pandas, scikit-learn, JavaScript, Bootstrap 5 and Chart.js.

## Next steps

- Record how much food was cooked and eaten, and compare it with the forecast
- Export reports as CSV

## Developer

**AR Rahman Iftekhar Shovon**, AI Engineer, Data Scientist & Researcher

[GitHub](https://github.com/AR-Rahman-Iftekhar-Shovon) |
[LinkedIn](https://www.linkedin.com/in/ar-rahman-iftekhar-shovon/) |
[ar.rahmaniftekharshovon@gmail.com](mailto:ar.rahmaniftekharshovon@gmail.com)

Released under the [MIT License](LICENSE).
