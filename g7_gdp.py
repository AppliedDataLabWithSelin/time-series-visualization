"""Fetch G7 GDP (current US$) from the World Bank API, clean it, and plot it over time."""

import requests
import pandas as pd
import matplotlib.pyplot as plt

COUNTRIES = {
    "USA": "United States",
    "GBR": "United Kingdom",
    "DEU": "Germany",
    "FRA": "France",
    "JPN": "Japan",
    "ITA": "Italy",
    "CAN": "Canada",
}
INDICATOR = "NY.GDP.MKTP.CD"  # GDP, current US$

def fetch_gdp() -> pd.DataFrame:
    url = (
        f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES)}"
        f"/indicator/{INDICATOR}"
    )
    params = {"format": "json", "per_page": 20000}
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    _, records = resp.json()

    df = pd.DataFrame.from_records(
        [
            {
                "country_code": r["countryiso3code"],
                "country": r["country"]["value"],
                "year": int(r["date"]),
                "gdp_usd": r["value"],
            }
            for r in records
        ]
    )
    df = df.dropna(subset=["gdp_usd"])
    df = df.sort_values(["country", "year"])
    return df

PALETTE = ["#2a78d6", "#1baf7a", "#eda100", "#008300", "#4a3aa7", "#e34948", "#eb6834"]
INK_PRIMARY = "#0b0b0b"
INK_MUTED = "#898781"
GRIDLINE = "#e1e0d9"
BASELINE = "#c3c2b7"


def _destack_labels(values: list[float], min_gap: float) -> list[float]:
    """Nudge sorted-ascending label positions apart so none overlap."""
    positions = list(values)
    for i in range(1, len(positions)):
        if positions[i] - positions[i - 1] < min_gap:
            positions[i] = positions[i - 1] + min_gap
    return positions


def plot_gdp(df: pd.DataFrame, out_path: str) -> None:
    fig, ax = plt.subplots(figsize=(10, 6.5))

    last_year = df["year"].max()
    ends = []
    for (code, name), color in zip(COUNTRIES.items(), PALETTE):
        subset = df[df["country_code"] == code]
        ax.plot(subset["year"], subset["gdp_usd"] / 1e12, color=color, linewidth=2)

        last = subset[subset["year"] == subset["year"].max()]
        if not last.empty:
            ends.append((last["gdp_usd"].iloc[0] / 1e12, last["year"].iloc[0], name, color))

    ends.sort(key=lambda e: e[0])
    label_ys = _destack_labels([e[0] for e in ends], min_gap=1.15)
    for (value, year, name, color), label_y in zip(ends, label_ys):
        ax.annotate(
            name,
            xy=(year, value),
            xytext=(year + 0.6, label_y),
            textcoords="data",
            va="center",
            fontsize=9,
            color=color,
        )

    ax.set_title("G7 GDP Over Time", color=INK_PRIMARY, fontsize=13)
    ax.set_xlabel("Year", color=INK_MUTED)
    ax.set_ylabel("GDP (trillions, current US$)", color=INK_MUTED)
    ax.set_xlim(right=last_year + 8)
    ax.tick_params(colors=INK_MUTED)
    ax.grid(alpha=1, color=GRIDLINE, linewidth=0.8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(BASELINE)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, facecolor="#fcfcfb")

if __name__ == "__main__":
    gdp_df = fetch_gdp()
    print(gdp_df.tail())
    gdp_df.to_csv("g7_gdp.csv", index=False)
    plot_gdp(gdp_df, "g7_gdp.png")
    print("Saved g7_gdp.csv and g7_gdp.png")
