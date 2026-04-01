I’ll load that draft from your export folder, then rewrite it into a polished, self-contained Medium article (clear structure, smooth flow, no export cruft). I’ll keep your technical content but tighten language and transitions.

First I need to read the markdown file you referenced.
Here’s a cleaned-up, standalone Medium-ready version of your article.

You can paste this directly into Medium’s editor.

---

# Web Scraping, APIs, and Algorithmic Trading with Python

Where does our data come from? For analysts and data scientists, the answer is often: *from the web.*

Sometimes we scrape it — like the famous Airbnb dataset created by pulling listings from the site. Other times, we use **APIs (application programming interfaces)** that deliver structured, real-time data straight from the source. APIs are cleaner, more reliable, and don't require you to maintain your own massive copy of the data.

In this tutorial, you’ll learn how to:

- **Pull financial and non-financial stock data from an API**
- **Build a time series dataset** for the Royal Dutch Shell-A (`RDS-A`) ticker
- **Apply Bollinger Bands**, a classic algorithmic trading strategy
- **Test the strategy’s returns**
- Work through **hands-on exercises** to sharpen your skills

---

## Part 1: Getting Stock Data with an API

We’ll use the [Financial Modeling Prep API](https://financialmodelingprep.com/) to get stock prices, financial statements, and company profiles.

First, import the libraries:

```python
import requests
import pandas as pd
```

Set up the base URL and your API key:

```python
base = "https://financialmodelingprep.com/api/v3/"
key = "your_api_key_here"
```

Now let’s write a helper function to pull some key metrics for a single stock:

```python
def getdata(stock: str):
    company_quote = requests.get(f"{base}quote/{stock}?apikey={key}").json()
    share_price = float(company_quote[0]["price"])

    BS = requests.get(
        f"{base}financials/balance-sheet-statement/{stock}?period=quarter&apikey={key}"
    ).json()
    cash = float(BS["financials"][0]["Cash and short-term investments"])
    debt = float(BS["financials"][0]["Total debt"])

    IS = requests.get(
        f"{base}financials/income-statement/{stock}?period=quarter&apikey={key}"
    ).json()
    qRev = float(IS["financials"][0]["Revenue"])

    company_info = requests.get(
        f"{base}company/profile/{stock}?apikey={key}"
    ).json()
    ceo = company_info["profile"]["ceo"]

    return (share_price, cash, debt, qRev, ceo)
```

Now we can pull a basket of tech tickers and write the results to Excel:

```python
tickers = ("AAPL", "MSFT", "GOOG", "T", "CSCO", "INTC", "ORCL", "AMZN", "FB", "TSLA", "NVDA")
data = map(getdata, tickers)
```

```python
quarter = "1Q2020"
df = pd.DataFrame(
    data,
    columns=["Share Price ($)", "Total Cash", "Total Debt", f"{quarter} Revenue", "CEO"],
    index=tickers,
)
```

Convert large values to billions and export to Excel:

```python
df[["Total Cash", "Total Debt", "1Q2020 Revenue"]] = (
    df[["Total Cash", "Total Debt", "1Q2020 Revenue"]] / 10**9
)
df.to_excel("example.xlsx")
df.head(10)
```

Now you have a clean Excel workbook with key metrics for each firm — no manual downloads required.

---

## Part 2: Building a Time Series (RDS-A Example)

Next, let’s zoom in on Royal Dutch Shell-A (`RDS-A`). We’ll use the API to pull historical daily prices and build a time series dataset.

```python
from pandas.io.json import json_normalize
```

```python
key = "your_api_key_here"
ticker = "RDS-A"
target = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?apikey={key}"

df = pd.read_json(target)
df = json_normalize(df["historical"])
df["date"] = pd.to_datetime(df["date"])
df.set_index("date", inplace=True)
```

Now plot the adjusted close price:

```python
df["adjClose"].plot(title=f"{ticker} Adjusted Close Price")
```

At this point, you have a time series `DataFrame` indexed by date, ready for analysis.

---

## Part 3: Bollinger Bands

**Bollinger Bands** are a simple yet powerful technical analysis tool. They consist of:

- A moving average (typically 20 days)
- An upper band: moving average + *k* standard deviations
- A lower band: moving average − *k* standard deviations

When prices move outside the band, traders often interpret it as a potential buy/sell signal.

```python
import matplotlib.pyplot as plt
```

Let’s compute the bands:

```python
def bollinger_bands(df, target_col="adjClose"):
    df["20 Day MA"] = df[target_col].rolling(20).mean()
    df["20 Day MA_lower bound"] = df["20 Day MA"] - df[target_col].rolling(20).std() * 2
    df["20 Day MA_upper bound"] = df["20 Day MA"] + df[target_col].rolling(20).std() * 2
    return df
```

And a plotting function:

```python
def bb_plot(df, ticker, target_col="adjClose"):
    x = df.index
    plt.fill_between(
        x,
        df["20 Day MA_lower bound"],
        df["20 Day MA_upper bound"],
        alpha=0.5,
    )
    plt.plot(df.index, df[[target_col, "20 Day MA"]])
    plt.title(f"Bollinger Bands for {ticker}")
    plt.xlabel("Date")
    plt.ylabel("Price (USD)")
    plt.show()
```

Apply it to our Shell dataset:

```python
df = bollinger_bands(df.sort_values(by="date"))
bb_plot(df, ticker)
```

---

## Part 4: Testing a Simple Strategy

Let’s simulate returns for a straightforward Bollinger Bands strategy:

- **Buy** when the price crosses *below* the lower band  
- **Sell/short** when the price crosses *above* the upper band

```python
import numpy as np
```

```python
def bb_strategy(df):
    df["Position"] = None

    for row in range(1, len(df)):
        # Sell signal: price crosses above upper band
        if (
            (df["adjClose"].iloc[row] > df["20 Day MA_upper bound"].iloc[row])
            and (df["adjClose"].iloc[row - 1] < df["20 Day MA_upper bound"].iloc[row - 1])
        ):
            df["Position"].iloc[row] = -1

        # Buy signal: price crosses below lower band
        if (
            (df["adjClose"].iloc[row] < df["20 Day MA_lower bound"].iloc[row])
            and (df["adjClose"].iloc[row - 1] > df["20 Day MA_lower bound"].iloc[row - 1])
        ):
            df["Position"].iloc[row] = 1

    df["Position"].fillna(method="ffill", inplace=True)

    df["Market Return"] = np.log(df["adjClose"] / df["adjClose"].shift(1))
    df["Strategy Return"] = df["Market Return"] * df["Position"]

    return df
```

```python
df = bb_strategy(df)
df["Strategy Return"].cumsum().plot(title="Cumulative Strategy Returns")
```

Spoiler: the returns are not great. That’s an important lesson—classical indicators are useful for **exploration and education**, but not always profitable as-is. Real-world strategies require risk management, transaction costs, and more sophisticated modeling.

---

## Exercises: Your Turn

Try these questions and tasks to deepen your understanding:

1. **What was the “Open” price of RDS-A on February 18, 2020?**  
2. **What was the highest single-day trading volume for RDS-A? On what date did it occur?**  
3. **What was RDS-A’s largest one-day gain, both in dollars and percentage terms?**  
4. **Plot RDS-A’s adjusted close price over time.**  
5. **Plot the average monthly adjusted close price since January 2019.**  
6. **Normalize the monthly chart so the stock starts at 1 in January 2019.**

These exercises will give you practice with filtering, grouping, resampling, and plotting time series in Pandas.

---

## When APIs Beat Spreadsheets

Think about scenarios where using APIs is clearly better than downloading CSVs or Excel files:

- **When you need real-time or streaming data**
- **When datasets are too large** to comfortably store or refresh manually
- **When you want automated, reproducible pipelines** that always fetch the latest values
- **When you need consistent formatting and schemas** instead of manually cleaned data each time

Once you know how to call APIs and shape the responses into Pandas `DataFrame`s, a lot of tedious manual work disappears.

---

## Further Reading

If you’d like to go deeper into Python for finance and data acquisition:

- *Python for Finance* by Yves Hilpisch  
  ([GitHub repo](https://github.com/yhilpisch/py4fi2nd))
- *Mastering Python for Finance* by James Ma Weiming  
  ([GitHub repo](https://github.com/PacktPublishing/Mastering-Python-for-Finance-Second-Edition))
- *Python Finance Cookbook* by Eryk Lewinson  
  ([GitHub repo](https://github.com/erykml/Python-for-Finance-Cookbook))
- [Requests library documentation](https://requests.readthedocs.io/en/master/)

---

## Conclusion

In this tutorial, you learned how to:

- Access stock data from APIs using Python  
- Build time series datasets for analysis  
- Apply Bollinger Bands to explore trading signals  
- Test a simple trading strategy and evaluate its returns  

APIs unlock an ocean of real-time data for finance, economics, and beyond. Paired with Pandas, you can go from raw JSON to meaningful analysis in minutes.

The next step is yours: pick an API, pull some data, and build your own trading or analytics experiment.

