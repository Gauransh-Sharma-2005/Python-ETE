import sqlite3

import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure

import employee_db as db
from sales import OUTPUT_FILE, add_performance_columns


FILTERS = {
    "Gender": "Gender",
    "Department": "Department",
    "Region": "Region",
    "Motivation_Level": "Motivation level",
}
PERFORMANCE_COLORS = {
    "excellent": "#147D75",
    "good": "#4265AB",
    "Needs improvement": "#A45328",
    "Unrated": "#667387",
}
ACCENT = "#147D75"


def filter_employees(employees):
    st.sidebar.header("Filters")
    filtered = employees
    for column, label in FILTERS.items():
        options = sorted(employees[column].fillna("Unknown").unique())
        selected = st.sidebar.multiselect(label, options, key=column, placeholder="All")
        if selected:
            filtered = filtered.loc[filtered[column].fillna("Unknown").isin(selected)]
    return filtered


def display_metrics(employees):
    rated = employees["Overall_Performance"].dropna()
    achieved = rated.eq("excellent").sum()
    achievement = f"{achieved / len(rated):.1%}" if len(rated) else "—"

    revenue, target, hours, attainment = st.columns(4)
    for card, label, column, suffix in [
        (revenue, "Average revenue", "Revenue_Generated", ""),
        (target, "Average sales target", "Sales_Target", ""),
        (hours, "Average daily hours", "Working_Hours_Per_Day", " h"),
    ]:
        average = employees[column].mean()
        value = f"{average:,.2f}{suffix}" if pd.notna(average) else "—"
        card.metric(label, value, border=True)

    attainment.metric(
        "Met sales target",
        achievement,
        border=True,
        help="Percentage of rated employees whose revenue met or exceeded their target.",
    )
    if len(rated) < len(employees):
        st.caption(f"Target achievement is based on {len(rated):,} rated employees.")


def chart_axes():
    figure = Figure(figsize=(6.4, 3.1), layout="constrained", facecolor="white")
    axes = figure.subplots()
    axes.set_axisbelow(True)
    axes.grid(axis="y", color="#E5EAF0")
    axes.spines[["top", "right"]].set_visible(False)
    axes.spines[["left", "bottom"]].set_color("#CCD5DF")
    axes.tick_params(colors="#425166", length=0, pad=6)
    return figure, axes


def revenue_by_gender(employees):
    gender = employees["Gender"].fillna("Unknown")
    averages = employees.groupby(gender)["Revenue_Generated"].mean().dropna()
    if averages.empty:
        return None

    figure, axes = chart_axes()
    positions = np.arange(len(averages))
    bars = axes.bar(positions, averages.to_numpy(), color=ACCENT, width=0.58)
    axes.set_xticks(positions, averages.index)
    axes.bar_label(bars, fmt=lambda value: f"{value:,.0f}", padding=4, color="#17283B")
    axes.margins(y=0.18)
    axes.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    return figure


def performance_pie(employees):
    counts = employees["Overall_Performance"].fillna("Unrated").value_counts()
    counts = counts.reindex(PERFORMANCE_COLORS, fill_value=0)
    counts = counts[counts > 0]

    figure = Figure(figsize=(6.4, 3.1), layout="constrained", facecolor="white")
    axes = figure.subplots()
    wedges, _, _ = axes.pie(
        counts.to_numpy(),
        colors=[PERFORMANCE_COLORS[label] for label in counts.index],
        startangle=90,
        counterclock=False,
        autopct=lambda share: f"{share:.0f}%" if share >= 6 else "",
        textprops={"color": "white", "fontsize": 11, "weight": "bold"},
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
    )
    axes.legend(
        wedges,
        [f"{label.capitalize()} ({count:,})" for label, count in counts.items()],
        loc="center left",
        bbox_to_anchor=(0.97, 0.5),
        frameon=False,
        labelcolor="#17283B",
    )
    return figure


def revenue_histogram(employees, bins):
    revenue = employees["Revenue_Generated"].dropna()
    if revenue.empty:
        return None

    figure, axes = chart_axes()
    axes.hist(revenue, bins=bins, color=ACCENT, edgecolor="white", linewidth=1.0)
    axes.set(xlabel="Revenue generated", ylabel="Employees")
    axes.xaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    axes.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    return figure


def leads_scatter(employees):
    pairs = employees.dropna(subset=["Leads_Generated", "Revenue_Generated"])
    if pairs.empty:
        return None

    figure, axes = chart_axes()
    axes.scatter(
        pairs["Leads_Generated"], pairs["Revenue_Generated"],
        color="#4265AB", s=32, alpha=0.72, edgecolors="white", linewidths=0.45,
    )
    axes.set(xlabel="Leads generated", ylabel="Revenue generated")
    axes.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    axes.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    return figure


def display_chart(column, title, figure):
    with column.container(border=True):
        st.subheader(title)
        if figure is None:
            st.info("No matching records have the data needed for this chart.")
        else:
            st.pyplot(figure, width="stretch")


