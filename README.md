# 🎮 Steam Game Price Visualizations

An exploratory look at Steam game prices, system requirements, and user-assigned tags. Browse the charts below or find the image files in [`visualizations/`](visualizations/).

## 🧭 Contents

- [How the dataset is assembled](#how-the-dataset-is-assembled)
- [Price and system requirements](#price-and-system-requirements)
- [Steam tags](#steam-tags)
- [Most common tags](#most-common-tags)
- [Tags with the highest average game price](#tags-with-the-highest-average-game-price)
- [Tags with the highest positive rating ratio](#tags-with-the-highest-positive-rating-ratio)

## 🧪 How the dataset is assembled

The data begins with a selected list of games, rather than every game on Steam. Game titles are matched to Steam listings so each game can be looked up reliably. If a title does not match exactly, a close match is tried, followed by a Steam Store search; titles that still cannot be found are left out of later analysis.

Steam's store information is then gathered for matched games. This includes prices, review counts, developers and publishers, game modes, genres, tags, and the minimum computer memory and storage requirements when Steam provides them. The requirement sizes are converted to gigabytes. Missing or unclear requirements remain blank.

Before analysis, the dataset is narrowed to games with a price above zero and enough reviews to make comparisons more useful. By default, a game needs at least 50,000 combined positive and negative reviews. A small set of specific listings and games tagged as adult content or software are excluded. The data keeps selected game modes and up to five tags for each game. When a game is discounted, its regular price is estimated from the sale price and discount; otherwise, the listed price is used.

The tag charts compare tags that appear on at least five games where applicable, and the popularity chart groups less common tags together as “Other.” The storage and memory charts focus on games released in 2020 or later. Steam's store information can change over time, and some details may not be available for every game, so the charts reflect the information collected for this dataset.

## 💻 Price and system requirements

These box plots compare listed game prices across minimum requirement ranges. Each box shows the middle half of prices, the line inside it marks the median, and points beyond the whiskers (if shown) indicate unusually high or low prices. The source data is limited to games released in 2020 or later.

### Price by storage requirement

![Box plot of game prices by storage requirement](visualizations/game_price_by_storage.png)

Each group represents a range of required storage in GB. Compare the medians and spreads to see whether games with larger storage requirements tend to have different prices. The plot shows an association in this dataset; it does not establish that storage requirements cause a price change.

### Price by memory requirement

![Box plot of game prices by memory requirement](visualizations/game_price_by_memory.png)

Each group represents a range of required memory in GB. The box and whiskers summarize the price distribution in that range. Larger requirements do not necessarily imply higher prices; compare the distributions rather than relying on a single game.

## 🏷️ Steam tags

Steam games can have multiple tags, so a game may contribute to more than one category in these charts.

### Most common tags

![Pie chart of the most popular Steam tags](visualizations/steam_tags_by_popularity.png)

This chart shows how often each tag appears across the games. The ten most common tags are shown individually, and **Other** groups all remaining tags. A larger slice means that tag was attached to more games in the dataset; it does not measure sales or player counts.

### Tags with the highest average game price

![Average game price by Steam tag](visualizations/steam_tags_by_average_price.png)

Bars show the average price of games carrying each of the ten highest-priced eligible tags. Tags need to appear on at least five games to be included. The dashed line is the overall average price across games belonging to eligible tags. Since games can carry multiple tags, one game may contribute to multiple bars. These averages describe the sample and do not mean a tag determines a game's price.

### Tags with the highest positive rating ratio

![Positive rating ratio by Steam tag](visualizations/steam_tags_by_rating.png)

Bars show the average positive-review share for games carrying each of the ten highest-rated eligible tags. A game's positive-review share is its positive reviews divided by its total positive and negative reviews. Tags need to appear on at least five rated games to be included. The dashed line gives the overall average across eligible tags. This is a review ratio, not a score out of 100 from every Steam user; review counts and the mix of games can vary by tag.
# steam_tag_analysis
