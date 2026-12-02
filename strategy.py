# %% imports
import io #reads downloaded files in memory
import urllib.request #downloads the Fama-French files
import warnings
import zipfile #reads the zipped Fama-French files
warnings.filterwarnings("ignore") #hides library notices (e.g. future version changes); does not affect any calculation

import numpy as np #maths
import pandas as pd #tables of data
import yfinance as yf #data API

# %% config
# ======================================================================
# CONFIG: every assumption of the backtest is set in this one cell
# ======================================================================

# --- Sample period ---
# START = first full month under Lei 102/2017 (in force since 26 Nov 2017), which created the Golden Visa fund route
START = "2017-12-01"   # first day of the backtest; the first holdings are chosen at the previous close
END   = "2026-09-30"   # last day of the backtest (inclusive)

# --- Portfolio rule ---
EQUITY_WEIGHT = 0.65          # share of the fund in Portuguese stocks (legal minimum 60%, so a 5-point buffer); the rest goes to the bond ETFs
N_STOCKS      = 10            # number of stocks held, equal-weighted inside the equity sleeve
REBALANCE     = "quarterly"   # "quarterly" or "annual"
COST_BPS      = 10            # transaction cost in basis points of the value traded at each rebalance
MANAGEMENT_FEE = 0.015         # management fee per year, as a share of fund value; charged every trading day (MANAGEMENT_FEE / TRADING_DAYS). The benchmark pays no fee

# --- Bond sleeve: EUR investment-grade corporate bond ETFs and their weight INSIDE the sleeve ---
BOND_ETFS = {
    "SYBD.DE": 0.25,   # SPDR Bloomberg 0-3 Year Euro Corporate Bond (State Street, short maturities)
    "EUNT.DE": 0.25,   # iShares Euro Corp Bond 1-5yr (BlackRock, short to medium maturities)
    "D5BG.DE": 0.25,   # Xtrackers II EUR Corporate Bond (DWS, all maturities)
    "CC4.PA":  0.25,   # Amundi EUR Corporate Bond ESG (Amundi, all maturities)
}

# --- Benchmark ---
BENCH_EQUITY        = "PSI20.LS"    # PSI index (PRICE index: excludes dividends, a stated limitation)
BENCH_EQUITY_WEIGHT = 0.65         # benchmark = 65% BENCH_EQUITY + 35% BENCH_BOND
BENCH_BOND          = "D5BG.DE"     # Xtrackers II EUR Corporate Bond 1C (accumulating), tracks the Bloomberg Euro Corporate Bond Index
PSI_INDEX           = "PSI20.LS"   # PSI index. PRICE index only: it excludes dividends. Reference line only.

# --- Risk-free rate and annualisation ---
RF_SERIES    = "FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"   # ECB Data Portal series: 3-month Euribor, monthly average, percent per year
TRADING_DAYS = 252        # trading days per year used to annualise

# --- Factor analysis (robustness check, section 8.6) ---
FACTOR_FILES    = ["Europe_3_Factors", "Europe_Mom_Factor"]   # Kenneth French Data Library: developed Europe, monthly, in US dollars
FX_TICKER       = "EURUSD=X"   # Yahoo: US dollars per euro, used to convert the French market factor to euros
NEWEY_WEST_LAGS = 4            # months of autocorrelation allowed for in the t-statistics

# --- Share-count data (used only to rank companies by size) ---
# Yahoo's share-count history starts late for some companies. With True, today's share count is
# used for the days before a company's first historical observation (a disclosed approximation).
# With False, a company cannot be ranked until its share history starts.
USE_CURRENT_SHARES_FALLBACK = True

