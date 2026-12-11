import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="FHS Health Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("Framingham Heart Study (FHS) Dashboard")
st.caption("Interactive exploration of demographic characteristics, cardiovascular outcomes and risk factors.")

DATA_FILE = Path(__file__).parent / "fhs_full.csv"

@st.cache_data
def load_data(uploaded_file=None):
    if uploaded_file is not None:
        data = pd.read_csv(uploaded_file)
    elif DATA_FILE.exists():
        data = pd.read_csv(DATA_FILE)
    else:
        return None

    # Standardize text fields while preserving missing values.
    for col in data.select_dtypes(include="object").columns:
        data[col] = data[col].astype("string").str.strip()
    return data

uploaded = st.sidebar.file_uploader("Upload fhs_full.csv", type=["csv"])
df = load_data(uploaded)

if df is None:
    st.info(
        "Upload **fhs_full.csv** using the sidebar, or place it in the same "
        "GitHub repository folder as app.py."
    )
    st.stop()

st.sidebar.header("Dashboard filters")

# Filters use the first examination's demographic fields.
filtered = df.copy()

if "sex1" in filtered.columns:
    sex_values = sorted(filtered["sex1"].dropna().astype(str).unique().tolist())
    selected_sex = st.sidebar.multiselect("Sex", sex_values, default=sex_values)
    if selected_sex:
        filtered = filtered[filtered["sex1"].astype(str).isin(selected_sex)]

if "age1" in filtered.columns and filtered["age1"].notna().any():
    age_min = int(filtered["age1"].min())
    age_max = int(filtered["age1"].max())
    age_range = st.sidebar.slider(
        "Age at first examination",
        min_value=age_min,
        max_value=age_max,
        value=(age_min, age_max),
    )
    filtered = filtered[filtered["age1"].between(age_range[0], age_range[1])]

outcome_options = {
    "Any cardiovascular disease (cvd)": "cvd",
    "Coronary heart disease (anychd)": "anychd",
    "Stroke": "stroke",
    "Death": "death",
}
available_outcomes = {label: col for label, col in outcome_options.items() if col in filtered.columns}
selected_outcome_label = st.sidebar.selectbox(
    "Outcome filter",
    ["All participants"] + list(available_outcomes.keys()),
)
if selected_outcome_label != "All participants":
    outcome_col = available_outcomes[selected_outcome_label]
    filtered = filtered[filtered[outcome_col].astype(str).str.lower().isin(["yes", "1", "true"])]

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters in the sidebar.")
    st.stop()

def yes_count(series):
    values = series.astype("string").str.lower()
    return int(values.isin(["yes", "1", "true"]).sum())

# KPI row
total = len(filtered)
death_n = yes_count(filtered["death"]) if "death" in filtered else 0
cvd_n = yes_count(filtered["cvd"]) if "cvd" in filtered else 0
mean_age = filtered["age1"].mean() if "age1" in filtered else float("nan")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Participants", f"{total:,}")
k2.metric("Deaths recorded", f"{death_n:,}", f"{death_n / total:.1%}" if total else "—")
k3.metric("CVD cases", f"{cvd_n:,}", f"{cvd_n / total:.1%}" if total else "—")
k4.metric("Mean age at exam 1", f"{mean_age:.1f}" if pd.notna(mean_age) else "—")

st.divider()

# 1. Age distribution
st.subheader("1. Age distribution")
if "age1" in filtered:
    age_data = filtered.dropna(subset=["age1"])
    fig1 = px.histogram(
        age_data, x="age1", nbins=20,
        labels={"age1": "Age (years)", "count": "Participants"},
        title="Age at first examination",
    )
    fig1.update_layout(bargap=0.08)
    st.plotly_chart(fig1, use_container_width=True)
else:
    st.info("The age1 variable is not available.")

# 2. Health outcomes
st.subheader("2. Health outcomes")
outcome_cols = [c for c in ["death", "cvd", "anychd", "hospmi", "stroke", "angina", "hyperten"] if c in filtered]
if outcome_cols:
    outcome_labels = {
        "death": "Death", "cvd": "CVD", "anychd": "CHD",
        "hospmi": "Hospital MI", "stroke": "Stroke",
        "angina": "Angina", "hyperten": "Hypertension",
    }
    outcome_df = pd.DataFrame({
        "Outcome": [outcome_labels.get(c, c) for c in outcome_cols],
        "Participants": [yes_count(filtered[c]) for c in outcome_cols],
    })
    fig2 = px.bar(
        outcome_df, x="Outcome", y="Participants", text="Participants",
        title="Recorded outcome counts",
    )
    fig2.update_traces(textposition="outside")
    st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("No outcome variables were found.")

