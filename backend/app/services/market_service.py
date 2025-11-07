from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime, timedelta

from app.models.stock import Stock, MarketIndex
from app.models.strategy import StrategySignal

logger = logging.getLogger(__name__)

class MarketService:
    def __init__(self, db: Session):
        self.db = db

    def get_market_overview(self) -> Dict[str, Any]:
        """Get comprehensive market overview"""
        try:
            # Get basic market stats
            total_stocks = self.db.query(Stock).filter(Stock.is_active == True).count()
            
            # Calculate advancers vs decliners
            advancers = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent > 0
            ).count()
            
            decliners = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent < 0
            ).count()
            
            unchanged = total_stocks - advancers - decliners

            # Calculate average performance
            avg_change_result = self.db.query(func.avg(Stock.change_percent)).filter(
                Stock.is_active == True,
                Stock.change_percent.isnot(None)
            ).scalar()
            avg_change = avg_change_result or 0

            # Calculate total volume
            total_volume_result = self.db.query(func.sum(Stock.volume)).filter(
                Stock.is_active == True
            ).scalar()
            total_volume = total_volume_result or 0

            # Calculate total market cap
            total_market_cap_result = self.db.query(func.sum(Stock.market_cap)).filter(
                Stock.is_active == True,
                Stock.market_cap.isnot(None)
            ).scalar()
            total_market_cap = total_market_cap_result or 0

            # Get sector performance
            sector_performance = self._get_sector_performance()

            # Get market sentiment
            sentiment = self._calculate_market_sentiment()

            return {
                'total_stocks': total_stocks,
                'advancers': advancers,
                'decliners': decliners,
                'unchanged': unchanged,
                'advancers_ratio': advancers / total_stocks if total_stocks > 0 else 0,
                'average_change': avg_change,
                'total_volume': total_volume,
                'total_market_cap': total_market_cap,
                'sector_performance': sector_performance,
                'market_sentiment': sentiment,
                'timestamp': datetime.now()
            }
        except Exception as e:
            logger.error(f"Error generating market overview: {e}")
            raise

    def get_market_indices(self) -> List[MarketIndex]:
        """Get all market indices"""
        try:
            indices = self.db.query(MarketIndex).order_by(asc(MarketIndex.symbol)).all()
            return indices
        except Exception as e:
            logger.error(f"Error fetching market indices: {e}")
            raise

    def get_top_performers(
        self, 
        period: str = "1d", 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get top performing stocks"""
        try:
            # For now, using current change_percent
            # In production, you'd calculate based on the specified period
            performers = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent.isnot(None)
            ).order_by(desc(Stock.change_percent)).limit(limit).all()

            return [
                {
                    'symbol': stock.symbol,
                    'name': stock.name,
                    'current_price': stock.current_price,
                    'change': stock.change,
                    'change_percent': stock.change_percent,
                    'volume': stock.volume,
                    'sector': stock.sector
                }
                for stock in performers
            ]
        except Exception as e:
            logger.error(f"Error fetching top performers: {e}")
            raise

    def get_sector_performance(self) -> List[Dict[str, Any]]:
        """Get performance breakdown by sector"""
        try:
            from app.services.stock_service import StockService
            
            stock_service = StockService(self.db)
            sectors = self.db.query(Stock.sector).filter(
                Stock.sector.isnot(None),
                Stock.is_active == True
            ).distinct().all()
            
            sector_performance = []
            
            for (sector,) in sectors:
                performance = stock_service.calculate_sector_performance(sector)
                if performance:
                    sector_performance.append(performance)
            
            # Sort by average change
            sector_performance.sort(key=lambda x: x['average_change'], reverse=True)
            
            return sector_performance
        except Exception as e:
            logger.error(f"Error calculating sector performance: {e}")
            raise

    def get_market_cap_distribution(self) -> Dict[str, Any]:
        """Get market cap distribution across stocks"""
        try:
            # Define market cap categories
            categories = {
                'mega': 10000,  # $10B+
                'large': 2000,   # $2B - $10B
                'mid': 500,      # $500M - $2B
                'small': 50,     # $50M - $500M
                'micro': 0       # < $50M
            }

            distribution = {category: 0 for category in categories}
            total_market_cap = 0

            stocks = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.market_cap.isnot(None)
            ).all()

            for stock in stocks:
                market_cap = stock.market_cap or 0
                total_market_cap += market_cap

                # Categorize
                if market_cap >= categories['mega']:
                    distribution['mega'] += market_cap
                elif market_cap >= categories['large']:
                    distribution['large'] += market_cap
                elif market_cap >= categories['mid']:
                    distribution['mid'] += market_cap
                elif market_cap >= categories['small']:
                    distribution['small'] += market_cap
                else:
                    distribution['micro'] += market_cap

            # Convert to percentages
            if total_market_cap > 0:
                distribution = {
                    category: (value / total_market_cap) * 100
                    for category, value in distribution.items()
                }

            return {
                'distribution': distribution,
                'total_market_cap': total_market_cap,
                'average_market_cap': total_market_cap / len(stocks) if stocks else 0
            }
        except Exception as e:
            logger.error(f"Error calculating market cap distribution: {e}")
            raise

    def get_volume_analysis(self) -> Dict[str, Any]:
        """Analyze trading volume patterns"""
        try:
            # Get volume statistics
            total_volume = self.db.query(func.sum(Stock.volume)).filter(
                Stock.is_active == True
            ).scalar() or 0

            avg_volume = self.db.query(func.avg(Stock.volume)).filter(
                Stock.is_active == True
            ).scalar() or 0

            # Get most active stocks
            most_active = self.db.query(Stock).filter(
                Stock.is_active == True
            ).order_by(desc(Stock.volume)).limit(10).all()

            # Calculate volume trend (simplified)
            # In production, you'd compare with historical averages
            volume_trend = "stable"  # This would be calculated

            return {
                'total_volume': total_volume,
                'average_volume': avg_volume,
                'volume_trend': volume_trend,
                'most_active_stocks': [
                    {
                        'symbol': stock.symbol,
                        'name': stock.name,
                        'volume': stock.volume,
                        'price': stock.current_price,
                        'change_percent': stock.change_percent
                    }
                    for stock in most_active
                ]
            }
        except Exception as e:
            logger.error(f"Error analyzing volume: {e}")
            raise

    def get_advancers_decliners(self) -> Dict[str, Any]:
        """Get detailed advancers vs decliners analysis"""
        try:
            total_stocks = self.db.query(Stock).filter(Stock.is_active == True).count()
            
            advancers = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent > 0
            ).all()
            
            decliners = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent < 0
            ).all()

            # Calculate strength metrics
            avg_advancer_gain = (
                sum(stock.change_percent for stock in advancers) / len(advancers)
            ) if advancers else 0

            avg_decliner_loss = (
                sum(abs(stock.change_percent) for stock in decliners) / len(decliners)
            ) if decliners else 0

            # Find strongest advancers and decliners
            strong_advancers = sorted(
                advancers, 
                key=lambda x: x.change_percent, 
                reverse=True
            )[:5]

            strong_decliners = sorted(
                decliners, 
                key=lambda x: x.change_percent
            )[:5]

            return {
                'summary': {
                    'total_stocks': total_stocks,
                    'advancers': len(advancers),
                    'decliners': len(decliners),
                    'unchanged': total_stocks - len(advancers) - len(decliners),
                    'advancers_ratio': len(advancers) / total_stocks if total_stocks > 0 else 0
                },
                'strength_metrics': {
                    'average_advancer_gain': avg_advancer_gain,
                    'average_decliner_loss': avg_decliner_loss,
                    'market_strength': avg_advancer_gain - avg_decliner_loss
                },
                'strongest_advancers': [
                    {
                        'symbol': stock.symbol,
                        'name': stock.name,
                        'gain': stock.change_percent,
                        'price': stock.current_price
                    }
                    for stock in strong_advancers
                ],
                'strongest_decliners': [
                    {
                        'symbol': stock.symbol,
                        'name': stock.name,
                        'loss': stock.change_percent,
                        'price': stock.current_price
                    }
                    for stock in strong_decliners
                ]
            }
        except Exception as e:
            logger.error(f"Error analyzing advancers/decliners: {e}")
            raise

    def get_market_volatility(self) -> Dict[str, Any]:
        """Calculate market volatility indicators"""
        try:
            # Get all stock changes
            stocks = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent.isnot(None)
            ).all()

            if not stocks:
                return {'volatility': 0, 'trend': 'stable'}

            changes = [stock.change_percent for stock in stocks]
            
            # Calculate volatility (standard deviation of changes)
            volatility = (sum((x - sum(changes)/len(changes)) ** 2 for x in changes) / len(changes)) ** 0.5

            # Determine volatility level
            if volatility < 1.0:
                level = 'low'
            elif volatility < 3.0:
                level = 'medium'
            else:
                level = 'high'

            # Calculate VIX-like indicator (simplified)
            vix_similar = volatility * 10  # Scale to VIX-like range

            return {
                'volatility': volatility,
                'level': level,
                'vix_similar': vix_similar,
                'interpretation': self._get_volatility_interpretation(level),
                'most_volatile_stocks': self._get_most_volatile_stocks(5)
            }
        except Exception as e:
            logger.error(f"Error calculating market volatility: {e}")
            raise

    def _get_sector_performance(self) -> List[Dict[str, Any]]:
        """Get detailed sector performance"""
        try:
            from app.services.stock_service import StockService
            
            stock_service = StockService(self.db)
            sectors = self.db.query(Stock.sector).filter(
                Stock.sector.isnot(None),
                Stock.is_active == True
            ).distinct().all()
            
            sector_data = []
            
            for (sector,) in sectors:
                performance = stock_service.calculate_sector_performance(sector)
                if performance:
                    # Get top stock in sector
                    top_stock = self.db.query(Stock).filter(
                        Stock.sector == sector,
                        Stock.is_active == True
                    ).order_by(desc(Stock.change_percent)).first()
                    
                    performance['top_stock'] = {
                        'symbol': top_stock.symbol,
                        'name': top_stock.name,
                        'change_percent': top_stock.change_percent
                    } if top_stock else None
                    
                    sector_data.append(performance)
            
            return sorted(sector_data, key=lambda x: x['average_change'], reverse=True)
        except Exception as e:
            logger.error(f"Error getting sector performance: {e}")
            return []

    def _calculate_market_sentiment(self) -> Dict[str, Any]:
        """Calculate market sentiment score"""
        try:
            from app.services.analysis_service import AnalysisService
            
            analysis_service = AnalysisService()
            sentiment_data = analysis_service.get_market_sentiment(self.db)
            
            # Add additional sentiment indicators
            total_stocks = self.db.query(Stock).filter(Stock.is_active == True).count()
            
            # Calculate breadth (advancers vs decliners)
            advancers = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.change_percent > 0
            ).count()
            
            breadth = (advancers / total_stocks) * 100 if total_stocks > 0 else 50

            # Volume sentiment (more volume on up days is positive)
            up_volume = self.db.query(func.sum(Stock.volume)).filter(
                Stock.is_active == True,
                Stock.change_percent > 0
            ).scalar() or 0
            
            down_volume = self.db.query(func.sum(Stock.volume)).filter(
                Stock.is_active == True,
                Stock.change_percent < 0
            ).scalar() or 0
            
            volume_sentiment = (up_volume - down_volume) / (up_volume + down_volume) if (up_volume + down_volume) > 0 else 0

            # Combine sentiment indicators
            sentiment_score = (
                sentiment_data.get('score', 0.5) * 0.4 +
                (breadth / 100) * 0.3 +
                (volume_sentiment + 1) / 2 * 0.3
            )

            if sentiment_score > 0.6:
                sentiment = "BULLISH"
            elif sentiment_score < 0.4:
                sentiment = "BEARISH"
            else:
                sentiment = "NEUTRAL"

            return {
                'sentiment': sentiment,
                'score': sentiment_score,
                'breadth': breadth,
                'volume_sentiment': volume_sentiment,
                'timestamp': datetime.now()
            }
        except Exception as e:
            logger.error(f"Error calculating market sentiment: {e}")
            return {'sentiment': 'NEUTRAL', 'score': 0.5}

    def _get_volatility_interpretation(self, level: str) -> str:
        """Get interpretation of volatility level"""
        interpretations = {
            'low': 'Market is calm with stable price movements',
            'medium': 'Normal market fluctuations expected',
            'high': 'High volatility indicates significant price swings and potential trading opportunities'
        }
        return interpretations.get(level, 'Volatility level unknown')

    def _get_most_volatile_stocks(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get most volatile stocks based on beta or recent changes"""
        try:
            # Using beta as volatility indicator
            volatile_stocks = self.db.query(Stock).filter(
                Stock.is_active == True,
                Stock.beta.isnot(None)
            ).order_by(desc(func.abs(Stock.beta - 1))).limit(limit).all()

            return [
                {
                    'symbol': stock.symbol,
                    'name': stock.name,
                    'beta': stock.beta,
                    'current_price': stock.current_price,
                    'change_percent': stock.change_percent
                }
                for stock in volatile_stocks
            ]
        except Exception as e:
            logger.error(f"Error getting volatile stocks: {e}")
            return []