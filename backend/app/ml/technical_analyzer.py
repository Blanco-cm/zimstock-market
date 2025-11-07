import pandas as pd
import numpy as np
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class TechnicalAnalyzer:
    def __init__(self):
        self.indicators = {}

    async def calculate_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate technical indicators"""
        try:
            indicators = {}
            
            # Price data
            close_prices = df['close'].values
            high_prices = df['high'].values
            low_prices = df['low'].values
            volumes = df['volume'].values

            # Moving averages
            indicators['moving_avg_20'] = float(self._sma(close_prices, 20))
            indicators['moving_avg_50'] = float(self._sma(close_prices, 50))
            indicators['moving_avg_200'] = float(self._sma(close_prices, 200))

            # RSI
            indicators['rsi'] = float(self._rsi(close_prices))

            # MACD
            macd, signal = self._macd(close_prices)
            indicators['macd'] = float(macd)
            indicators['macd_signal'] = float(signal)
            indicators['macd_histogram'] = float(macd - signal)

            # Bollinger Bands
            bb_upper, bb_lower, bb_middle = self._bollinger_bands(close_prices)
            indicators['bollinger_upper'] = float(bb_upper)
            indicators['bollinger_lower'] = float(bb_lower)
            indicators['bollinger_middle'] = float(bb_middle)

            # Volume indicators
            indicators['volume_sma'] = float(self._sma(volumes, 20))
            indicators['volume_ratio'] = float(volumes[-1] / self._sma(volumes, 20))

            return indicators
        except Exception as e:
            logger.error(f"Error calculating technical indicators: {e}")
            return {}

    async def generate_signals(self, df: pd.DataFrame, indicators: Dict[str, Any]) -> Dict[str, Any]:
        """Generate trading signals based on indicators"""
        try:
            signals = {
                'buy_signals': 0,
                'sell_signals': 0,
                'neutral_signals': 0,
                'signals': []
            }

            # RSI signals
            rsi = indicators.get('rsi', 50)
            if rsi < 30:
                signals['buy_signals'] += 1
                signals['signals'].append({'type': 'BUY', 'indicator': 'RSI', 'strength': 'STRONG'})
            elif rsi > 70:
                signals['sell_signals'] += 1
                signals['signals'].append({'type': 'SELL', 'indicator': 'RSI', 'strength': 'STRONG'})

            # MACD signals
            macd = indicators.get('macd', 0)
            macd_signal = indicators.get('macd_signal', 0)
            if macd > macd_signal:
                signals['buy_signals'] += 1
                signals['signals'].append({'type': 'BUY', 'indicator': 'MACD', 'strength': 'MEDIUM'})
            else:
                signals['sell_signals'] += 1
                signals['signals'].append({'type': 'SELL', 'indicator': 'MACD', 'strength': 'MEDIUM'})

            # Moving average signals
            price = df['close'].iloc[-1]
            ma_20 = indicators.get('moving_avg_20', price)
            ma_50 = indicators.get('moving_avg_50', price)
            
            if price > ma_20 and price > ma_50:
                signals['buy_signals'] += 1
                signals['signals'].append({'type': 'BUY', 'indicator': 'MA', 'strength': 'WEAK'})
            elif price < ma_20 and price < ma_50:
                signals['sell_signals'] += 1
                signals['signals'].append({'type': 'SELL', 'indicator': 'MA', 'strength': 'WEAK'})

            signals['neutral_signals'] = max(0, 3 - signals['buy_signals'] - signals['sell_signals'])

            return signals
        except Exception as e:
            logger.error(f"Error generating signals: {e}")
            return {'buy_signals': 0, 'sell_signals': 0, 'neutral_signals': 0, 'signals': []}

    async def predict_trend(self, df: pd.DataFrame, indicators: Dict[str, Any]) -> Dict[str, Any]:
        """Predict price trend"""
        try:
            # Simple trend prediction based on multiple indicators
            buy_signals = 0
            total_signals = 0

            # RSI trend
            rsi = indicators.get('rsi', 50)
            if rsi < 40:
                buy_signals += 1
            total_signals += 1

            # MACD trend
            macd_hist = indicators.get('macd_histogram', 0)
            if macd_hist > 0:
                buy_signals += 1
            total_signals += 1

            # Moving average trend
            price = df['close'].iloc[-1]
            ma_20 = indicators.get('moving_avg_20', price)
            if price > ma_20:
                buy_signals += 1
            total_signals += 1

            confidence = buy_signals / total_signals if total_signals > 0 else 0.5
            direction = "UP" if confidence > 0.5 else "DOWN"

            return {
                'direction': direction,
                'confidence': confidence,
                'expected_price': price * (1 + (0.02 if direction == "UP" else -0.02)),
                'timeframe': 'short_term'
            }
        except Exception as e:
            logger.error(f"Error predicting trend: {e}")
            return {'direction': 'NEUTRAL', 'confidence': 0.5, 'expected_price': 0, 'timeframe': 'unknown'}

    def _sma(self, values: np.ndarray, period: int) -> float:
        """Simple Moving Average"""
        if len(values) < period:
            return float(values[-1]) if len(values) > 0 else 0.0
        return float(np.mean(values[-period:]))

    def _ema(self, values: np.ndarray, period: int) -> float:
        """Exponential Moving Average"""
        if len(values) < period:
            return float(values[-1]) if len(values) > 0 else 0.0
        
        weights = np.exp(np.linspace(-1., 0., period))
        weights /= weights.sum()
        return float(np.convolve(values[-period:], weights, mode='valid')[0])

    def _rsi(self, prices: np.ndarray, period: int = 14) -> float:
        """Relative Strength Index"""
        if len(prices) < period + 1:
            return 50.0

        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gains = np.mean(gains[-period:])
        avg_losses = np.mean(losses[-period:])

        if avg_losses == 0:
            return 100.0

        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        return float(rsi)

    def _macd(self, prices: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
        """MACD indicator"""
        if len(prices) < slow:
            return 0.0, 0.0

        ema_fast = self._ema(prices, fast)
        ema_slow = self._ema(prices, slow)
        macd = ema_fast - ema_slow

        # Simplified signal line calculation
        if len(prices) >= slow + signal:
            recent_prices = prices[-(slow + signal):-signal]
            signal_ema_fast = self._ema(recent_prices, fast)
            signal_ema_slow = self._ema(recent_prices, slow)
            signal_line = signal_ema_fast - signal_ema_slow
        else:
            signal_line = macd

        return macd, signal_line

    def _bollinger_bands(self, prices: np.ndarray, period: int = 20, std_dev: int = 2) -> tuple:
        """Bollinger Bands"""
        if len(prices) < period:
            middle = float(prices[-1]) if len(prices) > 0 else 0.0
            return middle, middle, middle

        slice_prices = prices[-period:]
        middle = np.mean(slice_prices)
        std = np.std(slice_prices)

        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)

        return float(upper), float(lower), float(middle)