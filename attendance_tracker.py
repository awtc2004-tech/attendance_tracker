#  py -m streamlit run attendance_tracker.py

import streamlit as st
import json
import os
import time
from datetime import date, datetime

# --- CONFIG ---
ROWS = ["ASM", "AP", "AFM", "D", "SES", "PT"]
WEEKS = list(range(1, 12))
CELL_COLORS = {
    "": "white",
    "Attended": "#00FF00",
    "Caught up": "#00BFFF",
    "Behind": "#FF4444"
}
STATES = ["Behind", "Caught up", "Attended"]
DATA_FILE = "progress.json"
TODO_FILE = "todos.json"
# --- COUNTDOWN CONFIG ---
# Set the target date (YYYY-MM-DD) for the countdown. Change as needed.
TARGET_DATE = "2025-12-31"
# How often (in seconds) the app should auto-refresh to update the countdown.
INTERVAL_SECONDS = 600
# Per-row target dates (override per subject). Edit values as needed.
# If a row is not present here, `TARGET_DATE` is used as fallback.
TARGET_DATES = {
    "AP": "2025-12-17",
    "ASM": "2025-12-19",
    "D": "2025-12-12",
    "PT": "2025-12-10",
    "SES": "2025-12-08",
    "AFM": "2026-04-01",
}

# --- LOAD / SAVE ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        # Normalize any missing or invalid states to the default 'Behind'
        for row in ROWS:
            for week in WEEKS:
                week_str = str(week)
                expected_len = 3 if row == "PT" else 2
                # Ensure week exists
                if week_str not in data.get(row, {}):
                    data.setdefault(row, {})[week_str] = ["Behind"] * expected_len
                else:
                    values = data[row][week_str]
                    # Fix length if needed
                    if len(values) != expected_len:
                        values = (values + ["Behind"] * expected_len)[:expected_len]
                    # Normalize each cell
                    for i, val in enumerate(values):
                        if val not in STATES:
                            values[i] = "Behind"
                    data[row][week_str] = values
        save_data(data)
        return data
    else:
        data = {row: {str(week): ["Behind"] * (3 if row == "PT" else 2) for week in WEEKS} for row in ROWS}
        save_data(data)
        return data

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_todos():
    """Load to-do notes per row from file."""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, "r") as f:
            return json.load(f)
    else:
        # Initialize empty to-dos for each row
        todos = {row: "" for row in ROWS}
        save_todos(todos)
        return todos

def save_todos(todos):
    """Save to-do notes to file."""
    with open(TODO_FILE, "w") as f:
        json.dump(todos, f, indent=4)


# --- APP START ---
st.set_page_config(page_title="Attendance Tracker", layout="wide")
st.title("📘 Attendance Tracker")

# legend removed — color indicated inline with each button

data = load_data()
changed = False

# Load to-do notes
todos = load_todos()

# Header: show week labels once at top
header_left, header_right = st.columns([1, max(10, len(WEEKS))])
with header_left:
    st.markdown("&nbsp;")
with header_right:
    header_week_cols = st.columns([1] * len(WEEKS))
    for i, week in enumerate(WEEKS):
        with header_week_cols[i]:
            st.markdown(f"<div style='font-size:18px;font-weight:700;text-align:center'>W{week}</div>", unsafe_allow_html=True)

# Auto-refresh to update countdown every INTERVAL_SECONDS seconds (changes query param to trigger rerun)
try:
    tick = int(time.time()) // INTERVAL_SECONDS
    # Use the supported API `st.set_query_params` when available to avoid deprecation warnings.
    if hasattr(st, "set_query_params"):
        st.set_query_params(_tick=tick)
    else:
        # Avoid calling deprecated APIs (like experimental_set_query_params) to prevent
        # the yellow deprecation box. On older Streamlit versions, skip setting
        # query params rather than invoking deprecated functions.
        pass
except Exception:
    # If query params cannot be set for some reason, continue without auto-refresh
    pass

def days_remaining_for(row):
    """Return a friendly countdown string for the given row."""
    date_str = TARGET_DATES.get(row, TARGET_DATE)
    try:
        target_dt = datetime.strptime(date_str, "%Y-%m-%d").date()
        today = date.today()
        delta = (target_dt - today).days
        if delta >= 0:
            return f"{delta} days remaining"
        else:
            return f"{abs(delta)} days past due"
    except Exception:
        return "Target date invalid"

for row in ROWS:
    # Insert a light grey divider between rows (skip before the first row)
    if row != ROWS[0]:
        st.markdown("<hr style='border:none;border-top:1px solid #e0e0e0;margin:8px 0;'>", unsafe_allow_html=True)
    # Create a left title column and a right compact grid for weeks
    left_col, right_col = st.columns([1, max(10, len(WEEKS))])
    with left_col:
        # Larger row title and orange countdown beneath (per-row)
        st.markdown(
            f"<div style='font-size:24px;font-weight:700'>{row}</div>"
            f"<div style='color:orange;font-size:18px;margin-top:4px'>{days_remaining_for(row)}</div>",
            unsafe_allow_html=True,
        )
    with right_col:
        # Create compact week columns
        week_cols = st.columns([1] * len(WEEKS))
        for i, week in enumerate(WEEKS):
            with week_cols[i]:
                for idx in range(3 if row == "PT" else 2):
                    key = f"{row}_{week}_{idx}"
                    current = data[row][str(week)][idx]
                    display = current or "—"
                    # Use colored emoji as part of the button label so the whole label is clickable
                    if current == "Behind" or not current:
                        label = f"🔴 {display}"
                    elif current == "Caught up":
                        label = f"🔵 {display}"
                    elif current == "Attended":
                        label = f"🟩 {display}"
                    else:
                        label = display

                    if st.button(label, key=key, help="Click to cycle state"):
                        next_state = STATES[(STATES.index(current) + 1) % len(STATES)]
                        data[row][str(week)][idx] = next_state
                        save_data(data)
                        st.rerun()

# --- SUMMARY TABLE ---
# Compute totals and render a 2x2 summary table (labels on left, counts on right)
total_cells = 0
behind_count = 0
for r in ROWS:
    for w in WEEKS:
        for v in data[r][str(w)]:
            total_cells += 1
            if v == "Behind":
                behind_count += 1
completed_count = total_cells - behind_count

st.markdown("---")
st.markdown("**Progress Summary**")
row1_col1, row1_col2 = st.columns([3, 1])
with row1_col1:
    st.markdown("**Completed**")
with row1_col2:
    st.markdown(f"<div style='font-size:20px'>{completed_count}</div>", unsafe_allow_html=True)

row2_col1, row2_col2 = st.columns([3, 1])
with row2_col1:
    st.markdown("**Not completed**")
with row2_col2:
    st.markdown(f"<div style='color:orange;font-size:20px'>{behind_count}</div>", unsafe_allow_html=True)

# --- TO-DO LIST SECTION ---
st.markdown("---")
st.markdown("## 📝 To-Do List")

# Create expandable tabs for each row
tabs = st.tabs(ROWS)
for tab, row in zip(tabs, ROWS):
    with tab:
        # Live text input for this row's to-do notes
        updated_todo = st.text_area(
            f"Notes for {row}:",
            value=todos.get(row, ""),
            height=600,
            key=f"todo_{row}",
            placeholder=f"Add your to-do items or notes for {row} here..."
        )
        # Auto-save when text changes
        if updated_todo != todos.get(row, ""):
            todos[row] = updated_todo
            save_todos(todos)
            st.success(f"✓ Notes saved for {row}", icon="💾")