# --- Point-in-time universe: members of the PSI index ---
# ticker: (entry_date, exit_date). A stock can be ranked on a date only if it was in the index
# on that date. exit_date None = still a member at END. Use a list of tuples for several spells.
# Source: Euronext index review announcements (see the comment on each line).
PSI_MEMBERS = {
    "ALTR.LS": ("2016-01-01", None),          # Altri: member throughout the sample
    "BCP.LS":  ("2016-01-01", None),          # Millennium BCP: member throughout the sample
    "COR.LS":  ("2016-03-21", None),          # Corticeira Amorim: entered at the March 2016 review
    "CTT.LS":  ("2016-01-01", None),          # CTT: member throughout the sample
    "EDP.LS":  ("2016-01-01", None),          # EDP: member throughout the sample
    # EDP Renovaveis (EDPR.LS) is a PSI member but is EXCLUDED on purpose: it is a Spanish company
    # (head office in Madrid), so it does not count as a Portuguese company for Golden Visa clients.
    "EGL.LS":  ("2016-01-01", None),          # Mota-Engil: member throughout the sample
    "GALP.LS": ("2016-01-01", None),          # Galp: member throughout the sample
    "JMT.LS":  ("2016-01-01", None),          # Jeronimo Martins: member throughout the sample
    "NOS.LS":  ("2016-01-01", None),          # NOS: member throughout the sample
    "NVG.LS":  ("2016-01-01", None),          # Navigator: member throughout the sample
    "RENE.LS": ("2016-01-01", None),          # REN: member throughout the sample
    "SEM.LS":  ("2016-01-01", None),          # Semapa: member throughout the sample
    "SON.LS":  ("2016-01-01", None),          # Sonae: member throughout the sample
    "IBS.LS":  ("2017-03-20", None),          # Ibersol: entered at the March 2017 review, still a member
    "NBA.LS":  ("2017-03-20", "2022-03-21"),  # Novabase: entered March 2017, left March 2022
    "PHR.LS":  ("2016-01-01", "2022-03-21"),  # Pharol: left at the March 2022 review
    "RAM.LS":  ("2018-03-19", "2022-03-21"),  # Ramada: entered March 2018, left March 2022
}

# PSI members during the sample that Yahoo Finance no longer carries (delisted). They cannot be
# ranked or held, which is a survivorship limitation. name: (entry_date, exit_date, note)
PSI_MEMBERS_NO_DATA = {
    "Greenvolt":     ("2021-09-20", "2024-12-31", "Taken over by KKR and delisted."),
    "Sonae Capital": ("2016-03-21", "2021-03-22", "Taken over by Efanor and delisted."),
    "Montepio":      ("2016-03-21", "2017-12-18", "Participation units delisted."),
}

# %% data
def download_prices(tickers, start, end):
    """Daily prices from Yahoo Finance for all tickers.

    Returns three tables (days x tickers):
      close  : closing price, adjusted for splits only   -> used for market capitalisation
      adj    : closing price adjusted for splits AND dividends/coupons -> used for returns
      splits : split ratio on the day a split took effect, 0 on all other days
    """
    first = (pd.Timestamp(start) - pd.Timedelta(days=30)).strftime("%Y-%m-%d")   # a few weeks earlier, for the first decision
    last = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")       # Yahoo treats the end date as exclusive
    tickers = sorted(set(tickers))
    raw = yf.download(tickers, start=first, end=last, auto_adjust=False, actions=True, progress=False)
    if raw.index.tz is not None:
        raw.index = raw.index.tz_localize(None)
    close = raw["Close"].reindex(columns=tickers)
    adj = raw["Adj Close"].reindex(columns=tickers)
    splits = raw["Stock Splits"].reindex(columns=tickers).fillna(0.0)
    return close, adj, splits


def get_trading_calendar(close, stock_tickers, end):
    """Trading days of Euronext Lisbon: every day on which at least one of the stocks traded."""
    days = close[list(stock_tickers)].dropna(how="all").index
    return days[days <= pd.Timestamp(end)]


