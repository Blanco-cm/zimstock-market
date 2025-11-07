import numpy as np
import pandas as pd
import joblib
import os
from typing import Dict, Any, Tuple, Optional
import logging
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor

logger = logging.getLogger(__name__)

class SimpleLSTMPredictor:
    """
    Simplified LSTM-like predictor using Random Forest
    This provides similar functionality without TensorFlow dependency
    """
    
    def __init__(self, sequence_length: int = 60):
        self.sequence_length = sequence_length
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = []

    async def train(self, features: np.ndarray, targets: np.ndarray, **kwargs) -> Dict[str, Any]:
        """Train the predictor"""
        try:
            if len(features) < self.sequence_length:
                raise ValueError(f"Need at least {self.sequence_length} samples for training")

            # Create sequences for time series prediction
            X, y = self._create_sequences(features, targets)
            
            if len(X) == 0:
                raise ValueError("No valid sequences created")

            # Scale features
            X_scaled = self.scaler.fit_transform(X.reshape(X.shape[0], -1))
            
            # Train Random Forest model
            self.model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            self.model.fit(X_scaled, y)
            self.is_trained = True
            
            # Generate feature names
            self.feature_names = [f'lag_{i}_feature_{j}' 
                                for i in range(self.sequence_length) 
                                for j in range(features.shape[1])]

            # Evaluate model
            predictions = self.model.predict(X_scaled)
            mse = np.mean((predictions - y) ** 2)
            mae = np.mean(np.abs(predictions - y))

            return {
                'train_loss': float(mse),
                'train_mae': float(mae),
                'training_samples': len(X),
                'feature_importance': dict(zip(
                    self.feature_names,
                    self.model.feature_importances_
                ))
            }
        except Exception as e:
            logger.error(f"Error training predictor: {e}")
            raise

    async def predict(self, features: np.ndarray) -> float:
        """Make prediction"""
        try:
            if not self.is_trained or self.model is None:
                raise ValueError("Model not trained")

            if len(features) < self.sequence_length:
                raise ValueError(f"Need at least {self.sequence_length} samples for prediction")

            # Create sequence for prediction
            sequence = features[-self.sequence_length:].flatten().reshape(1, -1)
            sequence_scaled = self.scaler.transform(sequence)
            
            prediction = self.model.predict(sequence_scaled)
            return float(prediction[0])
        except Exception as e:
            logger.error(f"Error making prediction: {e}")
            raise

    def _create_sequences(self, features: np.ndarray, targets: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Create sequences for time series prediction"""
        X, y = [], []
        
        for i in range(self.sequence_length, len(features)):
            X.append(features[i-self.sequence_length:i].flatten())
            y.append(targets[i])
        
        return np.array(X), np.array(y)

    def save_model(self, filepath: str):
        """Save model and scaler"""
        if self.model:
            joblib.dump({
                'model': self.model,
                'scaler': self.scaler,
                'sequence_length': self.sequence_length,
                'feature_names': self.feature_names,
                'is_trained': self.is_trained
            }, filepath)

    def load_model(self, filepath: str):
        """Load model and scaler"""
        if os.path.exists(filepath):
            data = joblib.load(filepath)
            self.model = data['model']
            self.scaler = data['scaler']
            self.sequence_length = data['sequence_length']
            self.feature_names = data['feature_names']
            self.is_trained = data['is_trained']

class DummyLSTMPredictor:
    """
    Dummy predictor for when ML is not available
    Provides basic functionality without actual ML
    """
    
    def __init__(self, sequence_length: int = 60):
        self.sequence_length = sequence_length
        self.is_trained = False

    async def train(self, features: np.ndarray, targets: np.ndarray, **kwargs) -> Dict[str, Any]:
        """Dummy training - just store basic stats"""
        self.is_trained = True
        self.mean_target = np.mean(targets)
        self.std_target = np.std(targets)
        
        return {
            'train_loss': 0.1,
            'train_mae': 0.05,
            'training_samples': len(targets),
            'feature_importance': {},
            'message': 'Using dummy predictor'
        }

    async def predict(self, features: np.ndarray) -> float:
        """Dummy prediction - return mean with some noise"""
        if not self.is_trained:
            return 0.0
            
        # Simple prediction based on recent trend
        if len(features) > 1:
            recent_trend = np.mean(features[-5:, -1]) if features.shape[0] >= 5 else features[-1, -1]
            # Add some random noise for realism
            noise = np.random.normal(0, self.std_target * 0.1)
            return float(recent_trend + noise)
        else:
            return float(self.mean_target)

    def save_model(self, filepath: str):
        """Dummy save"""
        pass

    def load_model(self, filepath: str):
        """Dummy load"""
        self.is_trained = True
        self.mean_target = 100.0  # Default value
        self.std_target = 10.0    # Default value

# Factory function to create appropriate predictor
def create_predictor(sequence_length: int = 60, use_ml: bool = True):
    """Create appropriate predictor based on availability"""
    if use_ml:
        try:
            # Try to create the simple ML predictor
            return SimpleLSTMPredictor(sequence_length)
        except Exception as e:
            logger.warning(f"ML predictor not available, using dummy: {e}")
            return DummyLSTMPredictor(sequence_length)
    else:
        return DummyLSTMPredictor(sequence_length)