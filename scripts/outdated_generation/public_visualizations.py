import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import ast

#   Takes in a dataframe, and converts all tag columns into one dictionary
#   Dictionary has a tag name and a value given by user tags, and is sorted by value
def aggregate_tags(df_data):
    tag_info = Counter()

    for tag in df_data["tags"]:
        tag_info.update(ast.literal_eval(tag).keys())

    return dict(sorted(tag_info.items(), key=lambda item: item[1], reverse=True))

#   Takes in a dictionary of steam tags, and returns 4 lists
#   Top = For relative graphs
#   All = For total graphs
def prepare_tag_data(
    tag_info,
    top_count=10,
    include_values=False,
    other_display_value=None,
    percentage_tag_info=None,
):
    tag_names = list(tag_info.keys())
    tag_values = list(tag_info.values())
    if percentage_tag_info is None:
        percentage_tag_info = tag_info

    top_tag_names = tag_names[:top_count]
    top_tag_values = tag_values[:top_count]
    all_tag_values = top_tag_values + [sum(tag_values[top_count:])]
    top_percentage_values = [
        percentage_tag_info.get(name, 0) for name in top_tag_names
    ]
    all_percentage_values = top_percentage_values + [
        sum(
            percentage_tag_info.get(name, 0)
            for name in tag_names[top_count:]
        )
    ]
    if other_display_value is None:
        other_display_value = (
            sum(tag_values[top_count:]) / len(tag_values[top_count:])
            if tag_values[top_count:]
            else 0
        )

    def make_label(
        name,
        value,
        total,
        display_value=None,
        percentage_value=None,
    ):
        if percentage_value is None:
            percentage_value = value
        percentage = (
            f"{percentage_value / total * 100:.1f}%" if total else "0.0%"
        )
        if display_value is None:
            display_value = value
        price = f"\n${display_value:.2f}" if include_values else ""
        return f"{name}\n{percentage}{price}"

    top_tag_labels = [
        make_label(name, value, sum(top_percentage_values), percentage_value=percentage_value)
        for name, value, percentage_value in zip(
            top_tag_names, top_tag_values, top_percentage_values
        )
    ]
    all_tag_labels = [
        make_label(
            name,
            value,
            sum(all_percentage_values),
            display_value,
            percentage_value,
        )
        for name, value, display_value, percentage_value in zip(
            top_tag_names + ["Other"],
            all_tag_values,
            top_tag_values + [other_display_value],
            all_percentage_values,
        )
    ]

    return (
        top_tag_values,
        top_tag_labels,
        all_tag_values,
        all_tag_labels,
    )

#   Graphs
def plot_tag_pies(
    top_tag_values,
    top_tag_labels,
    all_tag_values,
    all_tag_labels,
    title,
    output_file,
):
    from pathlib import Path

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    colors = sns.color_palette("tab20c", 11)
    fig, axis = plt.subplots(figsize=(10, 8))
    pie_options = {
        "colors": colors,
        "wedgeprops": {"linewidth": 0.5, "edgecolor": "white"},
        "textprops": {"fontsize": 10},
        "counterclock": False,
        "startangle": 90,
    }

    all_wedges, _ = axis.pie(all_tag_values, **pie_options)
    axis.legend(
        all_wedges,
        all_tag_labels,
        loc="center left",
        bbox_to_anchor=(1, 0.5),
        frameon=False,
        fontsize=10,
    )

    fig.suptitle(title, fontsize=16)
    plt.tight_layout(pad=2.0)
    fig.savefig(output_file, bbox_inches="tight", pad_inches=0.3)
    plt.show()


def plot_tag_average_prices(
    average_prices,
    title,
    output_file,
    overall_price=None,
):
    from pathlib import Path

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    tag_names = list(average_prices.keys())[:10]
    prices = [average_prices[tag] for tag in tag_names]

    figure, axis = plt.subplots(figsize=(12, 7))
    bars = axis.bar(tag_names, prices, color=sns.color_palette("tab20c", len(tag_names)))
    axis.set_xlabel("Tag")
    axis.set_ylabel("Average game price ($)")
    axis.set_title(title)
    if overall_price is not None:
        axis.axhline(
            overall_price,
            color="black",
            linestyle="--",
            linewidth=1,
            label=f"Overall eligible-tag average: ${overall_price:.2f}",
        )
    axis.tick_params(axis="x", rotation=45)
    axis.bar_label(bars, fmt="$%.2f", padding=3)
    if overall_price is not None:
        axis.legend()
    figure.tight_layout(pad=2.0)
    figure.savefig(output_file, bbox_inches="tight", pad_inches=0.3)
    plt.show()


