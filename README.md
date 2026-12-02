# DH Fund: backtest app

Interactive companion to our 2270 Financial Modeling group assignment.

DH Fund holds the ten largest Portuguese stocks of the PSI index (equal-weighted, 65% of the fund)
and a fixed mix of euro investment-grade corporate bond ETFs (35%). It is designed around the
investment-fund route of Portugal's Golden Visa. The app explains the fund and lets you test it.

On the left you enter an amount and an entry date, pick a ready-made scenario or set each
assumption yourself: the share in Portuguese stocks (60% to 100%), the number of stocks, the
trading cost, the management fee, the bond ETF weights and the rebalancing frequency.

On the right are six tabs:

- **Performance**: returns for 1, 3 and 5 years or the full period, the growth of the investment,
  and every performance measure against the benchmark.
- **Risk**: the share in stocks against the 60% Golden Visa rule, drawdowns and rolling returns.
- **Returns**: calendar years, trailing returns and monthly returns.
- **Scenarios**: the Covid-19 sell-off, the recovery, the rate rises of 2022 and the last 12 months.
- **Holdings**: the companies held on every decision date.
- **Allocations**: how the fund is split between stocks and each bond ETF.

With the default settings the app shows the same numbers as the notebook.

## Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit app (inputs, charts, tables) |
| `.streamlit/config.toml` | Colours of the app |
| `assets/nova_logo.png` | The Nova SBE logo shown in the top bar (from novasbe.unl.pt) |
| `strategy.py` | The configuration and all calculation functions, identical to the notebook |
| `requirements.txt` | Python packages the app needs |

## Run it on your computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. The first load takes about 30 seconds because it
downloads the data.

## Deploy on Streamlit Community Cloud

1. Put these files in a public GitHub repository.
2. Go to https://share.streamlit.io, sign in with GitHub and choose "Create app".
3. Select the repository, the branch and `app.py` as the main file, then deploy.

## Data

All data is downloaded when the app starts, through free public APIs without keys:

- Yahoo Finance (`yfinance`): daily prices and share counts.
- ECB Data Portal: the 3-month Euribor (risk-free rate) and euro-area inflation (HICP).

The page also loads its fonts from Google Fonts and its chart library (Plotly) from a public CDN.

Yahoo Finance sometimes limits free requests for a few minutes. If the app shows a download
error, reload the page shortly afterwards.

## Keeping the app consistent with the notebook

`strategy.py` contains the configuration cell and the function cells of the notebook, in the
same order. If you change a function or a parameter in the notebook, copy the same change here.