def display_dashboard(employees):
    st.title("Employee sales performance")
    filtered = filter_employees(employees)
    st.caption(f"{len(filtered):,} of {len(employees):,} employee records")
    st.sidebar.download_button(
        "Download filtered CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="filtered_employee_sales.csv",
        mime="text/csv",
        disabled=filtered.empty,
        on_click="ignore",
    )
    display_metrics(filtered)
    if filtered.empty:
        st.info("No employees match the selected filters.")
        return

    # Keep revenue bins fixed so distributions are comparable across filters.
    bins = np.histogram_bin_edges(employees["Revenue_Generated"].dropna(), bins=12)
    left, right = st.columns(2)
    display_chart(left, "Average revenue by gender", revenue_by_gender(filtered))
    display_chart(right, "Performance distribution", performance_pie(filtered))
    left, right = st.columns(2)
    display_chart(left, "Revenue distribution", revenue_histogram(filtered, bins))
    display_chart(right, "Leads and revenue", leads_scatter(filtered))

    st.subheader("Average revenue by training level")
    training = filtered["Training_Level"].fillna("Unknown").rename("Training level")
    summary = (
        filtered.groupby(training)["Revenue_Generated"]
        .agg(**{"Average revenue": "mean", "Revenue records": "count"})
        .sort_values("Average revenue", ascending=False)
        .reset_index()
    )
    st.dataframe(
        summary,
        hide_index=True,
        width="stretch",
        column_config={"Average revenue": st.column_config.NumberColumn(format="%.2f")},
    )


def employee_form(key, submit_label, record=None):
    record = record or {}
    values = {}
    with st.form(key):
        columns = st.columns(3)
        for index, (field, kind) in enumerate(db.FIELD_TYPES.items()):
            column = columns[index % len(columns)]
            label = field.replace("_", " ").capitalize()
            field_key = f"{key}:{field}"
            value = record.get(field)
            if kind is str:
                values[field] = column.text_input(label, value=value or "", key=field_key)
            else:
                is_conversion = field == "Conversion_Rate"
                values[field] = column.number_input(
                    label,
                    value=value,
                    step=1 if kind is int else 0.001 if is_conversion else 0.01,
                    format="%.3f" if is_conversion else None,
                    key=field_key,
                )
        submitted = st.form_submit_button(submit_label, type="primary")
    return values if submitted else None


def save_feedback(message):
    st.session_state["employee_feedback"] = message
    st.rerun()


def search_and_edit_employee():
    with st.form("employee_search"):
        employee_id = st.number_input("Employee ID", min_value=1, step=1, value=None)
        searched = st.form_submit_button("Find employee")

    if searched:
        st.session_state["selected_employee_id"] = employee_id
        if employee_id is None:
            st.error("Enter an employee ID.")

    selected_id = st.session_state.get("selected_employee_id")
    if selected_id is None:
        return

    try:
        record = db.find_employee(selected_id)
    except sqlite3.Error as error:
        st.error(f"Could not retrieve employee ID {selected_id}. {error}")
        return
    if record is None:
        st.error(f"No employee found for ID {selected_id}.")
        return

    st.subheader(f"Employee ID {selected_id}")
    changes = employee_form(f"edit:{selected_id}", "Save changes", record)
    if changes is not None:
        try:
            updated = db.update_employee(selected_id, changes)
        except (sqlite3.Error, ValueError, OverflowError) as error:
            st.error(f"Could not update employee ID {selected_id}. {error}")
        else:
            if updated:
                save_feedback(f"Employee ID {selected_id} updated.")
            st.error(f"Employee ID {selected_id} no longer exists.")

    with st.popover("Delete employee"):
        st.write(f"Delete employee ID {selected_id} from the database?")
        confirmed = st.button("Confirm deletion", key=f"delete:{selected_id}")
    if confirmed:
        try:
            deleted = db.delete_employee(selected_id)
        except sqlite3.Error as error:
            st.error(f"Could not delete employee ID {selected_id}. {error}")
        else:
            if deleted:
                st.session_state.pop("selected_employee_id", None)
                save_feedback(f"Employee ID {selected_id} deleted.")
            st.error(f"Employee ID {selected_id} no longer exists.")


def display_employee_management(employees):
    st.title("Employee records")
    feedback = st.session_state.pop("employee_feedback", None)
    if feedback:
        st.success(feedback)

    search_tab, add_tab = st.tabs(["Find, edit, or delete", "Add employee"])
    with search_tab:
        search_and_edit_employee()
    with add_tab:
        add_form_key = f"add:{st.session_state.get('last_created_employee_id', 0)}"
        values = employee_form(add_form_key, "Create employee")
        if values is not None:
            try:
                employee_id = db.create_employee(values)
            except (sqlite3.Error, ValueError, OverflowError) as error:
                st.error(f"Could not create the employee. {error}")
            else:
                st.session_state["last_created_employee_id"] = employee_id
                save_feedback(f"Employee created with ID {employee_id}.")

    st.caption(f"{len(employees):,} employee records")
    labels = {field: field.replace("_", " ").capitalize() for field in employees.columns}
    labels["Employee_ID"] = st.column_config.NumberColumn("Employee ID", format="%d", pinned=True)
    st.dataframe(
        employees.sort_values("Employee_ID", ascending=False),
        column_config=labels,
        hide_index=True,
        width="stretch",
    )


def main():
    st.set_page_config(page_title="Employee sales performance", layout="wide")
    try:
        db.initialize_database(OUTPUT_FILE)
        records = db.list_employees()
    except FileNotFoundError:
        st.error("Run `python sales.py` to generate the CSV for the first database import.")
        return
    except (sqlite3.Error, OSError, ValueError, OverflowError) as error:
        st.error(f"Could not load the employee database. {error}")
        return

    employees = pd.DataFrame.from_records(records, columns=["Employee_ID", *db.FIELD_TYPES])
    add_performance_columns(employees)
    view = st.sidebar.radio("View", ["Dashboard", "Employees"], key="app_view")
    if view == "Employees":
        display_employee_management(employees)
    else:
        display_dashboard(employees)


if __name__ == "__main__":
    main()
