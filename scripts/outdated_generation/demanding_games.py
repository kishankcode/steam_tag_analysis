#   This file should take in games from the last 5 years, and graph them against
#   Their storage and memory requirements in a scatterchart
import pandas as pd
import matplotlib.pyplot as plt

#   Graphs
def graph_boxplot(x: pd.Series, y: pd.Series, gargs: list):
    data = pd.DataFrame({"requirement": x, "price": y}).dropna()
    title, x_label, y_label, output_file, bins = gargs
    labels = [f"{left:g}-{right:g}" for left, right in zip(bins[:-2], bins[1:-1])]
    labels.append(f"{bins[-2]:g}+")
    data["requirement_group"] = pd.cut(
        data["requirement"],
        bins=bins,
        labels=labels,
        include_lowest=True,
    )
    groups = {
        label: data.loc[data["requirement_group"] == label, "price"]
        for label in labels
    }
    groups = {label: group for label, group in groups.items() if not group.empty}

    figure, axis = plt.subplots(figsize=(10, 7))
    axis.boxplot(
        list(groups.values()),
        tick_labels=list(groups.keys()),
        patch_artist=True,
        boxprops=dict(facecolor="lightblue", edgecolor="black"),
        medianprops=dict(color="black"),
    )
    axis.set_title(title)
    axis.set_xlabel(f"{x_label} range")
    axis.set_ylabel(y_label)
    figure.tight_layout()
    figure.savefig(output_file)
    plt.show()

#   Main
#   Only accepts games released in 2020s to prevent price drops due to age
def main():
    df_data = pd.read_csv("data/game_info.csv")
    df_recent = df_data[df_data["release_date"].str[-4:].astype(int) >= 2020].copy()
    graph_boxplot(df_recent["Storage (GB)"],
                  df_recent["true_price"],
                  ["How Game Size Requirements Affect Game Prices (2020s)", "Size Requirement (GB)", "Price ($)", 
                   "./visualizations/game_price_by_storage.png",
                   [0, 10, 25, 50, 100, 200]]
    )
    graph_boxplot(df_recent["Memory (GB)"],
                  df_recent["true_price"],
                  ["How Game Memory Requirements Affect Game Prices (2020s)", "Memory Requirement (GB)", "Price ($)",
                   "./visualizations/game_price_by_memory.png",
                   [0, 4, 8, 16, 32, 64]]
    )

if __name__ == "__main__":
    main()