def plot_tag_rating_ratios(
    tag_rating_ratios,
    overall_rating,
    title,
    output_file,
):
    from pathlib import Path

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    tag_names = list(tag_rating_ratios.keys())[:10]
    rating_percentages = [tag_rating_ratios[tag] * 100 for tag in tag_names]

    figure, axis = plt.subplots(figsize=(14, 7))
    bars = axis.bar(
        tag_names,
        rating_percentages,
        color=sns.color_palette("tab20c", len(tag_names)),
    )
    axis.set_xlabel("Tag")
    axis.set_ylabel("Positive ratings (%)")
    axis.set_ylim(0, 110)
    axis.set_title(title)
    axis.axhline(
        overall_rating * 100,
        color="black",
        linestyle="--",
        linewidth=1,
        label=f"Overall eligible-tag rating: {overall_rating * 100:.1f}%",
    )
    axis.tick_params(axis="x", rotation=45)
    axis.bar_label(bars, labels=[f"{value:.1f}%" for value in rating_percentages], padding=3)
    axis.legend()
    figure.tight_layout(pad=2.0)
    figure.savefig(output_file, bbox_inches="tight", pad_inches=0.3)
    plt.show()


def average_tag_rating_ratios(df_data, min_appearances=5):
    rated_games = df_data.copy()
    total_reviews = rated_games["positive"] + rated_games["negative"]
    rated_games["rating_ratio"] = (
        rated_games["positive"].div(total_reviews).where(total_reviews > 0)
    )
    tag_ratios = {}

    for _, row in rated_games.dropna(subset=["rating_ratio"]).iterrows():
        for tag in ast.literal_eval(row["tags"]):
            tag_ratios.setdefault(tag, []).append(row["rating_ratio"])

    eligible_ratios = {
        tag: ratios
        for tag, ratios in tag_ratios.items()
        if len(ratios) >= min_appearances
    }
    ranked_ratios = {
        tag: sum(ratios) / len(ratios)
        for tag, ratios in eligible_ratios.items()
    }
    ranked_ratios = dict(
        sorted(ranked_ratios.items(), key=lambda item: item[1], reverse=True)
    )
    all_ratios = [ratio for ratios in eligible_ratios.values() for ratio in ratios]
    overall_rating = sum(all_ratios) / len(all_ratios) if all_ratios else 0

    return ranked_ratios, overall_rating

#   Popular Graph
def graph_popular_tags(df_data):
    tag_data = prepare_tag_data(aggregate_tags(df_data))
    plot_tag_pies(
        *tag_data,
        "Top 10 Steam Tags by Popularity",
        "./visualizations/steam_tags_by_popularity.png",
    )

#   Rating Graph
def graph_rated_tags(df_data):
    tag_rating_ratios, overall_rating = average_tag_rating_ratios(df_data)
    plot_tag_rating_ratios(
        tag_rating_ratios,
        overall_rating,
        "Top 10 Tags by Average Rating Ratio",
        "./visualizations/steam_tags_by_rating.png",
    )

#   Creating tag to prices dictionary
def tag_price_vectors(df_data):
    tag_prices = {}

    for _, row in df_data.iterrows():
        tags = ast.literal_eval(row["tags"])
        price = row["price"]

        for tag in tags:
            tag_prices.setdefault(tag, []).append(price)

    return tag_prices

#   Averaging game prices and sorting them
def average_tag_prices(df_data, min_appearances=5):
    tag_prices = tag_price_vectors(df_data)
    average_prices = {
        tag: sum(prices) / len(prices)
        for tag, prices in tag_prices.items()
        if len(prices) >= min_appearances
    }

    return dict(
        sorted(average_prices.items(), key=lambda item: item[1], reverse=True)
    )

#   Price Graph
def graph_expensive_tags(df_data):
    tag_prices = tag_price_vectors(df_data)
    eligible_prices = [
        price
        for prices in tag_prices.values()
        if len(prices) >= 5
        for price in prices
    ]
    overall_price = (
        sum(eligible_prices) / len(eligible_prices) if eligible_prices else 0
    )

    plot_tag_average_prices(
        average_tag_prices(df_data),
        "Top 10 Tags by Average Game Price",
        "./visualizations/steam_tags_by_average_price.png",
        overall_price=overall_price,
    )

#   Main
def main():
    df_data = pd.read_csv("data/game_info.csv")

    graph_popular_tags(df_data)
    graph_rated_tags(df_data)
    graph_expensive_tags(df_data)

if __name__ == "__main__":
    main()
    