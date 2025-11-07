import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from scipy import stats

logger = logging.getLogger(__name__)

class SeasonalAnalyzer:
    def __init__(self):
        self.min_data_points = 20  # Minimum data points for reliable analysis

    async def analyze(
        self, 
        df: pd.DataFrame, 
        years_back: int = 5
    ) -> Dict[str, Any]:
        """Perform seasonal analysis on stock data"""
        try:
            # Ensure we have enough data
            if len(df) < self.min_data_points:
                raise ValueError("Insufficient data for seasonal analysis")

            # Convert date column if needed
            if not pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = pd.to_datetime(df['date'])

            # Calculate returns
            df = self._calculate_returns(df)

            # Analyze monthly patterns
            monthly_analysis = self._analyze_monthly_patterns(df, years_back)

            # Generate prediction for next month
            prediction = self._predict_next_month(monthly_analysis)

            # Generate trading strategies
            trading_strategies = self._generate_trading_strategies(monthly_analysis)

            # Calculate overall confidence
            confidence = self._calculate_confidence(monthly_analysis)

            return {
                'monthly_analysis': monthly_analysis,
                'prediction': prediction,
                'trading_strategies': trading_strategies,
                'confidence': confidence
            }
        except Exception as e:
            logger.error(f"Error in seasonal analysis: {e}")
            raise

    def _calculate_returns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate daily returns and add month/year columns"""
        df = df.copy()
        df = df.sort_values('date')
        
        # Calculate daily returns
        df['daily_return'] = df['close'].pct_change()
        
        # Add month and year columns
        df['month'] = df['date'].dt.month
        df['year'] = df['date'].dt.year
        df['month_year'] = df['date'].dt.to_period('M')
        
        # Remove first row with NaN return
        df = df.dropna(subset=['daily_return'])
        
        return df

    def _analyze_monthly_patterns(
        self, 
        df: pd.DataFrame, 
        years_back: int
    ) -> Dict[str, Dict[str, Any]]:
        """Analyze performance patterns for each month"""
        try:
            # Filter data for the specified years
            cutoff_date = datetime.now() - timedelta(days=365 * years_back)
            recent_data = df[df['date'] >= cutoff_date].copy()

            monthly_analysis = {}
            
            for month in range(1, 13):
                month_data = recent_data[recent_data['month'] == month]
                
                if len(month_data) == 0:
                    monthly_analysis[str(month)] = None
                    continue

                returns = month_data['daily_return'].values
                
                # Calculate metrics
                avg_return = np.mean(returns)
                volatility = np.std(returns)
                positive_returns = returns[returns > 0]
                success_rate = len(positive_returns) / len(returns) if len(returns) > 0 else 0
                
                # Statistical significance
                t_stat, p_value = stats.ttest_1samp(returns, 0)
                is_significant = p_value < 0.05
                
                # Confidence interval
                confidence_interval = stats.t.interval(
                    0.95, len(returns)-1, loc=avg_return, scale=stats.sem(returns)
                ) if len(returns) > 1 else (0, 0)

                monthly_analysis[str(month)] = {
                    'average_return': float(avg_return),
                    'volatility': float(volatility),
                    'success_rate': float(success_rate),
                    'total_days': len(returns),
                    'positive_days': len(positive_returns),
                    'best_return': float(np.max(returns)) if len(returns) > 0 else 0,
                    'worst_return': float(np.min(returns)) if len(returns) > 0 else 0,
                    'is_significant': is_significant,
                    'p_value': float(p_value),
                    'confidence_interval': [float(ci) for ci in confidence_interval],
                    'returns_sample': returns.tolist()[:100]  # Limit sample size
                }

            return monthly_analysis
        except Exception as e:
            logger.error(f"Error analyzing monthly patterns: {e}")
            raise

    def _predict_next_month(
        self, 
        monthly_analysis: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Predict performance for the next month"""
        try:
            current_month = datetime.now().month
            next_month = current_month + 1 if current_month < 12 else 1
            
            month_data = monthly_analysis.get(str(next_month))
            
            if not month_data:
                return {
                    'month': next_month,
                    'expected_return': 0,
                    'confidence': 0,
                    'risk_level': 'UNKNOWN',
                    'recommendation': 'HOLD'
                }

            expected_return = month_data['average_return']
            confidence = min(0.95, month_data['success_rate'] * 
                           (1 - month_data['p_value']) if month_data['is_significant'] else 0.3)
            
            # Determine risk level
            volatility = month_data['volatility']
            if volatility < 0.02:
                risk_level = 'LOW'
            elif volatility < 0.05:
                risk_level = 'MEDIUM'
            elif volatility < 0.1:
                risk_level = 'HIGH'
            else:
                risk_level = 'VERY_HIGH'
            
            # Generate recommendation
            if expected_return > 0.02 and confidence > 0.6:
                recommendation = 'BUY'
            elif expected_return > 0 and confidence > 0.4:
                recommendation = 'HOLD'
            elif expected_return < -0.02 and confidence > 0.6:
                recommendation = 'SELL'
            else:
                recommendation = 'HOLD'

            return {
                'month': next_month,
                'expected_return': expected_return,
                'confidence': confidence,
                'risk_level': risk_level,
                'recommendation': recommendation,
                'historical_success_rate': month_data['success_rate'],
                'volatility': volatility
            }
        except Exception as e:
            logger.error(f"Error predicting next month: {e}")
            raise

    def _generate_trading_strategies(
        self, 
        monthly_analysis: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate trading strategies based on seasonal patterns"""
        try:
            strategies = []
            
            # Find best performing months
            valid_months = {k: v for k, v in monthly_analysis.items() if v is not None}
            
            if not valid_months:
                return strategies

            # Strategy 1: Best months to buy
            best_months = sorted(
                valid_months.items(),
                key=lambda x: x[1]['average_return'],
                reverse=True
            )[:3]
            
            for month_str, data in best_months:
                month = int(month_str)
                if data['success_rate'] > 0.6 and data['average_return'] > 0.01:
                    strategies.append({
                        'type': 'SEASONAL_BUY',
                        'month': month,
                        'description': f'Strong historical performance in {self._get_month_name(month)}',
                        'confidence': data['success_rate'],
                        'expected_return': data['average_return'],
                        'action': 'Consider accumulating positions in the previous month',
                        'risk_level': 'MEDIUM' if data['volatility'] < 0.05 else 'HIGH'
                    })

            # Strategy 2: Worst months to avoid
            worst_months = sorted(
                valid_months.items(),
                key=lambda x: x[1]['average_return']
            )[:2]
            
            for month_str, data in worst_months:
                month = int(month_str)
                if data['success_rate'] < 0.4 and data['average_return'] < 0:
                    strategies.append({
                        'type': 'SEASONAL_CAUTION',
                        'month': month,
                        'description': f'Typically weak performance in {self._get_month_name(month)}',
                        'confidence': 1 - data['success_rate'],
                        'risk': data['volatility'],
                        'action': 'Reduce exposure or implement hedging strategies',
                        'recommendation': 'REDUCE'
                    })

            # Strategy 3: High conviction months
            high_conviction_months = [
                (m, d) for m, d in valid_months.items()
                if d['is_significant'] and d['success_rate'] > 0.7 and abs(d['average_return']) > 0.02
            ]
            
            for month_str, data in high_conviction_months:
                month = int(month_str)
                strategy_type = 'SEASONAL_STRONG_BUY' if data['average_return'] > 0 else 'SEASONAL_STRONG_SELL'
                
                strategies.append({
                    'type': strategy_type,
                    'month': month,
                    'description': f'Statistically significant pattern in {self._get_month_name(month)}',
                    'confidence': data['success_rate'] * (1 - data['p_value']),
                    'expected_return': data['average_return'],
                    'action': 'Consider significant position adjustment',
                    'risk_level': 'LOW' if data['volatility'] < 0.03 else 'MEDIUM'
                })

            return sorted(strategies, key=lambda x: x['confidence'], reverse=True)
        except Exception as e:
            logger.error(f"Error generating trading strategies: {e}")
            raise

    def _calculate_confidence(
        self, 
        monthly_analysis: Dict[str, Dict[str, Any]]
    ) -> float:
        """Calculate overall confidence in seasonal patterns"""
        try:
            valid_months = [data for data in monthly_analysis.values() if data is not None]
            
            if not valid_months:
                return 0.0

            # Factors affecting confidence
            success_rates = [data['success_rate'] for data in valid_months]
            significances = [1 - data['p_value'] for data in valid_months if data['is_significant']]
            data_points = [data['total_days'] for data in valid_months]

            avg_success_rate = np.mean(success_rates) if success_rates else 0
            avg_significance = np.mean(significances) if significances else 0
            avg_data_points = np.mean(data_points) if data_points else 0

            # Normalize data points factor (more data = higher confidence)
            data_points_factor = min(1.0, avg_data_points / 50)  # Normalize to 50 data points

            confidence = (avg_success_rate * 0.4 + 
                         avg_significance * 0.4 + 
                         data_points_factor * 0.2)

            return float(confidence)
        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return 0.5

    def _get_month_name(self, month: int) -> str:
        """Get month name from number"""
        month_names = [
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ]
        return month_names[month - 1] if 1 <= month <= 12 else 'Unknown'

    async def analyze_multiple_years(
        self, 
        df: pd.DataFrame, 
        min_years: int = 3
    ) -> Dict[str, Any]:
        """Analyze seasonal patterns across multiple years"""
        try:
            if not pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = pd.to_datetime(df['date'])

            df = self._calculate_returns(df)
            
            yearly_analysis = {}
            current_year = datetime.now().year
            
            for year in range(current_year - min_years + 1, current_year + 1):
                year_data = df[df['year'] == year]
                if len(year_data) > 0:
                    yearly_analysis[str(year)] = self._analyze_monthly_patterns(
                        year_data, years_back=1
                    )

            return yearly_analysis
        except Exception as e:
            logger.error(f"Error in multi-year analysis: {e}")
            raise

    def calculate_seasonal_strength(
        self, 
        monthly_analysis: Dict[str, Dict[str, Any]]
    ) -> float:
        """Calculate the strength of seasonal patterns (0-1)"""
        try:
            valid_months = [data for data in monthly_analysis.values() if data is not None]
            
            if not valid_months:
                return 0.0

            # Factors for seasonal strength
            return_variability = np.std([data['average_return'] for data in valid_months])
            success_consistency = 1 - np.std([data['success_rate'] for data in valid_months])
            significance_ratio = sum(1 for data in valid_months if data['is_significant']) / len(valid_months)

            # Normalize factors
            normalized_variability = min(1.0, return_variability / 0.05)  # 5% as reference
            strength = (normalized_variability * 0.4 + 
                       success_consistency * 0.3 + 
                       significance_ratio * 0.3)

            return float(strength)
        except Exception as e:
            logger.error(f"Error calculating seasonal strength: {e}")
            return 0.0