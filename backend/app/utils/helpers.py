import logging
import logging.config
import os
from datetime import datetime, timedelta
from typing import Optional
import hashlib
import json

def setup_logging():
    """Setup logging configuration"""
    # Ensure logs directory exists before configuring file handlers
    os.makedirs('logs', exist_ok=True)

    logging.config.dictConfig({
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            },
        },
        'handlers': {
            'default': {
                'level': 'INFO',
                'formatter': 'standard',
                'class': 'logging.StreamHandler',
            },
            'file': {
                'level': 'INFO',
                'formatter': 'standard',
                'class': 'logging.FileHandler',
                'filename': 'logs/app.log',
                'mode': 'a',
            },
        },
        'loggers': {
            '': {
                'handlers': ['default', 'file'],
                'level': 'INFO',
                'propagate': True
            }
        }
    })
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)

def calculate_change(current: float, previous: float) -> float:
    """Calculate percentage change between two values"""
    if previous == 0:
        return 0
    return ((current - previous) / previous) * 100

def generate_id() -> str:
    """Generate a unique ID"""
    return hashlib.md5(str(datetime.now()).encode()).hexdigest()

def safe_float(value, default=0.0) -> float:
    """Safely convert value to float"""
    try:
        return float(value) if value is not None else default
    except (ValueError, TypeError):
        return default

def safe_int(value, default=0) -> int:
    """Safely convert value to int"""
    try:
        return int(value) if value is not None else default
    except (ValueError, TypeError):
        return default

def format_currency(amount: float, currency: str = 'USD') -> str:
    """Format currency amount"""
    return f"{currency} {amount:,.2f}"

def format_percentage(value: float) -> str:
    """Format percentage value"""
    return f"{value:.2f}%"

def validate_symbol(symbol: str) -> bool:
    """Validate stock symbol"""
    if not symbol or len(symbol) > 10:
        return False
    return symbol.isalnum()

def get_date_range(days: int = 30):
    """Get date range for the last N days"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date

def serialize_model(model):
    """Serialize SQLAlchemy model to dict"""
    if hasattr(model, '__table__'):
        return {c.name: getattr(model, c.name) for c in model.__table__.columns}
    return model.__dict__