import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class FeatureEngineer:
    def __init__(self):
        self.feature_config = {
            'technical_indicators': True,
            'price_features': True,
            'volume_features': True,
            'statistical_features': True
        }

    async def prepare_features(
        self, 
        df: pd.DataFrame, 
        horizon: str = "1w"
    ) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """Prepare features and target for ML model"""
        try:
            # Create features DataFrame
            features_df = await self._create_features(df)
            
            # Create target based on horizon
            target = await self._create_target(df, horizon)
            
            # Align features and target
            features, target_aligned = self._align_features_target(features_df, target)
            
            # Get feature names
            feature_names = features_df.columns.tolist()
            
            return features, target_aligned, feature_names
        except Exception as e:
            logger.error(f"Error preparing features: {e}")
            raise

    async def _create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create feature set from raw data"""
        try:
            features = pd.DataFrame(index=df.index)
            
            # Price-based features
            if self.feature_config['price_features']:
                features = await self._add_price_features(features, df)
            
            # Technical indicators
            if self.feature_config['technical_indicators']:
                features = await self._add_technical_indicators(features, df)
            
            # Volume features
            if self.feature_config['volume_features']:
                features = await self._add_volume_features(features, df)
            
            # Statistical features
            if self.feature_config['statistical_features']:
                features = await self._add_statistical_features(features, df)
            
            # Remove any rows with NaN values
            features = features.dropna()
            
            return features
        except Exception as e:
            logger.error(f"Error creating features: {e}")
            raise

    async def _add_price_features(self, features: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
        """Add price-based features"""
        try:
            close = df['close']
            high = df['high']
            low = df['low']
            
            # Returns
            features['return_1d'] = close.pct_change(1)
            features['return_5d'] = close.pct_change(5)
            features['return_20d'] = close.pct_change(20)
            
            # Volatility
            features['volatility_5d'] = close.pct_change().rolling(5).std()
            features['volatility_20d'] = close.pct_change().rolling(20).std()
            
            # High-Low features
            features['high_low_ratio'] = high / low
            features['close_to_high'] = close / high
            features['close_to_low'] = close / low
            
            # Price position
            features['price_position_20d'] = (close - close.rolling(20).min()) / (
                close.rolling(20).max() - close.rolling(20).min()
            )
            
            return features
        except Exception as e:
            logger.error(f"Error adding price features: {e}")
            return features

    async def _add_technical_indicators(self, features: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators"""
        try:
            close = df['close']
            high = df['high']
            low = df['low']
            volume = df['volume']
            
            # Moving averages
            features['sma_20'] = close.rolling(20).mean()
            features['sma_50'] = close.rolling(50).mean()
            features['ema_12'] = close.ewm(span=12).mean()
            features['ema_26'] = close.ewm(span=26).mean()
            
            # RSI
            features['rsi_14'] = self._calculate_rsi(close, 14)
            
            # MACD
            macd, signal = self._calculate_macd(close)
            features['macd'] = macd
            features['macd_signal'] = signal
            features['macd_histogram'] = macd - signal
            
            # Bollinger Bands
            bb_upper, bb_lower, bb_middle = self._calculate_bollinger_bands(close)
            features['bb_upper'] = bb_upper
            features['bb_lower'] = bb_lower
            features['bb_middle'] = bb_middle
            features['bb_position'] = (close - bb_lower) / (bb_upper - bb_lower)
            
            return features
        except Exception as e:
            logger.error(f"Error adding technical indicators: {e}")
            return features

    async def _add_volume_features(self, features: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
        """Add volume-based features"""
        try:
            volume = df['volume']
            close = df['close']
            
            # Volume indicators
            features['volume_sma_20'] = volume.rolling(20).mean()
            features['volume_ratio'] = volume / volume.rolling(20).mean()
            
            # Price-Volume correlation
            features['price_volume_corr_5d'] = close.rolling(5).corr(volume)
            features['price_volume_corr_20d'] = close.rolling(20).corr(volume)
            
            # On-Balance Volume (simplified)
            obv = self._calculate_obv(close, volume)
            features['obv'] = obv
            features['obv_5d_change'] = obv.pct_change(5)
            
            return features
        except Exception as e:
            logger.error(f"Error adding volume features: {e}")
            return features

    async def _add_statistical_features(self, features: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
        """Add statistical features"""
        try:
            close = df['close']
            returns = close.pct_change()
            
            # Statistical moments
            features['returns_skew_20d'] = returns.rolling(20).skew()
            features['returns_kurtosis_20d'] = returns.rolling(20).kurt()
            
            # Autocorrelation
            features['autocorr_1d'] = returns.rolling(20).apply(
                lambda x: x.autocorr(lag=1), raw=False
            )
            features['autocorr_5d'] = returns.rolling(20).apply(
                lambda x: x.autocorr(lag=5), raw=False
            )
            
            # Hurst exponent (simplified)
            features['hurst_20d'] = returns.rolling(20).apply(
                self._calculate_hurst, raw=False
            )
            
            return features
        except Exception as e:
            logger.error(f"Error adding statistical features: {e}")
            return features

    async def _create_target(self, df: pd.DataFrame, horizon: str) -> pd.Series:
        """Create target variable based on prediction horizon"""
        try:
            close = df['close']
            
            # Determine lookahead period based on horizon
            if horizon == "1d":
                periods = 1
            elif horizon == "1w":
                periods = 5
            elif horizon == "1m":
                periods = 21
            elif horizon == "3m":
                periods = 63
            else:
                periods = 1
            
            # Future return (regression target)
            future_return = close.shift(-periods) / close - 1
            
            # For classification, you could create binary targets:
            # target_class = (future_return > 0).astype(int)
            
            return future_return
        except Exception as e:
            logger.error(f"Error creating target: {e}")
            raise

    def _align_features_target(self, features: pd.DataFrame, target: pd.Series) -> Tuple[np.ndarray, np.ndarray]:
        """Align features and target, removing NaN values"""
        try:
            # Combine to ensure alignment
            combined = pd.concat([features, target.rename('target')], axis=1)
            combined = combined.dropna()
            
            # Separate features and target
            features_aligned = combined[features.columns].values
            target_aligned = combined['target'].values
            
            return features_aligned, target_aligned
        except Exception as e:
            logger.error(f"Error aligning features and target: {e}")
            raise

    def _calculate_rsi(self, series: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI"""
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_macd(self, series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
        """Calculate MACD"""
        ema_fast = series.ewm(span=fast).mean()
        ema_slow = series.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        macd_signal = macd.ewm(span=signal).mean()
        return macd, macd_signal

    def _calculate_bollinger_bands(self, series: pd.Series, period: int = 20, std: int = 2) -> tuple:
        """Calculate Bollinger Bands"""
        sma = series.rolling(period).mean()
        rolling_std = series.rolling(period).std()
        upper = sma + (rolling_std * std)
        lower = sma - (rolling_std * std)
        return upper, lower, sma

    def _calculate_obv(self, close: pd.Series, volume: pd.Series) -> pd.Series:
        """Calculate On-Balance Volume"""
        obv = (np.sign(close.diff()) * volume).fillna(0).cumsum()
        return obv

    def _calculate_hurst(self, series: pd.Series) -> float:
        """Calculate Hurst exponent (simplified)"""
        if len(series) < 2:
            return 0.5
        try:
            lags = range(2, min(20, len(series)))
            tau = [np.std(np.subtract(series[lag:].values, series[:-lag].values)) for lag in lags]
            poly = np.polyfit(np.log(lags), np.log(tau), 1)
            return poly[0]
        except:
            return 0.5