import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import requests
from io import StringIO
import numpy as np
import os

# === CONFIG ===
# Replace with your actual Google Sheet CSV export link:
SHEET_URL = SHEET_URL = "https://docs.google.com/spreadsheets/d/1R4OlcMf3KaAanoISufVpxri5AVxbI6M6LM72nbx9DPo/export?format=csv"



# === FUNCTION: Fetch Data from Google Sheets ===
def fetch_data():
    print("Fetching data from Google Sheets...")
    res = requests.get(SHEET_URL)
    if res.status_code != 200:
        raise Exception("Error fetching Google Sheet. Check if link is public and correct.")

    try:
        df = pd.read_csv(StringIO(res.text))
    except pd.errors.ParserError:
        print("⚠️ Parser error detected – attempting recovery by skipping bad lines.")
        df = pd.read_csv(StringIO(res.text), on_bad_lines='skip')

    # Clean column names
    df.columns = [c.strip() for c in df.columns]

    # Ensure expected columns exist
    expected_cols = {"X", "Y", "RSRP_dBm", "Bandwidth_Mbps", "Retransmits"}
    missing = expected_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {missing}")

    df.to_csv("my_data.csv", index=False)
    print(f"✅ Data fetched successfully: {len(df)} rows, {len(df.columns)} columns.")
    return df


# === FUNCTION: Generate Heatmaps ===
def generate_heatmaps(df):
    print("Generating heatmaps...")
    os.makedirs("static", exist_ok=True)

    metrics = [
        ("RSRP_dBm", "Signal Strength (RSRP dBm)", "coolwarm_r"),
        ("Bandwidth_Mbps", "TCP Bandwidth (Mbps)", "coolwarm"),
        ("Retransmits", "TCP Retransmits", "coolwarm_r")
    ]

    for metric, title, cmap in metrics:
        try:
            pivot = df.pivot(index="Y", columns="X", values=metric)
        except KeyError:
            print(f"⚠️ Skipping heatmap for {metric} (column missing or bad data).")
            continue

        plt.figure(figsize=(6, 5))
        sns.heatmap(pivot, annot=True, cmap=cmap, center=df[metric].mean())
        plt.title(title)
        plt.xlabel("X-axis (Grid Position)")
        plt.ylabel("Y-axis (Grid Position)")
        plt.gca().invert_yaxis()
        plt.tight_layout()

        filename = f"static/heatmap_{metric.split('_')[0].lower()}.png"
        plt.savefig(filename)
        plt.close()
        print(f"🖼️ Saved: {filename}")

    print("✅ Heatmaps generated successfully.")


# === FUNCTION: Correlation (NumPy replacement for SciPy) ===
def correlation(x, y):
    mask = ~np.isnan(x) & ~np.isnan(y)
    if mask.sum() < 2:
        return 0.0
    return float(np.corrcoef(x[mask], y[mask])[0, 1])


def analyze_correlation(df):
    print("Analyzing correlations...")
    corr_bw = correlation(df["RSRP_dBm"], df["Bandwidth_Mbps"])
    corr_retx = correlation(df["RSRP_dBm"], df["Retransmits"])
    return corr_bw, corr_retx


# === MAIN EXECUTION ===
if __name__ == "__main__":
    df = fetch_data()
    generate_heatmaps(df)
    corr_bw, corr_retx = analyze_correlation(df)
    print(f"\n📊 Correlation (RSRP vs Bandwidth): {corr_bw:.2f}")
    print(f"📊 Correlation (RSRP vs Retransmits): {corr_retx:.2f}\n")
