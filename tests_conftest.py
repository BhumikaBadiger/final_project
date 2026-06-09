"""
tests/conftest.py - Pytest configuration and shared fixtures
Provides common fixtures for all test files
"""

import pytest
import sys
import os
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
from unittest.mock import Mock, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ════════════════════════════════════════════════════════════════════════════════
#  FIXTURES
# ════════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def tz():
    """Timezone fixture"""
    return ZoneInfo("Asia/Kolkata")


@pytest.fixture
def test_config():
    """Test configuration"""
    return {
        'aws_region': 'us-east-1',
        'environment': 'test',
        'api_url': 'http://localhost:5000',
        'kite_api_key': 'test_key_12345',
        'kite_access_token': 'test_token_67890'
    }


@pytest.fixture
def sample_csv_data():
    """Sample CSV data for testing"""
    dates = pd.date_range('2026-03-10 09:15', periods=120, freq='1min')
    df = pd.DataFrame({
        'Date': dates,
        'Open': [100 + i * 0.1 for i in range(120)],
        'High': [101 + i * 0.1 for i in range(120)],
        'Low': [99 + i * 0.1 for i in range(120)],
        'Close': [100.5 + i * 0.1 for i in range(120)],
        'Volume': [1000] * 120
    })
    return df


@pytest.fixture
def sample_ce_csv(tmp_path, sample_csv_data):
    """Sample CE CSV file"""
    csv_file = tmp_path / "CE_TEST.csv"
    sample_csv_data.to_csv(csv_file, index=False)
    return csv_file


@pytest.fixture
def sample_pe_csv(tmp_path, sample_csv_data):
    """Sample PE CSV file"""
    csv_file = tmp_path / "PE_TEST.csv"
    sample_csv_data.to_csv(csv_file, index=False)
    return csv_file


@pytest.fixture
def mock_kite():
    """Mock Kite API client"""
    kite = MagicMock()
    
    # Mock profile
    kite.profile.return_value = {
        'user_id': 'AB1234',
        'user_name': 'Test User',
        'email': 'test@example.com',
        'broker': 'Zerodha'
    }
    
    # Mock LTP
    kite.ltp.return_value = {
        'NSE:NIFTY50': {'last_price': 23950.50},
        'NFO:NIFTY23MAR23950CE': {'last_price': 450.75},
        'NFO:NIFTY23MAR23950PE': {'last_price': 320.25}
    }
    
    # Mock instruments
    kite.instruments.return_value = [
        {
            'instrument_token': 256265985,
            'exchange_token': 1922,
            'tradingsymbol': 'NIFTY 50',
            'name': 'NIFTY',
            'segment': 'NSE',
            'instrument_type': 'INDEX'
        }
    ]
    
    # Mock historical data
    kite.historical_data.return_value = [
        {
            'date': datetime(2026, 3, 10, 9, 15, tzinfo=ZoneInfo("Asia/Kolkata")),
            'open': 100.0,
            'high': 101.0,
            'low': 99.0,
            'close': 100.5,
            'volume': 1000
        },
        {
            'date': datetime(2026, 3, 10, 9, 16, tzinfo=ZoneInfo("Asia/Kolkata")),
            'open': 100.5,
            'high': 101.5,
            'low': 99.5,
            'close': 100.75,
            'volume': 1100
        }
    ]
    
    return kite


@pytest.fixture
def bridge():
    """DataBridge fixture"""
    try:
        from algo.stg1_algo import DataBridge
        bridge = DataBridge()
        bridge.run_id = 1
        bridge.is_running = True
        bridge.auth_error = None
        return bridge
    except ImportError:
        pytest.skip("STG1 not available")


@pytest.fixture
def bridge_stg2():
    """STG2 DataBridge fixture"""
    try:
        from algo.stg2_algo import DataBridge
        bridge = DataBridge()
        bridge.run_id = 1
        bridge.is_running = True
        return bridge
    except ImportError:
        pytest.skip("STG2 not available")


@pytest.fixture
def flask_app():
    """Flask test app"""
    try:
        from api.algo_service import app
        app.config['TESTING'] = True
        return app
    except ImportError:
        pytest.skip("API not available")


@pytest.fixture
def flask_client(flask_app):
    """Flask test client"""
    return flask_app.test_client()


# ════════════════════════════════════════════════════════════════════════════════
#  PYTEST OPTIONS
# ════════════════════════════════════════════════════════════════════════════════

def pytest_configure(config):
    """Configure pytest"""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow"
    )
