# FHS Streamlit Dashboard

An interactive six-visualization dashboard for the `fhs_full.csv` dataset.

## Run locally

1. Install Python 3.10 or newer.
2. Put `app.py`, `requirements.txt`, and `fhs_full.csv` in the same folder.
3. Open a terminal in that folder and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The dashboard will open in your browser. If the CSV is not in the folder, upload it through the sidebar.

## Deploy using GitHub and Streamlit Community Cloud

1. Create a new GitHub repository.
2. Upload `app.py`, `requirements.txt`, and (if you are permitted to share it) `fhs_full.csv`.
3. Visit https://share.streamlit.io/ and sign in with GitHub.
4. Choose **Create app**, select your repository and branch, and set the main file path to `app.py`.
5. Deploy. Streamlit will install the packages listed in `requirements.txt`.

## Dashboard contents

1. Age distribution at the first examination.
2. Recorded health outcome counts.
3. Cardiovascular disease prevalence by sex.
4. Selected risk-factor prevalence.
5. Systolic versus diastolic blood pressure.
6. BMI distribution across examination periods.

## Data note

Do not publish the CSV to a public GitHub repository unless you have permission and have confirmed that it contains no confidential or identifiable information. You can keep the data private and upload the CSV through the dashboard sidebar when using the app.