def get_risk_free(series_key, calendar, trading_days):
    """Daily risk-free return from the 3-month Euribor (ECB Data Portal API, no key needed).

    The ECB publishes the Euribor as a monthly average, in percent per year. A month's average is
    only known once the month is over, so each trading day uses the average of the PREVIOUS month.
    The yearly rate is divided by 100 and by the number of trading days per year.
    """
    first = (calendar[0] - pd.DateOffset(months=3)).strftime("%Y-%m")
    url = f"https://data-api.ecb.europa.eu/service/data/{series_key}?format=csvdata&startPeriod={first}"
    raw = pd.read_csv(url, usecols=["TIME_PERIOD", "OBS_VALUE"])
    rate = pd.Series(raw["OBS_VALUE"].values, index=pd.PeriodIndex(raw["TIME_PERIOD"], freq="M"))
    previous_month = calendar.to_period("M") - 1
    missing = sorted(set(previous_month) - set(rate.index))
    if missing:
        raise ValueError(f"No Euribor data for {missing[0]} to {missing[-1]}: change END or the series.")
    daily = rate.reindex(previous_month).values / 100 / trading_days
    return pd.Series(daily, index=calendar, name="rf")

# %% shares
def _current_share_count(ticker_object):
    """Today's number of shares according to Yahoo, or NaN if unavailable."""
    value = None
    try:
        value = ticker_object.fast_info["shares"]
    except Exception:
        value = None
    if not value:
        try:
            value = ticker_object.info.get("sharesOutstanding")
        except Exception:
            value = None
    return float(value) if value else np.nan


def get_share_counts(tickers, calendar, splits, end, use_current_fallback):
    """Number of shares of each company on every trading day, plus a table describing the data.

    Yahoo reports share counts on irregular dates. Each trading day uses the last count reported
    ON OR BEFORE that day: forward-fill only, never back-fill, so no future information is used.
    Days before a company's first report stay empty (the company cannot be ranked), unless
    use_current_fallback is True, in which case today's share count is used on those days.
    """
    last = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    shares = pd.DataFrame(np.nan, index=calendar, columns=list(tickers))
    rows = []
    for t in tickers:
        ticker_object = yf.Ticker(t)
        try:
            hist = ticker_object.get_shares_full(start="2010-01-01", end=last)
        except Exception:
            hist = None
        source, first_date, n_obs, fallback_until = "none", pd.NaT, 0, pd.NaT
        if hist is not None and len(hist.dropna()) > 0:
            hist = hist.dropna()
            idx = pd.to_datetime(hist.index)
            if idx.tz is not None:
                idx = idx.tz_localize(None)
            hist.index = idx.normalize()
            hist = hist.groupby(level=0).last().sort_index()
            # Yahoo's Close is restated for later splits, so restate each share count the same way:
            # multiply it by the ratios of all splits that happened after it was reported.
            sp = splits[t][splits[t] != 0]
            hist = hist * np.array([sp[sp.index > d].prod() for d in hist.index])
            shares[t] = hist.reindex(hist.index.union(calendar)).ffill().reindex(calendar)
            source, first_date, n_obs = "historical", hist.index[0], len(hist)
        gap = shares[t].isna()
        if use_current_fallback and gap.any():
            current = _current_share_count(ticker_object)
            if not np.isnan(current):
                shares.loc[gap, t] = current
                fallback_until = calendar[gap][-1]
                source = "historical, today's count before first date" if n_obs else "today's count only"
        rows.append({"ticker": t, "share data source": source, "first historical date": first_date,
                     "observations": n_obs, "today's count used until": fallback_until})
    info = pd.DataFrame(rows).set_index("ticker")
    return shares, info


def build_market_caps(close, shares, calendar):
    """Market capitalisation = Close (not Adj Close) x number of shares, on every trading day."""
    price = close.reindex(calendar).ffill(limit=5)[shares.columns]   # a price older than 5 trading days counts as missing
    return price * shares.reindex(calendar)

