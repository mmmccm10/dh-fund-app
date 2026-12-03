# DH Fund: interactive backtest

**2270 Financial Modeling, Nova SBE. Group DH:** Francisco Marques, Manuel Menéres, Martim Froes,
Lourenço Forjaz, Vasco Ximénez.

This repository holds the source code of our interactive app. The app shows the backtest of DH Fund:
65% in the ten largest Portuguese companies of the PSI index and 35% in four euro investment-grade
corporate bond ETFs, rebalanced every quarter, for investors using Portugal's Golden Visa fund route.

## Links

| What | Where |
|---|---|
| Live app | https://dh-fund-nova.streamlit.app |
| Group notebook (Google Colab) | https://colab.research.google.com/drive/1eLGHgRuFtqpd0ZAGR2zTLixFGEb2M6n4 |
| This repository | https://github.com/mmmccm10/dh-fund-app |

## Where to look

Two files hold the code. The rest is configuration.

| File | What it is | Read it? |
|---|---|---|
| [`strategy.py`](strategy.py) | **The calculations:** downloading the data, choosing the stocks, running the backtest and computing the performance measures. The same functions as the code cells of the group notebook. | Yes |
| [`app.py`](app.py) | **The page:** layout, inputs, charts and text. It calls the functions in `strategy.py` and does no financial calculation of its own. | Yes |
| `requirements.txt` | The Python packages the app needs. Streamlit installs them. | No |
| `.streamlit/config.toml` | The app's colours. | No |
| `assets/` | The Nova SBE logo. | No |
| `.gitignore` | Files git should not store. | No |

## How the app relates to the notebook

The notebook is where the backtest is built, checked and explained. `strategy.py` is a copy of the
notebook's calculation functions, so the app and the notebook run the same code on the same data.
With the default settings the app shows the same numbers as the notebook.

The two are not linked automatically: a change to the notebook has to be copied into `strategy.py`.

## What the app does

On the left you enter an amount and an entry date, choose a ready-made scenario or set each
assumption yourself: the share in Portuguese stocks (60% to 100%), the number of stocks, the trading
cost, the management fee, the bond ETF weights and the rebalancing frequency.

On the right are six tabs:

- **Performance:** returns for 1, 3 and 5 years or the full period, the growth of the investment, and
  every performance measure against the benchmark.
- **Risk:** the share in stocks against the 60% Golden Visa rule, drawdowns and rolling returns.
- **Returns:** calendar years, trailing returns and monthly returns.
- **Scenarios:** the Covid-19 sell-off, the recovery, the rate rises of 2022 and the last 12 months.
- **Holdings:** the companies held on every decision date.
- **Allocations:** how the fund is split between stocks and each bond ETF.

## Data

All data is downloaded when the app starts, through free public sources that need no key:

- Yahoo Finance (`yfinance`): daily prices and share counts.
- ECB Data Portal: the 3-month Euribor (risk-free rate) and euro-area inflation.

The page also loads its fonts from Google Fonts and its chart library (Plotly) from a public CDN.

If the app shows a download error, Yahoo Finance is limiting requests for a few minutes: reload the
page shortly afterwards. If the app shows a "wake up" button, it has not been visited for a while;
click it and it starts in about a minute.

## Run it on your computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. The first load takes about 30 seconds while it downloads the data.

## Disclaimer

A student project. DH Fund is not a real fund and is not registered with any regulator. The results
are a backtest, not past performance of a real investment, and they do not predict future returns.
This is not investment advice.
