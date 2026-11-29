# DEAVO SMC PRO — Free Testing Build

This is an early research prototype. It is **not** a production-grade or exchange-certified scanner.

## Run locally
1. Install Python 3.10+.
2. Extract this folder.
3. Open terminal in this folder:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Enter symbols such as `RELIANCE, INFY, TCS` and press Scan.

## NSE universe
- Upload the NSE `EQUITY_L.csv` file (must contain a `SYMBOL` column), or try the in-app NSE list download.
- Start with 20–50 symbols. Yahoo Finance may throttle or omit some NSE intraday data.
- The app shows attempted symbols, signals, and data failures separately.

## Important limitations
- Free Yahoo Finance intraday data is only for initial logic testing. It may be delayed, incomplete, rate-limited, or unavailable for some symbols.
- The current OB is explicitly a heuristic proxy, not a definitive institutional order-block detector.
- Liquidity is inferred from candle swing highs/lows, not actual exchange order-book liquidity.
- VWAP is calculated over downloaded candles and may not reset exactly at the NSE session boundary.
- The current build analyzes one timeframe at a time. Multi-timeframe confluence, robust historical backtesting, paper trading, alerts, chart annotations for OB/FVG/BOS, and Kite Connect integration are not yet implemented.
- Do not use these outputs as trade instructions. Validate definitions and backtest before risking money.
- Never commit API keys, access tokens, passwords, or `.env` files to GitHub.

## Planned next milestones
1. Validate swing/BOS/CHOCH and liquidity definitions against chart examples.
2. Add true session VWAP and explicit OB/FVG lifecycle states.
3. Add multi-timeframe analysis and annotated chart overlays.
4. Add historical backtesting with fees/slippage and out-of-sample validation.
5. Add a Kite Connect provider with secure Streamlit secrets and rate-limit-aware batching.
6. Add paper trading; live execution remains out of scope until separately reviewed.
