"""The page. Open http://localhost:8501 after docker compose up.

To build: a page that sends one or more transactions to the API and shows the result.
The API is at the address in the environment variable API_URL (http://api:8000 inside Docker).
Example transactions: samples/transactions.json
"""
import streamlit as st

st.title("Fraud check")
st.caption("Nothing here yet. See the docstring at the top of app/ui.py.")
