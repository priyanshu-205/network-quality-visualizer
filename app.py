from flask import Flask, render_template
import analyze

app = Flask(__name__)

@app.route('/')
def home():
    # Fetch data and analyze
    df = analyze.fetch_data()
    analyze.generate_heatmaps(df)
    corr_bw, corr_retx = analyze.analyze_correlation(df)

    # Generate conclusion text
    if corr_bw > 0.7 and corr_retx < -0.7:
        conclusion = (
            "Strong signal quality directly improves TCP throughput and minimizes retransmissions — "
            "indicating a healthy, low-loss connection."
        )
    elif corr_bw > 0.4:
        conclusion = (
            "Moderate correlation — signal quality impacts performance, though congestion or interference "
            "may also contribute to variability."
        )
    else:
        conclusion = (
            "Weak correlation — factors beyond signal strength, such as network congestion or device processing, "
            "likely dominate performance outcomes."
        )

    # Table data (lowest performing)
    table_data = (
        df.sort_values(by="Bandwidth_Mbps", ascending=True)
          .head(5)[["Location", "RSRP_dBm", "Bandwidth_Mbps", "Retransmits"]]
          .to_dict(orient="records")
    )

    # For modal details — derive cause-effect hints
    for row in table_data:
        rsrp = row["RSRP_dBm"]
        bw = row["Bandwidth_Mbps"]
        retx = row["Retransmits"]

        if rsrp < -100 and retx > 5:
            row["Cause"] = "Very weak signal & high retransmits — likely interference or distance from access point."
        elif rsrp < -90:
            row["Cause"] = "Below optimal signal strength; connection may fluctuate under load."
        elif retx > 10:
            row["Cause"] = "Excessive retransmissions — possible congestion or unstable link."
        else:
            row["Cause"] = "Stable link; moderate throughput limited by network or hardware bottleneck."

    return render_template(
        "index.html",
        corr_bw=round(corr_bw, 2),
        corr_retx=round(corr_retx, 2),
        conclusion=conclusion,
        table_data=table_data
    )

if __name__ == "__main__":
    app.run(debug=True)