# 3. CVD by sex
st.subheader("3. Cardiovascular disease by sex")
if {"sex1", "cvd"}.issubset(filtered.columns):
    sex_df = filtered[["sex1", "cvd"]].dropna().copy()
    sex_df["CVD case"] = sex_df["cvd"].astype("string").str.lower().isin(["yes", "1", "true"])
    sex_summary = (
        sex_df.groupby("sex1", dropna=True)["CVD case"]
        .agg(Participants="size", CVD_cases="sum")
        .reset_index()
    )
    sex_summary["CVD prevalence (%)"] = 100 * sex_summary["CVD_cases"] / sex_summary["Participants"]
    fig3 = px.bar(
        sex_summary, x="sex1", y="CVD prevalence (%)",
        text=sex_summary["CVD prevalence (%)"].map(lambda x: f"{x:.1f}%"),
        hover_data=["Participants", "CVD_cases"],
        title="CVD prevalence by sex",
        labels={"sex1": "Sex"},
    )
    fig3.update_traces(textposition="outside")
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("The sex1 or cvd variable is not available.")

# 4. Risk factors
st.subheader("4. Selected risk factors")
risk_cols = {
    "Current smoking": "cursmoke1",
    "Diabetes": "diabetes1",
    "Previous hypertension": "prevhyp1",
}
risk_rows = []
for label, col in risk_cols.items():
    if col in filtered.columns:
        non_missing = filtered[col].dropna()
        n_yes = yes_count(non_missing)
        risk_rows.append({
            "Risk factor": label,
            "Participants with data": len(non_missing),
            "Yes": n_yes,
            "Prevalence (%)": 100 * n_yes / len(non_missing) if len(non_missing) else 0,
        })
if risk_rows:
    risk_df = pd.DataFrame(risk_rows)
    fig4 = px.bar(
        risk_df, x="Risk factor", y="Prevalence (%)",
        text=risk_df["Prevalence (%)"].map(lambda x: f"{x:.1f}%"),
        hover_data=["Participants with data", "Yes"],
        title="Prevalence of selected risk factors at examination 1",
    )
    fig4.update_traces(textposition="outside")
    st.plotly_chart(fig4, use_container_width=True)
else:
    st.info("The selected risk-factor variables are not available.")

# 5. Blood pressure relationship
st.subheader("5. Blood pressure relationship")
bp_cols = {"sysbp1", "diabp1"}
if bp_cols.issubset(filtered.columns):
    bp_data = filtered.dropna(subset=["sysbp1", "diabp1"]).copy()
    color_col = "sex1" if "sex1" in bp_data.columns else None
    fig5 = px.scatter(
        bp_data, x="sysbp1", y="diabp1", color=color_col,
        hover_data=[c for c in ["age1", "bmi1", "totchol1"] if c in bp_data.columns],
        opacity=0.65,
        labels={"sysbp1": "Systolic BP (mmHg)", "diabp1": "Diastolic BP (mmHg)", "sex1": "Sex"},
        title="Systolic versus diastolic blood pressure",
    )
    st.plotly_chart(fig5, use_container_width=True)
else:
    st.info("The sysbp1 or diabp1 variable is not available.")

# 6. BMI over examination periods
st.subheader("6. BMI across examination periods")
bmi_cols = [c for c in ["bmi1", "bmi2", "bmi3"] if c in filtered.columns]
if bmi_cols:
    bmi_long = filtered[bmi_cols].melt(var_name="Examination", value_name="BMI").dropna()
    bmi_long["Examination"] = bmi_long["Examination"].str.replace("bmi", "Exam ", regex=False)
    fig6 = px.box(
        bmi_long, x="Examination", y="BMI", points="outliers",
        title="BMI distribution across examination periods",
        labels={"BMI": "Body mass index"},
    )
    st.plotly_chart(fig6, use_container_width=True)
else:
    st.info("No BMI examination variables were found.")

with st.expander("View filtered data and variable information"):
    st.write(f"Showing **{len(filtered):,}** of **{len(df):,}** records.")
    st.dataframe(filtered, use_container_width=True)
    st.download_button(
        "Download filtered data as CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="fhs_filtered_data.csv",
        mime="text/csv",
    )

st.caption(
    "Note: This dashboard is for descriptive exploration and educational/research use. "
    "Associations shown are not evidence of causation or a clinical diagnosis."
)
