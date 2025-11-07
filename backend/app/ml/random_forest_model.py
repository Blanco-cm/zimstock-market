from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, accuracy_score
import joblib
import numpy as np
from typing import Dict, Any, Tuple, Union
import logging

logger = logging.getLogger(__name__)

class RandomForestModel:
    def __init__(self, model_type: str = 'regressor', **kwargs):
        self.model_type = model_type
        self.scaler = StandardScaler()
        self.is_trained = False
        
        if model_type == 'regressor':
            self.model = RandomForestRegressor(**kwargs)
        else:
            self.model = RandomForestClassifier(**kwargs)

    async def train(self, features: np.ndarray, targets: np.ndarray) -> Dict[str, Any]:
        """Train Random Forest model"""
        try:
            if len(features) == 0:
                raise ValueError("No features provided for training")

            # Scale features
            features_scaled = self.scaler.fit_transform(features)
            
            # Train model
            self.model.fit(features_scaled, targets)
            self.is_trained = True

            # Evaluate
            predictions = self.model.predict(features_scaled)
            
            if self.model_type == 'regressor':
                mae = mean_absolute_error(targets, predictions)
                rmse = np.sqrt(mean_squared_error(targets, predictions))
                metrics = {'mae': mae, 'rmse': rmse}
            else:
                accuracy = accuracy_score(targets, predictions)
                metrics = {'accuracy': accuracy}

            return {
                **metrics,
                'training_samples': len(features),
                'feature_importance': dict(zip(
                    [f'feature_{i}' for i in range(features.shape[1])],
                    self.model.feature_importances_
                ))
            }
        except Exception as e:
            logger.error(f"Error training Random Forest: {e}")
            raise

    async def predict(self, features: np.ndarray) -> Union[float, int]:
        """Make prediction using trained model"""
        try:
            if not self.is_trained:
                raise ValueError("Model not trained")

            features_scaled = self.scaler.transform(features.reshape(1, -1))
            prediction = self.model.predict(features_scaled)
            return prediction[0]
        except Exception as e:
            logger.error(f"Error making Random Forest prediction: {e}")
            raise

    def save_model(self, filepath: str):
        """Save model and scaler"""
        joblib.dump(self.model, filepath)
        joblib.dump(self.scaler, filepath + '_scaler.pkl')

    def load_model(self, filepath: str):
        """Load model and scaler"""
        self.model = joblib.load(filepath)
        self.scaler = joblib.load(filepath + '_scaler.pkl')
        self.is_trained = True