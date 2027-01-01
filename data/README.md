# About this data

**The attendance data in this folder is simulated. It does not describe real people.**

No public dataset with daily breakfast, lunch and dinner counts for a student hostel
could be found with a licence that allows sharing it, so `core/generate_sample_data.py`
invents 160 students and simulates who eats each meal from 1 July 2026. The
public holiday dates are real (Bangladesh). The habits are assumptions: fewer students on
Friday and Saturday, many go home on holidays, and some skip breakfast.

Model scores measured on this data show that the system works. They do not show how
accurate it would be in a real hostel.

| File | Content |
|---|---|
| `attendance_summary.csv` | One row per meal: registered students, students who ate, holiday or not |
| `attendance_features.csv` | The same rows with weekday, weekend flag and attendance rate |
| `train_data.csv` | The older 80% of days |
| `test_data.csv` | The newest 20% of days |
