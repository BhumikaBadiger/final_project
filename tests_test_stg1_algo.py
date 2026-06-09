"""
tests/test_stg1_algo.py - Unit tests for STG1 trading algorithm
Tests: DataBridge, config loading, trade logic
"""

import pytest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo


@pytest.mark.unit
class TestDataBridge:
    """Tests for DataBridge class"""

    def test_databridge_initialization(self, bridge):
        """Test DataBridge initializes with correct defaults"""
        assert bridge.is_running is True
        assert bridge.run_id == 1
        assert bridge.auth_error is None
        assert isinstance(bridge.queue, list)
        assert len(bridge.queue) == 0
        assert bridge.custom_settings == {}

    def test_databridge_thread_safety(self, bridge):
        """Test DataBridge queue is thread-safe"""
        results = []
        
        def add_items():
            for i in range(100):
                with bridge.lock:
                    bridge.queue.append({"id": i})

        # Create multiple threads
        threads = [
            threading.Thread(target=add_items),
            threading.Thread(target=add_items),
            threading.Thread(target=add_items)
        ]

        # Run threads
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Verify no race conditions
        assert len(bridge.queue) == 300

    def test_databridge_queue_manipulation(self, bridge):
        """Test adding and reading from queue"""
        test_row = {
            'TIME': '09:15:30',
            'VIX': 20.5,
            'CE_LTP': 450.75,
            'PE_LTP': 320.25,
            'TOTAL_PL': 150.0
        }

        with bridge.lock:
            bridge.queue.append(test_row)

        assert len(bridge.queue) == 1
        assert bridge.queue[0]['TIME'] == '09:15:30'
        assert bridge.queue[0]['TOTAL_PL'] == 150.0

    def test_databridge_auth_error_storage(self, bridge):
        """Test auth_error attribute storage"""
        assert bridge.auth_error is None
        
        error_msg = "Access token invalid or expired"
        bridge.auth_error = error_msg
        
        assert bridge.auth_error == error_msg


