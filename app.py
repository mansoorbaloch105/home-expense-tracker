import sqlite3
from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

# Page Configuration
st.set_page_config(
    page_title="Home Expense Tracker", page_icon="💰", layout="wide"
)

# Initialize Database
def init_db():
    conn = sqlite3.connect("home_expenses.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT
        )
    """
    )
    conn.commit()
    conn.close()

init_db()

# Database Helper Functions
def add_transaction(date, category, tx_type, amount, description):
    conn = sqlite3.connect("home_expenses.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO expenses (date, category, type, amount, description) VALUES (?, ?, ?, ?, ?)",
        (date, category, tx_type, amount, description),
    )
    conn.commit()
    conn.close()

def load_data():
    conn = sqlite3.connect("home_expenses.db")
    df = pd.read_sql_query("SELECT * FROM expenses", conn)
    conn.close()
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df

# Sidebar Navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose View",
    ["Dashboard & Analytics", "Add Transaction", "Daily / Monthly / Yearly Reports"],
)

df = load_data()

# --- PAGE 1: DASHBOARD & ANALYTICS ---
if page == "Dashboard & Analytics":
    st.title("🏠 Home Expense Dashboard")
    st.markdown("Overview of your financial cash flow, category distributions, and spending trends.")

    if df.empty:
        st.info(
            "No transactions recorded yet. Use the 'Add Transaction' tab or sidebar to add your first entry."
        )
    else:
        total_income = df[df["type"] == "Income"]["amount"].sum()
        total_expense = df[df["type"] == "Expense"]["amount"].sum()
        net_balance = total_income - total_expense

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Income", f"${total_income:,.2f}")
        col2.metric("Total Expenses", f"${total_expense:,.2f}")
        col3.metric("Net Balance", f"${net_balance:,.2f}")

        st.divider()

        col_chart1, col_chart2 = st.columns(2)

        with col_chart1:
            st.subheader("Expenses by Category")
            expense_df = df[df["type"] == "Expense"]
            if not expense_df.empty:
                cat_summary = (
                    expense_df.groupby("category")["amount"]
                    .sum()
                    .reset_index()
                )
                fig_pie = px.pie(
                    cat_summary,
                    names="category",
                    values="amount",
                    hole=0.4,
                    color_discrete_sequence=px.colors.sequential.Teal,
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.write("No expense records available for charting.")

        with col_chart2:
            st.subheader("Monthly Spending Trend")
            if not expense_df.empty:
                expense_df["year_month"] = (
                    expense_df["date"].dt.to_period("M").astype(str)
                )
                monthly_summary = (
                    expense_df.groupby("year_month")["amount"]
                    .sum()
                    .reset_index()
                )
                fig_bar = px.bar(
                    monthly_summary,
                    x="year_month",
                    y="amount",
                    labels={
                        "year_month": "Month",
                        "amount": "Total Amount ($)",
                    },
                    color_discrete_sequence=["#2C3E50"],
                )
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.write("No monthly records available.")

        st.subheader("Recent Transactions Ledger")
        st.dataframe(
            df.sort_values(by="date", ascending=False),
            use_container_width=True,
        )

# --- PAGE 2: ADD TRANSACTION ---
elif page == "Add Transaction":
    st.title("➕ Add New Transaction")
    st.markdown("Record your daily income or expenses instantly.")

    with st.form("transaction_form", clear_on_submit=True):
        tx_date = st.date_input("Date", value=datetime.today())
        tx_type = st.selectbox("Type", ["Expense", "Income"])
        category = st.selectbox(
            "Category",
            [
                "Groceries",
                "Utilities",
                "Housing",
                "Transport",
                "Dining Out",
                "Entertainment",
                "Healthcare",
                "Salary",
                "Investments",
                "Other",
            ],
        )
        amount = st.number_input("Amount ($)", min_value=0.01, step=1.00)
        description = st.text_input(
            "Description / Notes (Optional)", placeholder="e.g., Weekly grocery run"
        )

        submitted = st.form_submit_button("Save Transaction")
        if submitted:
            add_transaction(
                tx_date.strftime("%Y-%m-%d"),
                category,
                tx_type,
                amount,
                description,
            )
            st.success(
                f"Successfully recorded ${amount:.2f} under [{category}]!"
            )

# --- PAGE 3: REPORTS ---
elif page == "Daily / Monthly / Yearly Reports":
    st.title("📊 Detailed Financial Reports")

    if df.empty:
        st.info("No data available to generate reports.")
    else:
        report_type = st.selectbox(
            "Select Report View", ["Daily Report", "Monthly Report", "Yearly Report"]
        )

        expense_df = df[df["type"] == "Expense"].copy()

        if report_type == "Daily Report":
            st.subheader("📅 Daily Breakdown")
            selected_date = st.date_input(
                "Pick Date", value=datetime.today()
            )
            date_str = pd.to_datetime(selected_date)
            daily_data = expense_df[expense_df["date"] == date_str]

            if daily_data.empty:
                st.warning("No expenses recorded for this specific date.")
            else:
                st.metric(
                    f"Total Spent on {selected_date}",
                    f"${daily_data['amount'].sum():,.2f}",
                )
                st.dataframe(daily_data[["category", "amount", "description"]], use_container_width=True)

        elif report_type == "Monthly Report":
            st.subheader("🗓️ Monthly Summary")
            expense_df["year_month"] = (
                expense_df["date"].dt.to_period("M").astype(str)
            )
            months = sorted(expense_df["year_month"].unique(), reverse=True)

            if not months:
                st.warning("No monthly data available.")
            else:
                selected_month = st.selectbox("Select Month", months)
                monthly_data = expense_df[
                    expense_df["year_month"] == selected_month
                ]

                st.metric(
                    f"Total Spent in {selected_month}",
                    f"${monthly_data['amount'].sum():,.2f}",
                )
                
                cat_breakdown = (
                    monthly_data.groupby("category")["amount"]
                    .sum()
                    .reset_index()
                )
                st.bar_chart(
                    cat_breakdown.set_index("category")["amount"]
                )
                st.dataframe(monthly_data[["date", "category", "amount", "description"]], use_container_width=True)

        elif report_type == "Yearly Report":
            st.subheader("📈 Yearly Financial Overview")
            expense_df["year"] = expense_df["date"].dt.year.astype(str)
            years = sorted(expense_df["year"].unique(), reverse=True)

            if not years:
                st.warning("No yearly data available.")
            else:
                selected_year = st.selectbox("Select Year", years)
                yearly_data = expense_df[expense_df["year"] == selected_year]

                st.metric(
                    f"Total Yearly Spend ({selected_year})",
                    f"${yearly_data['amount'].sum():,.2f}",
                )
                
                monthly_trend = (
                    yearly_data.groupby(yearly_data["date"].dt.to_period("M"))["amount"]
                    .sum()
                    .reset_index()
                )
                monthly_trend["date"] = monthly_trend["date"].astype(str)
                
                st.line_chart(
                    monthly_trend.set_index("date")["amount"]
                )
                st.dataframe(yearly_data[["date", "category", "amount", "description"]], use_container_width=True)