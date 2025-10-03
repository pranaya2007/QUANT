import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import pandas_ta as ta
from backtester import BackTester


def process_data(data):
    data['volume_sma'] = data['volume'].rolling(window=20).mean()
    data['atr'] = ta.atr(high=data['high'], low=data['low'],
                         close=data['close'], length=14)
    data['engulfing'] = 0

    prev_open = data['open'].shift(1)
    prev_close = data['close'].shift(1)

    bullish = (prev_close < prev_open) & (data['close'] > data['open']) & (
        data['close'] > prev_open) & (data['open'] < prev_close)
    bearish = (prev_close > prev_open) & (data['close'] < data['open']) & (
        data['open'] > prev_close) & (data['close'] < prev_open)

    data.loc[bullish, 'engulfing'] = 1
    data.loc[bearish, 'engulfing'] = -1

    return data


def strat(data):
    signals = []
    position = 0
    entry_price = 0
    atr_multiplier = 1.5

    for i in range(len(data)):
        row = data.iloc[i]
        signal = 0

        if position == 0:
            if row['volume'] > row['volume_sma'] and row['engulfing'] == 1:
                signal = 1
                entry_price = row['open']
                position = 1
            elif row['volume'] > row['volume_sma'] and row['engulfing'] == -1:
                signal = -1
                entry_price = row['open']
                position = -1

        elif position == 1:
            stop_loss = entry_price - atr_multiplier * row['atr']
            if row['low'] < stop_loss or row['engulfing'] == -1:
                signal = 0
                position = 0

        elif position == -1:
            stop_loss = entry_price + atr_multiplier * row['atr']
            if row['high'] > stop_loss or row['engulfing'] == 1:
                signal = 0
                position = 0

        signals.append(signal)

    data['signals'] = signals
    return data


if __name__ == "__main__":
    data = pd.read_csv("BTC_2019_2023_1d.csv")

    data = process_data(data)
    data = strat(data)

    data.to_csv("signals.csv", index=False)

    bt = BackTester(symbol="BTCUSDT",
                    signal_data_path="signals.csv", compound_flag=1)

    bt.run_backtest()
    bt.print_results()
    bt.plot()
