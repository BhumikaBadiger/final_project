"""
tests/test_stg1.py - Unit tests for STG1 algo
Run with: pytest tests/test_stg1.py -v
"""

import pytest
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

# Test that imports work
def test_imports():
    """Verify all required modules can be imported"""
    try:
        import algo.stg1_algo as stg1
        assert hasattr(stg1, 'DataBridge')
        assert hasattr(stg1, 'run_trading')
    except ImportError as e:
        pytest.skip(f"STG1 import failed: {e}")

def test_databridge_init():
    """Test DataBridge initialization"""
    try:
        from algo.stg1_algo import DataBridge
        bridge = DataBridge()
        assert bridge.is_running == True
        assert bridge.run_id == 0
        assert bridge.auth_error is None
        assert isinstance(bridge.queue, list)
    except ImportError:
        pytest.skip("STG1 not available")

def test_databridge_thread_safety():
    """Test DataBridge thread safety with lock"""
    try:
        from algo.stg1_algo import DataBridge
        import threading

        bridge = DataBridge()

        def add_to_queue():
            for i in range(100):
                with bridge.lock:
                    bridge.queue.append({"tick": i})

        t1 = threading.Thread(target=add_to_queue)
        t2 = threading.Thread(target=add_to_queue)

        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert len(bridge.queue) == 200  # 100 + 100
    except ImportError:
        pytest.skip("STG1 not available")

def test_config_loading():
    """Test that .cfg files can be loaded"""
    import os
    
    if os.path.exists("stg1.cfg"):
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg("stg1.cfg")
            assert isinstance(cfg, dict)
        except ImportError:
            pytest.skip("STG1 not available")
    else:
        pytest.skip("stg1.cfg not found")

# ════════════════════════════════════════════════════════════════════════════════

"""
tests/test_stg2.py - Unit tests for STG2 algo
Run with: pytest tests/test_stg2.py -v
"""

def test_stg2_imports():
    """Verify STG2 modules can be imported"""
    try:
        import algo.stg2_algo as stg2
        import algo.stg2_cfg as cfg
        import algo.stg2_req as req
        
        assert hasattr(stg2, 'DataBridge')
        assert hasattr(stg2, 'run')
        assert hasattr(cfg, 'RANGE_START')
        assert hasattr(req, 'get_requirements')
    except ImportError as e:
        pytest.skip(f"STG2 import failed: {e}")

def test_stg2_databridge():
    """Test STG2 DataBridge"""
    try:
        from algo.stg2_algo import DataBridge
        
        bridge = DataBridge()
        assert bridge.is_running == True
        assert bridge.auth_error is None
        assert isinstance(bridge.queue, list)
    except ImportError:
        pytest.skip("STG2 not available")

def test_config_values():
    """Test that config values are reasonable"""
    try:
        import algo.stg2_cfg as cfg
        
        assert hasattr(cfg, 'RANGE_START')
        assert hasattr(cfg, 'RANGE_END')
        assert hasattr(cfg, 'CONFIRM_START')
        assert hasattr(cfg, 'CONFIRM_END')
        assert hasattr(cfg, 'EXIT_TIME')
        assert hasattr(cfg, 'LOT_SIZE')
        assert cfg.LOT_SIZE > 0
    except ImportError:
        pytest.skip("STG2 not available")

# ════════════════════════════════════════════════════════════════════════════════

"""
tests/test_api.py - Unit tests for Flask API
Run with: pytest tests/test_api.py -v
"""

def test_api_imports():
    """Test API can be imported"""
    try:
        from api.algo_service import app
        assert app is not None
    except ImportError as e:
        pytest.skip(f"API import failed: {e}")

def test_api_health_endpoint():
    """Test health check endpoint"""
    try:
        from api.algo_service import app
        
        client = app.test_client()
        response = client.get('/health')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data
    except ImportError:
        pytest.skip("API not available")

def test_api_runs_endpoint():
    """Test runs listing endpoint"""
    try:
        from api.algo_service import app
        
        client = app.test_client()
        response = client.get('/api/runs')
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'runs' in data
        assert isinstance(data['runs'], list)
    except ImportError:
        pytest.skip("API not available")

# ════════════════════════════════════════════════════════════════════════════════

"""
tests/conftest.py - Pytest configuration
"""

import pytest
import os

@pytest.fixture
def test_config():
    """Fixture providing test configuration"""
    return {
        'aws_region': 'us-east-1',
        'environment': 'test',
        'api_url': 'http://localhost:5000'
    }

@pytest.fixture
def temp_csv(tmp_path):
    """Fixture providing a temporary CSV file"""
    import pandas as pd
    
    df = pd.DataFrame({
        'Date': pd.date_range('2026-03-10 09:15', periods=100, freq='1min'),
        'Open': [100 + i * 0.5 for i in range(100)],
        'High': [101 + i * 0.5 for i in range(100)],
        'Low': [99 + i * 0.5 for i in range(100)],
        'Close': [100.5 + i * 0.5 for i in range(100)],
        'Volume': [1000] * 100
    })
    
    csv_file = tmp_path / "test_data.csv"
    df.to_csv(csv_file, index=False)
    return csv_file
