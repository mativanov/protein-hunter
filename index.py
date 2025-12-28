import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


# Configuration and constants

API_URL = "https://world.openfoodfacts.org/cgi/search.pl"
PAGE_SIZE = 200  # fetch more, filter later

DATA_DIR = Path("data")
PLOTS_DIR = Path("plots")

DATA_DIR.mkdir(exist_ok=True)
PLOTS_DIR.mkdir(exist_ok=True)



# User input

def get_user_preferences():
    """
    Ask the user for country code and number of top products.
    """
    country = input("Enter country code (e.g. us, fr, de, rs): ").strip().lower()
    if not country:
        country = "us"

    try:
        top_n = int(input("How many top products do you want to analyze? (10 / 20 / 50): "))
    except ValueError:
        top_n = 50

    return country, top_n



# Data fetching

def fetch_products(country):
    """
    Fetch product data from Open Food Facts API.
    """
    params = {
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": PAGE_SIZE,
        "countries_tags": country
    }

    response = requests.get(API_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json().get("products", [])



# Data processing

def process_products(raw_products, top_n):
    """
    Extract relevant fields and return top N products by protein content.
    """
    products = []

    for p in raw_products:
        name = p.get("product_name")
        nutriments = p.get("nutriments", {})

        proteins = nutriments.get("proteins_100g")
        calories = nutriments.get("energy-kcal_100g")

        # Skip incomplete entries
        if not name or proteins is None:
            continue

        products.append({
            "Name": name,
            "Brand": p.get("brands") or "Unknown",
            "Proteins (g/100g)": proteins,
            "Calories (kcal/100g)": calories,
            "Category": p.get("categories") or "Unknown",
            "Link": p.get("url") or "N/A"
        })

    df = pd.DataFrame(products)

    # Ensure numeric values
    df["Proteins (g/100g)"] = pd.to_numeric(df["Proteins (g/100g)"], errors="coerce")
    df["Calories (kcal/100g)"] = pd.to_numeric(df["Calories (kcal/100g)"], errors="coerce")

    df = df.dropna(subset=["Proteins (g/100g)"])
    df = df.sort_values("Proteins (g/100g)", ascending=False)

    return df.head(top_n)



# Console output

def print_top_products(df):
    """
    Print selected products in a readable table format.
    """
    print("\nTop products by protein content:\n")
    print(df[["Name", "Brand", "Proteins (g/100g)", "Calories (kcal/100g)"]].to_string(index=False))


# Saving data

def save_data(df):
    """
    Save processed data to CSV and Excel.
    """
    df.to_csv(DATA_DIR / "top_proteins.csv", index=False)
    df.to_excel(DATA_DIR / "top_proteins.xlsx", index=False)


# Visualizations

def plot_top_proteins(df):
    """
    Bar chart for top protein products (limited to first 15 for readability).
    """
    df_plot = df.head(15)

    plt.figure(figsize=(16, 6))
    sns.barplot(
        data=df_plot,
        x="Name",
        y="Proteins (g/100g)"
    )
    plt.xticks(rotation=90)
    plt.title("Top High-Protein Products")
    plt.ylabel("Proteins (g/100g)")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "top_proteins_bar.png")
    plt.close()


def plot_protein_distribution(df):
    """
    Histogram showing protein content distribution.
    """
    plt.figure(figsize=(10, 6))
    sns.histplot(df["Proteins (g/100g)"], bins=10, kde=True)
    plt.title("Protein Content Distribution")
    plt.xlabel("Proteins (g/100g)")
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "protein_distribution.png")
    plt.close()


def plot_category_distribution(df):
    """
    Pie chart for top 5 categories + Other.
    """
    counts = df["Category"].value_counts()
    top5 = counts.head(5)
    other = counts.iloc[5:].sum()

    if other > 0:
        top5["Other"] = other

    plt.figure(figsize=(7, 7))
    top5.plot.pie(autopct="%1.1f%%", startangle=90)
    plt.title("Product Categories (Top 5 + Other)")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "category_distribution.png")
    plt.close()


# Main

def main():
    country, top_n = get_user_preferences()

    print("\nFetching data...")
    raw_data = fetch_products(country)

    print("Processing data...")
    df = process_products(raw_data, top_n)

    print_top_products(df)

    print("\nSaving data...")
    save_data(df)

    print("Generating plots...")
    plot_top_proteins(df)
    plot_protein_distribution(df)
    plot_category_distribution(df)

    print("Done.")


if __name__ == "__main__":
    main()