# %% universe
def is_psi_member(ticker, date, membership):
    """True if the ticker was in the PSI index on that date."""
    spells = membership[ticker]
    if isinstance(spells, tuple):
        spells = [spells]
    for entry, exit_ in spells:
        if pd.Timestamp(entry) <= date and (exit_ is None or date < pd.Timestamp(exit_)):
            return True
    return False


def get_decision_dates(calendar, start, end, rebalance):
    """Days on which holdings are chosen: the last trading day before START, then the last
    trading day of every quarter (or of every year)."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    first = calendar[calendar < start][-1]
    days = calendar[(calendar >= start) & (calendar <= end)]
    months = {"quarterly": [3, 6, 9, 12], "annual": [12]}[rebalance]
    month_ends = pd.Series(days, index=days).groupby([days.year, days.month]).last()
    later = [d for d in month_ends if d.month in months and d < days[-1]]
    return pd.DatetimeIndex([first] + later)


def build_targets(decision_dates, mcap, membership, n_stocks, equity_weight, bond_weights):
    """Target weights on every decision date, using only information available on that date.

    Equity sleeve: the n_stocks largest PSI members by market cap, equal-weighted.
    Bond sleeve: the fixed ETF mix.
    Returns (targets, rankings): targets is a table (decision dates x assets) whose rows sum to 1;
    rankings[date] is the full market-cap ranking of the PSI members on that date.
    """
    assets = list(mcap.columns) + list(bond_weights)
    targets = pd.DataFrame(0.0, index=decision_dates, columns=assets)
    rankings = {}
    for d in decision_dates:
        members = [t for t in mcap.columns if is_psi_member(t, d, membership)]
        ranked = mcap.loc[d, members].dropna().sort_values(ascending=False)
        chosen = list(ranked.index[:n_stocks])
        rankings[d] = ranked
        targets.loc[d, chosen] = equity_weight / len(chosen)
        for etf, weight in bond_weights.items():
            targets.loc[d, etf] = (1 - equity_weight) * weight
    return targets, rankings

# %% backtest
def run_backtest(returns, targets, cost_bps, mgmt_fee=0.0, periods=252):
    """Daily returns of a portfolio that is reset to its target weights on each decision date.

    Weights chosen at the close of a decision date apply from the NEXT trading day. Between
    decision dates nothing is traded, so weights drift with returns (buy and hold).
    At each decision date the value traded is sum(|target weight - current weight|); the
    transaction cost is that value times cost_bps / 10000, taken out of the portfolio on the
    first day of the new period. The first purchase (from cash) is charged in the same way.
    The management fee (mgmt_fee per year, as a share of fund value) is charged every trading
    day at mgmt_fee / periods, after that day's return.
    Returns gross (before costs and fee), after_costs (after transaction costs, before the fee)
    and net (after costs and fee) daily returns.
    """
    dates = returns.index
    decision_dates = targets.index
    live = dates[dates > decision_dates[0]]
    gross = pd.Series(0.0, index=live)
    cost = pd.Series(0.0, index=live)
    current = pd.Series(0.0, index=targets.columns)      # before the first purchase: all cash
    log = []
    for i, d in enumerate(decision_dates):
        target = targets.loc[d]
        traded = (target - current).abs().sum()
        period_end = decision_dates[i + 1] if i + 1 < len(decision_dates) else dates[-1]
        days = dates[(dates > d) & (dates <= period_end)]
        growth = (1 + returns.loc[days, targets.columns]).cumprod()
        value = growth.mul(target, axis=1)               # value of each holding; the portfolio is worth 1 on day d
        total = value.sum(axis=1)
        gross.loc[days] = (total / total.shift(1).fillna(1.0) - 1).values
        cost.loc[days[0]] = traded * cost_bps / 10000
        current = value.iloc[-1] / total.iloc[-1]        # drifted weights when the next decision is taken
        log.append({"decision date": d, "value traded": traded, "cost": traded * cost_bps / 10000})
    after_costs = (1 + gross) * (1 - cost) - 1
    fee = pd.Series(mgmt_fee / periods, index=live) # management fee charged every trading day
    net = (1 + after_costs) * (1 - fee) - 1
    return {"gross": gross, "after_costs": after_costs, "net": net, "fee": fee, "rebalances": pd.DataFrame(log).set_index("decision date")}


def find_missing_data(adj_raw, targets, calendar, min_gap=5):
    """List every holding whose prices stop (min_gap or more trading days in a row without a
    price) while it is held. Such a holding earns 0% from its last price onwards, which is the
    same as selling it at the last available price and keeping the cash until the next rebalance."""
    rows = []
    decision_dates = targets.index
    for i, d in enumerate(decision_dates):
        period_end = decision_dates[i + 1] if i + 1 < len(decision_dates) else calendar[-1]
        days = calendar[(calendar > d) & (calendar <= period_end)]
        for t in targets.columns[targets.loc[d] > 0]:
            missing = adj_raw[t].reindex(days).isna()
            run = missing.astype(int).groupby((~missing).cumsum()).cumsum()
            if len(run) and run.max() >= min_gap:
                gap_start = run[run >= min_gap].index[0]
                before = adj_raw[t].loc[:gap_start].dropna()
                rows.append({"ticker": t, "held from": d,
                             "last price on": before.index[-1] if len(before) else pd.NaT,
                             "days without price": int(missing.sum())})
    return pd.DataFrame(rows, columns=["ticker", "held from", "last price on", "days without price"])

# %% metrics
def performance_measures(r, rf, benchmark=None, periods=252):
    """Performance measures from daily returns.

    Annualised mean return = average daily return x periods.
    Annualised volatility  = standard deviation of daily returns x sqrt(periods).
    Sharpe ratio           = annualised mean excess return / annualised volatility of excess returns.
    Alpha and beta         = intercept and slope of the regression of the portfolio's excess
                             return on the benchmark's excess return. Alpha is annualised
                             (x periods); beta is not annualised.
    Tracking error         = annualised standard deviation of (portfolio - benchmark).
    Information ratio      = annualised mean of (portfolio - benchmark) / tracking error.
    """
    excess = r - rf
    out = {
        "Annualized mean return": r.mean() * periods,
        "Annualized volatility": r.std() * np.sqrt(periods),
        "Sharpe ratio": excess.mean() * periods / (excess.std() * np.sqrt(periods)),
    }
    if benchmark is not None:
        bench_excess = benchmark - rf
        beta = excess.cov(bench_excess) / bench_excess.var()
        alpha = (excess.mean() - beta * bench_excess.mean()) * periods
        active = r - benchmark
        tracking_error = active.std() * np.sqrt(periods)
        out["Alpha (annualized)"] = alpha
        out["Beta"] = beta
        out["Tracking error (annualized)"] = tracking_error
        out["Information ratio"] = active.mean() * periods / tracking_error
    return pd.Series(out)


def cumulative(r, start_date):
    """Growth of 1 invested at the close of start_date."""
    growth = (1 + r).cumprod()
    return pd.concat([pd.Series([1.0], index=[start_date]), growth])


def drawdown(r):
    """Percentage fall from the highest value reached so far."""
    growth = (1 + r).cumprod()
    return growth / growth.cummax().clip(lower=1.0) - 1


def calendar_year_returns(series):
    """Compounded return of each series in each calendar year. series = {name: daily returns}."""
    table = pd.DataFrame({name: (1 + r).groupby(r.index.year).prod() - 1 for name, r in series.items()})
    table.index.name = "year"
    return table

# %% pipeline
def load_all_data(start, end, membership, bond_weights, bench_equity, bench_bond, psi_index, rf_series,
                  use_current_shares_fallback, trading_days):
    """Download everything the backtest needs and return it in one dictionary."""
    stocks = sorted(membership)
    etfs = list(bond_weights) + [bench_equity, bench_bond]
    close, adj_raw, splits = download_prices(stocks + etfs + [psi_index], start, end)
    calendar = get_trading_calendar(close, stocks, end)
    first_decision = calendar[calendar < pd.Timestamp(start)][-1]

    # Stop if something that must be available on day one has no price data.
    needed = etfs + [psi_index] + [t for t in stocks if is_psi_member(t, first_decision, membership)]
    recent = calendar[calendar <= first_decision][-5:]
    no_data = [t for t in needed if adj_raw[t].reindex(recent).notna().sum() == 0]
    if no_data:
        print("No price data at START for:", no_data)
        raise ValueError("Stopping: fix these tickers or change START in the config. "
                         "The sample is not shortened silently.")

    adj = adj_raw.reindex(calendar).ffill()                 # a day without a trade keeps the last price (0% return)
    returns = adj.pct_change(fill_method=None).fillna(0.0)
    shares, share_info = get_share_counts(stocks, calendar, splits, end, use_current_shares_fallback)
    mcap = build_market_caps(close, shares, calendar)
    rf = get_risk_free(rf_series, calendar, trading_days)
    return {"calendar": calendar, "close": close, "adj_raw": adj_raw, "returns": returns,
            "shares": shares, "share_info": share_info, "mcap": mcap, "rf": rf,
            "first_decision": first_decision, "stocks": stocks}


def run_strategy(data, start, end, membership, n_stocks, equity_weight, rebalance, cost_bps, mgmt_fee,
                 bond_weights, bench_equity, bench_bond, bench_equity_weight, psi_index):
    """Run the strategy and its benchmark on data already downloaded by load_all_data."""
    decision_dates = get_decision_dates(data["calendar"], start, end, rebalance)
    targets, rankings = build_targets(decision_dates, data["mcap"], membership,
                                      n_stocks, equity_weight, bond_weights)
    portfolio = run_backtest(data["returns"], targets, cost_bps, mgmt_fee)

    # Benchmark: same decision dates, bench_equity_weight in the PSI index and the rest in one bond ETF.
    bench_targets = pd.DataFrame(0.0, index=decision_dates, columns=[bench_equity, bench_bond])
    bench_targets[bench_equity] = bench_equity_weight
    bench_targets[bench_bond] = 1 - bench_equity_weight
    benchmark = run_backtest(data["returns"], bench_targets, cost_bps=0)

    live = portfolio["net"].index
    return {"decision_dates": decision_dates, "targets": targets, "rankings": rankings,
            "portfolio": portfolio, "benchmark": benchmark,
            "psi": data["returns"][psi_index].reindex(live),
            "rf": data["rf"].reindex(live),
            "missing_data": find_missing_data(data["adj_raw"], targets, data["calendar"])}


def performance_table(result, periods):
    """Performance measures of the portfolio (after costs and fee, after costs only, before both) and of the benchmark."""
    net, after_costs, gross = result["portfolio"]["net"], result["portfolio"]["after_costs"], result["portfolio"]["gross"]
    bench, rf = result["benchmark"]["gross"], result["rf"]
    table = pd.DataFrame({
        "Portfolio (after costs and fee)": performance_measures(net, rf, bench, periods),
        "Portfolio (after costs, before fee)": performance_measures(after_costs, rf, bench, periods),
        "Portfolio (before costs and fee)": performance_measures(gross, rf, bench, periods),
        "Benchmark": performance_measures(bench, rf, None, periods),
    })
    return table.reindex(["Annualized mean return", "Annualized volatility", "Sharpe ratio",
                          "Alpha (annualized)", "Beta", "Tracking error (annualized)",
                          "Information ratio"])


def format_performance_table(table):
    """The same table as text: percentages for returns and risks, plain numbers for ratios."""
    percent_rows = ["Annualized mean return", "Annualized volatility", "Alpha (annualized)",
                    "Tracking error (annualized)"]
    text = pd.DataFrame("", index=table.index, columns=table.columns)
    for row in table.index:
        for col in table.columns:
            value = table.loc[row, col]
            if pd.notna(value):
                text.loc[row, col] = f"{value:.2%}" if row in percent_rows else f"{value:.2f}"
    return text

# %% factors
def get_french_factors(file_names, start, end):
    """Monthly factor returns from the Kenneth French Data Library, as decimals.

    Each file is a zipped CSV in percent. The monthly table comes first, under a header line
    that starts with a comma, and ends at the first blank line (the annual table follows).
    """
    tables = []
    for name in file_names:
        url = f"https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{name}_CSV.zip"
        with urllib.request.urlopen(url, timeout=60) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        lines = archive.read(archive.namelist()[0]).decode("latin-1").splitlines()
        header = next(i for i, line in enumerate(lines) if line.startswith(","))
        rows = []
        for line in lines[header + 1:]:
            if not line.strip():
                break
            rows.append(line)
        table = pd.read_csv(io.StringIO("\n".join([lines[header]] + rows)), index_col=0)
        table.index = pd.PeriodIndex(table.index.astype(str).str.strip(), freq="M")
        table.columns = table.columns.str.strip()
        tables.append(table / 100)
    factors = pd.concat(tables, axis=1)
    first, last = pd.Period(start, "M"), pd.Period(end, "M")
    if factors.index[-1] < last:
        raise ValueError(f"The French factors end in {factors.index[-1]}, before END: change END or wait for the update.")
    factors = factors.loc[first:last]
    if (factors <= -0.9999).any().any():
        raise ValueError("The French factor files contain missing values (-99.99) in the sample.")
    return factors


def get_fx_monthly(ticker, start, end):
    """Monthly change of an exchange rate from Yahoo, using the last close of each month."""
    first = (pd.Timestamp(start) - pd.DateOffset(months=2)).strftime("%Y-%m-%d")
    last = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    price = yf.download(ticker, start=first, end=last, auto_adjust=True, progress=False)["Close"].squeeze()
    month_end = price.groupby(price.index.to_period("M")).last()
    return month_end.pct_change().loc[pd.Period(start, "M"):]


def monthly_returns(daily):
    """Compound daily returns into calendar-month returns."""
    return (1 + daily).groupby(daily.index.to_period("M")).prod() - 1


def build_factor_table(daily_returns, rf_daily, factors, fx_change):
    """Monthly excess returns of a portfolio and of the four factors, all in euros over Euribor.

    The French market factor is in US dollars over the US Treasury bill. Its total dollar return
    (Mkt-RF + RF) is converted to euros with the EUR/USD change, then Euribor is subtracted.
    SMB, HML and WML are long-short returns, so they are used as published.
    """
    rf = monthly_returns(rf_daily)
    market_eur = (1 + factors["Mkt-RF"] + factors["RF"]) / (1 + fx_change) - 1
    table = pd.DataFrame({
        "Market": market_eur - rf,
        "Size (SMB)": factors["SMB"],
        "Value (HML)": factors["HML"],
        "Momentum (WML)": factors["WML"],
        "Portfolio": monthly_returns(daily_returns) - rf,
    })
    if table.isna().any().any():
        raise ValueError("Some months are missing in the factor table: " + str(table.index[table.isna().any(axis=1)].tolist()))
    return table


def ols_newey_west(y, X, lags):
    """OLS with a constant. Returns coefficients, Newey-West t-statistics and R-squared.

    Newey-West standard errors allow for autocorrelation up to `lags` periods (Bartlett weights).
    """
    Z = np.column_stack([np.ones(len(X)), X.values])
    coef = np.linalg.lstsq(Z, y.values, rcond=None)[0]
    resid = y.values - Z @ coef
    bread = np.linalg.inv(Z.T @ Z)
    scores = Z * resid[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        weight = 1 - lag / (lags + 1)
        gamma = scores[lag:].T @ scores[:-lag]
        meat += weight * (gamma + gamma.T)
    se = np.sqrt(np.diag(bread @ meat @ bread))
    names = ["Alpha"] + list(X.columns)
    r2 = 1 - (resid ** 2).sum() / ((y.values - y.values.mean()) ** 2).sum()
    return pd.Series(coef, index=names), pd.Series(coef / se, index=names), r2


FACTOR_MODELS = {
    "Market only (CAPM)": ["Market"],
    "Fama-French 3": ["Market", "Size (SMB)", "Value (HML)"],
    "Fama-French 3 + momentum": ["Market", "Size (SMB)", "Value (HML)", "Momentum (WML)"],
}


def factor_regressions(table, lags, periods=12):
    """Alpha, factor loadings, their t-statistics and R-squared for each model in FACTOR_MODELS."""
    out = {}
    for model, columns in FACTOR_MODELS.items():
        coef, t, r2 = ols_newey_west(table["Portfolio"], table[columns], lags)
        row = {"Alpha (annualized)": coef["Alpha"] * periods, "Alpha t-statistic": t["Alpha"]}
        for c in FACTOR_MODELS["Fama-French 3 + momentum"]:
            row[c] = coef.get(c, np.nan)
            row[c + " t-statistic"] = t.get(c, np.nan)
        row["R-squared"] = r2
        out[model] = row
    return pd.DataFrame(out)


def format_factor_table(regressions):
    """Loadings with their t-statistic in brackets; alpha in percent."""
    text = {}
    for model in regressions.columns:
        col = regressions[model]
        rows = {"Alpha (annualized)": f"{col['Alpha (annualized)']:+.2%} ({col['Alpha t-statistic']:.2f})"}
        for c in FACTOR_MODELS["Fama-French 3 + momentum"]:
            rows[c] = "" if pd.isna(col[c]) else f"{col[c]:+.2f} ({col[c + ' t-statistic']:.1f})"
        rows["R-squared"] = f"{col['R-squared']:.2f}"
        text[model] = rows
    return pd.DataFrame(text)


def return_attribution(table, lags, periods=12):
    """Split the average annual excess return into: loading x average factor return, plus alpha.

    The pieces add up exactly to the average excess return, because OLS residuals average zero.
    """
    columns = FACTOR_MODELS["Fama-French 3 + momentum"]
    coef, t, r2 = ols_newey_west(table["Portfolio"], table[columns], lags)
    parts = pd.Series({c: coef[c] * table[c].mean() * periods for c in columns})
    parts["Alpha"] = coef["Alpha"] * periods
    total = table["Portfolio"].mean() * periods
    assert abs(parts.sum() - total) < 1e-10
    return parts, total


def portugal_check(data, sleeve_result, table, lags, periods=12, trading_days=252):
    """Alpha against the Portuguese market: the four factors plus the PSI index over Euribor.

    Yahoo's PSI index excludes dividends. As an approximation, the dividend yield of the stocks
    held (total return from Adj Close minus price return from Close) is added back to the PSI.
    """
    targets = sleeve_result["targets"]
    price = data["close"].reindex(data["calendar"]).ffill()
    price_returns = price.pct_change(fill_method=None).reindex(columns=targets.columns).fillna(0.0)
    price_only = run_backtest(price_returns, targets, 0)["gross"]
    total = run_backtest(data["returns"], targets, 0)["gross"]
    annual = lambda r: (1 + r).prod() ** (trading_days / len(r)) - 1
    dividend_yield = annual(total) - annual(price_only)
    psi = monthly_returns(sleeve_result["psi"]) + dividend_yield / periods - monthly_returns(sleeve_result["rf"])
    X = table[FACTOR_MODELS["Fama-French 3 + momentum"]].assign(Portugal=psi)
    coef, t, r2 = ols_newey_west(table["Portfolio"], X, lags)
    return {"dividend yield": dividend_yield, "alpha": coef["Alpha"] * periods, "alpha t": t["Alpha"],
            "Portugal loading": coef["Portugal"], "R-squared": r2}