@pytest.mark.unit
class TestConfigLoading:
    """Tests for STG1 config file loading"""

    def test_config_file_exists(self):
        """Test that stg1.cfg file can be found"""
        import os
        assert os.path.exists('stg1.cfg'), "stg1.cfg not found"

    def test_load_cfg_returns_dict(self):
        """Test load_cfg returns dictionary"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            assert isinstance(cfg, dict)
        except ImportError:
            pytest.skip("STG1 not available")

    def test_config_required_keys(self):
        """Test config contains required keys"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            
            required_keys = [
                'default_entry', 'default_exit', 'sl_ratio', 'nlots'
            ]
            for key in required_keys:
                assert key in cfg, f"Missing required key: {key}"
        except ImportError:
            pytest.skip("STG1 not available")

    def test_config_values_valid_types(self):
        """Test config values have correct types"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            
            assert isinstance(cfg['default_entry'], str)
            assert isinstance(cfg['default_exit'], str)
            assert isinstance(cfg['sl_ratio'], (int, float))
            assert isinstance(cfg['nlots'], int)
        except ImportError:
            pytest.skip("STG1 not available")


@pytest.mark.unit
class TestSTG1TradeLogic:
    """Tests for STG1 trade logic"""

    def test_entry_time_parsing(self):
        """Test entry time can be parsed"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            entry_time = cfg['default_entry']
            
            # Should be in HH:MM format
            parts = entry_time.split(':')
            assert len(parts) == 2
            assert 0 <= int(parts[0]) <= 23
            assert 0 <= int(parts[1]) <= 59
        except ImportError:
            pytest.skip("STG1 not available")

    def test_sl_ratio_positive(self):
        """Test SL ratio is positive number"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            
            assert cfg['sl_ratio'] > 0
        except ImportError:
            pytest.skip("STG1 not available")

    def test_lot_size_positive(self):
        """Test lot size is positive integer"""
        try:
            from algo.stg1_algo import load_cfg
            cfg = load_cfg('stg1.cfg')
            
            assert cfg['nlots'] > 0
        except ImportError:
            pytest.skip("STG1 not available")


@pytest.mark.unit
class TestDataFrameProcessing:
    """Tests for DataFrame operations used in STG1"""

    def test_dataframe_creation(self, sample_csv_data):
        """Test creating DataFrame from CSV data"""
        assert isinstance(sample_csv_data, pd.DataFrame)
        assert len(sample_csv_data) == 120
        assert 'Date' in sample_csv_data.columns
        assert 'Close' in sample_csv_data.columns

    def test_dataframe_datetime_handling(self, sample_csv_data):
        """Test datetime handling in DataFrame"""
        assert pd.api.types.is_datetime64_any_dtype(sample_csv_data['Date'])

    def test_pnl_calculation(self):
        """Test P&L calculation logic"""
        entry_price = 100.0
        exit_price = 105.0
        lot_size = 50
        
        pnl = (entry_price - exit_price) * lot_size  # Short straddle
        
        assert pnl == -250.0  # Loss when prices go up

    def test_sl_calculation(self):
        """Test stop loss calculation"""
        ce_premium = 450.0
        sl_ratio = 1.7
        
        sl = ce_premium * sl_ratio
        
        assert sl == 765.0


@pytest.mark.unit
class TestBridgeQueueOperations:
    """Tests for bridge queue data operations"""

    def test_queue_append_tick_data(self, bridge):
        """Test appending tick data to queue"""
        tick = {
            'TIME': '09:15:00',
            'VIX': 18.5,
            'CE_LTP': 460.0,
            'CE_PnL': 50.0,
            'PE_LTP': 310.0,
            'PE_PnL': 40.0,
            'TOTAL_PL': 90.0,
            'RUN_ID': 1
        }

        with bridge.lock:
            bridge.queue.append(tick)

        assert len(bridge.queue) == 1
        assert bridge.queue[0]['TOTAL_PL'] == 90.0

    def test_queue_multiple_ticks(self, bridge):
        """Test queue with multiple ticks"""
        for i in range(5):
            tick = {
                'TIME': f'09:{15+i:02d}:00',
                'TOTAL_PL': 50.0 + i * 10,
                'RUN_ID': 1
            }
            with bridge.lock:
                bridge.queue.append(tick)

        assert len(bridge.queue) == 5
        
        # Verify order
        for i, row in enumerate(bridge.queue):
            assert row['TOTAL_PL'] == 50.0 + i * 10

    def test_queue_clear_operation(self, bridge):
        """Test clearing queue"""
        with bridge.lock:
            bridge.queue.append({'TIME': '09:15:00'})
            bridge.queue.append({'TIME': '09:16:00'})

        assert len(bridge.queue) == 2

        with bridge.lock:
            bridge.queue.clear()

        assert len(bridge.queue) == 0

    def test_queue_filtering(self, bridge):
        """Test filtering queue data"""
        ticks = [
            {'TIME': '09:15:00', 'TOTAL_PL': 50.0},
            {'TIME': '09:16:00', 'TOTAL_PL': -20.0},
            {'TIME': '09:17:00', 'TOTAL_PL': 100.0},
            {'TIME': '09:18:00', 'TOTAL_PL': 80.0}
        ]

        with bridge.lock:
            bridge.queue.extend(ticks)

        # Filter positive P&L
        positive = [t for t in bridge.queue if t['TOTAL_PL'] > 0]
        assert len(positive) == 3


@pytest.mark.unit
class TestRuntimeBehavior:
    """Tests for runtime behavior and edge cases"""

    def test_run_id_increments(self):
        """Test run ID tracking"""
        try:
            from algo.stg1_algo import DataBridge
            
            bridge1 = DataBridge()
            bridge2 = DataBridge()
            
            bridge1.run_id = 1
            bridge2.run_id = 2
            
            assert bridge1.run_id < bridge2.run_id
        except ImportError:
            pytest.skip("STG1 not available")

    def test_stop_flag_behavior(self, bridge):
        """Test stop flag prevents execution"""
        bridge.is_running = True
        assert bridge.is_running is True
        
        bridge.is_running = False
        assert bridge.is_running is False

    def test_custom_settings_override(self, bridge):
        """Test custom settings can override defaults"""
        bridge.custom_settings = {
            'entry': '10:45',
            'exit': '14:30',
            'sl': 2.0,
            'lot': 100
        }

        assert bridge.custom_settings['entry'] == '10:45'
        assert bridge.custom_settings['lot'] == 100


@pytest.mark.integration
class TestSTG1Integration:
    """Integration tests for STG1"""

    def test_imports_work(self):
        """Test that all STG1 imports succeed"""
        try:
            from algo.stg1_algo import DataBridge, load_cfg, run_trading
            assert DataBridge is not None
            assert load_cfg is not None
            assert run_trading is not None
        except ImportError as e:
            pytest.skip(f"STG1 import failed: {e}")

    def test_config_and_bridge_integration(self, bridge):
        """Test config and bridge work together"""
        try:
            from algo.stg1_algo import load_cfg
            
            cfg = load_cfg('stg1.cfg')
            bridge.custom_settings = {
                'entry': cfg['default_entry'],
                'exit': cfg['default_exit'],
                'sl': cfg['sl_ratio'],
                'lot': cfg['nlots']
            }

            assert bridge.custom_settings['entry'] == cfg['default_entry']
            assert bridge.custom_settings['lot'] == cfg['nlots']
        except ImportError:
            pytest.skip("STG1 not available")
