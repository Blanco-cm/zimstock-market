import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
import joblib
import os
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings

from app.config import settings
from app.ml.feature_engineering import FeatureEngineer
from app.ml.lstm_predictor import create_predictor

logger = logging.getLogger(__name__)
warnings.filterwarnings('ignore')

class MLService:
    """
    Machine Learning service without TensorFlow dependency
    Uses scikit-learn for all ML tasks
    """
    
    def __init__(self):
        self.models_dir = settings.ML_MODELS_DIR
        self.feature_engineer = FeatureEngineer()
        self.scalers = {}
        self.models = {}
        
        # Create models directory if it doesn't exist
        os.makedirs(self.models_dir, exist_ok=True)
        
        # Load pre-trained models if available
        self._load_models()

    async def predict_price(
        self, 
        symbol: str, 
        horizon: str = "1w",
        db: Any = None
    ) -> Dict[str, Any]:
        """Predict stock price for given horizon using scikit-learn"""
        try:
            # Get historical data
            from app.services.stock_service import StockService
            stock_service = StockService(db)
            history = stock_service.get_stock_history(symbol, "2y")
            
            if len(history) < 100:
                # Use simple prediction for insufficient data
                return await self._simple_prediction(symbol, history)

            # Convert to DataFrame
            df = pd.DataFrame([{
                'date': h.date,
                'open': h.open_price,
                'high': h.high_price,
                'low': h.low_price,
                'close': h.close_price,
                'volume': h.volume
            } for h in history])

            # Prepare features and target
            features, target, feature_names = await self.feature_engineer.prepare_features(
                df, horizon
            )

            if len(features) < 50:
                return await self._simple_prediction(symbol, history)

            # Get or train model
            model_key = f"{symbol}_{horizon}"
            model = await self._get_model(model_key, features, target)

            # Make prediction
            latest_features = features[-1].reshape(1, -1)
            prediction = model.predict(latest_features)[0]
            
            # Calculate confidence
            confidence = await self._calculate_prediction_confidence(
                model, features, target
            )

            # Determine direction
            current_price = df['close'].iloc[-1]
            direction = "UP" if prediction > current_price else "DOWN"

            # Feature importance
            feature_importance = await self._get_feature_importance(
                model, feature_names
            )

            return {
                'symbol': symbol,
                'predicted_price': float(prediction),
                'current_price': float(current_price),
                'confidence': float(confidence),
                'direction': direction,
                'prediction_horizon': horizon,
                'features_importance': feature_importance,
                'timestamp': datetime.now(),
                'model_type': 'RandomForest'
            }
        except Exception as e:
            logger.error(f"Error in price prediction for {symbol}: {e}")
            # Fallback to simple prediction
            return await self._simple_prediction(symbol, [])

    async def train_time_series_model(
        self, 
        symbol: str, 
        df: pd.DataFrame, 
        sequence_length: int = 60
    ) -> Dict[str, Any]:
        """Train time series model using our simple LSTM predictor"""
        try:
            # Use our simple predictor
            predictor = create_predictor(sequence_length, use_ml=True)
            
            # Prepare features
            features, target, _ = await self.feature_engineer.prepare_features(df, "1w")
            
            if len(features) < 100:
                raise ValueError("Insufficient data for time series training")

            # Train the model
            result = await predictor.train(features, target)
            
            # Save model
            model_path = os.path.join(self.models_dir, f"ts_{symbol}.joblib")
            predictor.save_model(model_path)

            return {
                'symbol': symbol,
                'model_type': 'TimeSeries',
                'sequence_length': sequence_length,
                **result
            }
        except Exception as e:
            logger.error(f"Error training time series model for {symbol}: {e}")
            raise

    async def train_random_forest(
        self, 
        symbol: str, 
        df: pd.DataFrame, 
        horizon: str = "1w"
    ) -> Dict[str, Any]:
        """Train Random Forest model"""
        try:
            # Prepare features
            features, target, feature_names = await self.feature_engineer.prepare_features(
                df, horizon
            )

            if len(features) < 100:
                raise ValueError("Insufficient data for Random Forest training")

            # Split data
            split_idx = int(0.8 * len(features))
            X_train, X_test = features[:split_idx], features[split_idx:]
            y_train, y_test = target[:split_idx], target[split_idx:]

            # Scale features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)

            # Train model
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            model.fit(X_train_scaled, y_train)

            # Evaluate model
            train_pred = model.predict(X_train_scaled)
            test_pred = model.predict(X_test_scaled)
            
            train_mae = mean_absolute_error(y_train, train_pred)
            test_mae = mean_absolute_error(y_test, test_pred)
            train_rmse = np.sqrt(mean_squared_error(y_train, train_pred))
            test_rmse = np.sqrt(mean_squared_error(y_test, test_pred))

            # Save model
            model_key = f"rf_{symbol}_{horizon}"
            model_path = os.path.join(self.models_dir, f"{model_key}.joblib")
            scaler_path = os.path.join(self.models_dir, f"{model_key}_scaler.joblib")
            
            joblib.dump(model, model_path)
            joblib.dump(scaler, scaler_path)

            # Store in memory
            self.models[model_key] = model
            self.scalers[model_key] = scaler

            return {
                'symbol': symbol,
                'model_type': 'RandomForest',
                'horizon': horizon,
                'train_mae': float(train_mae),
                'test_mae': float(test_mae),
                'train_rmse': float(train_rmse),
                'test_rmse': float(test_rmse),
                'feature_importance': dict(zip(feature_names, model.feature_importances_)),
                'training_samples': len(X_train),
                'validation_samples': len(X_test)
            }
        except Exception as e:
            logger.error(f"Error training Random Forest for {symbol}: {e}")
            raise

    async def calculate_technical_indicators(
        self, 
        df: pd.DataFrame
    ) -> Dict[str, float]:
        """Calculate technical indicators for features"""
        try:
            indicators = {}
            
            # Price-based indicators
            close_prices = df['close'].values
            high_prices = df['high'].values
            low_prices = df['low'].values
            volumes = df['volume'].values

            # Simple Moving Averages
            indicators['sma_20'] = float(np.mean(close_prices[-20:])) if len(close_prices) >= 20 else float(close_prices[-1])
            indicators['sma_50'] = float(np.mean(close_prices[-50:])) if len(close_prices) >= 50 else float(close_prices[-1])
            indicators['sma_200'] = float(np.mean(close_prices[-200:])) if len(close_prices) >= 200 else float(close_prices[-1])

            # RSI
            indicators['rsi'] = float(self._calculate_rsi(close_prices))

            # MACD
            macd, signal = self._calculate_macd(close_prices)
            indicators['macd'] = float(macd)
            indicators['macd_signal'] = float(signal)
            indicators['macd_histogram'] = float(macd - signal)

            # Volume indicators
            indicators['volume_sma'] = float(np.mean(volumes[-20:])) if len(volumes) >= 20 else float(volumes[-1])
            if len(volumes) >= 20:
                indicators['volume_ratio'] = float(volumes[-1] / np.mean(volumes[-20:]))
            else:
                indicators['volume_ratio'] = 1.0

            return indicators
        except Exception as e:
            logger.error(f"Error calculating technical indicators: {e}")
            return {}

    async def _simple_prediction(self, symbol: str, history: List) -> Dict[str, Any]:
        """Simple prediction when ML is not available or data is insufficient"""
        try:
            if history and len(history) > 0:
                current_price = history[-1].close_price
                # Simple prediction based on recent trend
                if len(history) > 5:
                    recent_prices = [h.close_price for h in history[-5:]]
                    trend = np.polyfit(range(5), recent_prices, 1)[0]
                    predicted_price = current_price + trend * 2
                else:
                    predicted_price = current_price * 1.02  # 2% increase
            else:
                current_price = 100.0  # Default
                predicted_price = 102.0  # Default

            return {
                'symbol': symbol,
                'predicted_price': float(predicted_price),
                'current_price': float(current_price),
                'confidence': 0.5,
                'direction': "UP" if predicted_price > current_price else "DOWN",
                'prediction_horizon': "1w",
                'features_importance': {},
                'timestamp': datetime.now(),
                'model_type': 'SimpleTrend',
                'note': 'Using simple trend prediction'
            }
        except Exception as e:
            logger.error(f"Error in simple prediction for {symbol}: {e}")
            # Final fallback
            return {
                'symbol': symbol,
                'predicted_price': 100.0,
                'current_price': 100.0,
                'confidence': 0.3,
                'direction': "NEUTRAL",
                'prediction_horizon': "1w",
                'features_importance': {},
                'timestamp': datetime.now(),
                'model_type': 'Fallback',
                'note': 'Using fallback prediction'
            }

    async def _get_model(
        self, 
        model_key: str, 
        features: np.ndarray, 
        target: np.ndarray
    ):
        """Get or train model for given key"""
        try:
            if model_key in self.models:
                return self.models[model_key]

            # Check if model exists on disk
            model_path = os.path.join(self.models_dir, f"{model_key}.joblib")
            if os.path.exists(model_path):
                model = joblib.load(model_path)
                self.models[model_key] = model
                return model

            # Train new model
            return await self._train_new_model(model_key, features, target)
        except Exception as e:
            logger.error(f"Error getting model {model_key}: {e}")
            # Return a simple model as fallback
            return await self._create_fallback_model()

    async def _train_new_model(
        self, 
        model_key: str, 
        features: np.ndarray, 
        target: np.ndarray
    ):
        """Train a new model"""
        try:
            # Use Random Forest
            model = RandomForestRegressor(
                n_estimators=50,  # Smaller for faster training
                max_depth=8,
                random_state=42
            )

            # Scale features
            scaler = StandardScaler()
            features_scaled = scaler.fit_transform(features)

            model.fit(features_scaled, target)

            # Save model and scaler
            model_path = os.path.join(self.models_dir, f"{model_key}.joblib")
            scaler_path = os.path.join(self.models_dir, f"{model_key}_scaler.joblib")
            
            joblib.dump(model, model_path)
            joblib.dump(scaler, scaler_path)

            self.models[model_key] = model
            self.scalers[model_key] = scaler

            return model
        except Exception as e:
            logger.error(f"Error training new model {model_key}: {e}")
            return await self._create_fallback_model()

    async def _create_fallback_model(self):
        """Create a simple fallback model"""
        from sklearn.dummy import DummyRegressor
        model = DummyRegressor(strategy="mean")
        # Dummy model doesn't need training data for this simple case
        import numpy as np
        model.fit(np.array([[0]]), np.array([0]))
        return model

    async def _calculate_prediction_confidence(
        self, 
        model, 
        features: np.ndarray, 
        target: np.ndarray
    ) -> float:
        """Calculate prediction confidence"""
        try:
            if hasattr(model, 'score'):
                scaler = self.scalers.get('default')
                if scaler:
                    features_scaled = scaler.transform(features)
                    score = model.score(features_scaled, target)
                    confidence = max(0.1, min(0.9, (score + 1) / 2))
                else:
                    confidence = 0.5
            else:
                # For dummy models
                confidence = 0.3

            return confidence
        except Exception as e:
            logger.warning(f"Error calculating confidence: {e}")
            return 0.5

    async def _get_feature_importance(
        self, 
        model, 
        feature_names: List[str]
    ) -> Dict[str, float]:
        """Get feature importance from model"""
        try:
            if hasattr(model, 'feature_importances_'):
                importance_dict = dict(zip(feature_names, model.feature_importances_))
                # Normalize to sum to 1
                total = sum(importance_dict.values())
                if total > 0:
                    return {k: v/total for k, v in importance_dict.items()}
            return {name: 0.0 for name in feature_names}
        except Exception as e:
            logger.warning(f"Error getting feature importance: {e}")
            return {}

    def _calculate_rsi(self, prices: np.ndarray, period: int = 14) -> float:
        """Calculate RSI"""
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

    def _calculate_macd(
        self, 
        prices: np.ndarray, 
        fast: int = 12, 
        slow: int = 26
    ) -> Tuple[float, float]:
        """Calculate MACD (simplified)"""
        if len(prices) < slow:
            return 0.0, 0.0

        # Simple EMA calculation
        def ema(data, period):
            if len(data) < period:
                return data[-1]
            weights = np.exp(np.linspace(-1., 0., period))
            weights /= weights.sum()
            return np.convolve(data[-period:], weights, mode='valid')[0]

        ema_fast = ema(prices, fast)
        ema_slow = ema(prices, slow)
        macd = ema_fast - ema_slow
        
        # Simple signal line (EMA of MACD)
        signal = ema(np.array([macd]), 9) if len(prices) >= slow + 9 else macd

        return macd, signal

    def _load_models(self):
        """Load pre-trained models from disk"""
        try:
            if not os.path.exists(self.models_dir):
                return

            for filename in os.listdir(self.models_dir):
                if filename.endswith('.joblib') and not filename.endswith('_scaler.joblib'):
                    model_key = filename.replace('.joblib', '')
                    model_path = os.path.join(self.models_dir, filename)
                    
                    try:
                        model = joblib.load(model_path)
                        self.models[model_key] = model
                        logger.info(f"Loaded model: {model_key}")
                    except Exception as e:
                        logger.warning(f"Failed to load model {filename}: {e}")

        except Exception as e:
            logger.error(f"Error loading models: {e}")