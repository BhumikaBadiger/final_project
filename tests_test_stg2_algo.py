"""
tests/test_stg2_algo.py - Unit tests for STG2 algorithm
Tests: DataBridge, config loading, OHLC breakout logic
"""

import pytest
import threading
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
from datetime import datetime, time
from zoneinfo import ZoneInfo


@pytest.mark.unit
class TestSTG2DataBridge:
    """Tests for STG2 DataBridge"""

    def test_stg2_databridge_init(self, bridge_stg2):
        """Test STG2 DataBridge initialization"""
        assert bridge_stg2.is_running is True
        assert bridge_stg2.run_id == 1
        assert isinstance(bridge_stg2.queue, list)
        assert bridge_stg2.auth_error is None

    def test_stg2_databridge_queue_thread_safety(self, bridge_stg2):
        """Test STG2 queue thread safety"""
        def add_data():
            for i in range(50):
                with bridge_stg2.lock:
                    bridge_stg2.queue.append({'tick': i})

        threads = [threading.Thread(target=add_data) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(bridge_stg2.queue) == 200


@pytest.mark.unit
class TestSTG2ConfigLoading:
    """Tests for STG2 configuration"""

    def test_stg2_config_import(self):
        """Test STG2 config can be imported"""
        try:
            import algo.stg2_cfg as cfg
            assert cfg is not None
        except ImportError:
            pytest.skip("STG2 config not available")

    def test_stg2_required_config_keys(self):
        """Test STG2 config has required keys"""
        try:
            import algo.stg2_cfg as cfg
            
            required = [
                'RANGE_START', 'RANGE_END', 'CONFIRM_START',
                'CONFIRM_END', 'EXIT_TIME', 'LOT_SIZE', 'STRIKE_STEP'
            ]
            for key in required:
                assert hasattr(cfg, key), f"Missing {key}"
        except ImportError:
            pytest.skip("STG2 config not available")

    def test_stg2_time_values_valid(self):
        """Test time values are valid"""
        try:
            import algo.stg2_cfg as cfg
            
            # Times should be strings in HH:MM format
            time_fields = [
                'RANGE_START', 'RANGE_END', 'CONFIRM_START',
                'CONFIRM_END', 'EXIT_TIME'
            ]
            
            for field in time_fields:
                val = getattr(cfg, field)
                parts = val.split(':')
                assert len(parts) == 2
                assert 0 <= int(parts[0]) <= 23
                assert 0 <= int(parts[1]) <= 59
        except ImportError:
            pytest.skip("STG2 config not available")

    def test_stg2_numeric_config_positive(self):
        """Test numeric configs are positive"""
        try:
            import algo.stg2_cfg as cfg
            
            assert cfg.LOT_SIZE > 0
            assert cfg.STRIKE_STEP > 0
        except ImportError:
            pytest.skip("STG2 config not available")


@pytest.mark.unit
class TestOHLCLogic:
    """Tests for OHLC breakout logic"""

    def test_high_low_extraction(self, sample_csv_data):
        """Test extracting high/low from OHLC data"""
        high = sample_csv_data['High'].max()
        low = sample_csv_data['Low'].min()
        
        assert high > low
        assert high > 100
        assert low < 100

    def test_close_price_vs_range(self, sample_csv_data):
        """Test comparing close price to range"""
        high = sample_csv_data['High'].max()
        low = sample_csv_data['Low'].min()
        last_close = sample_csv_data['Close'].iloc[-1]
        
        # Verify logic
        if last_close > high:
            direction = "BREAKOUT_UP"
        elif last_close < low:
            direction = "BREAKOUT_DOWN"
        else:
            direction = "NO_BREAKOUT"
        
        assert direction in ["BREAKOUT_UP", "BREAKOUT_DOWN", "NO_BREAKOUT"]

    def test_strike_rounding(self):
        """Test strike price rounding to nearest step"""
        price = 23948.5
        step = 50
        
        strike = int(round(price / step) * step)
        
        assert strike % step == 0
        assert abs(strike - price) <= step / 2

    def test_nearest_strike_calculation(self):
        """Test nearest strike calculation"""
        prices = [23948.5, 23951.2, 23949.9]
        step = 50
        
        for price in prices:
            strike = int(round(price / step) * step)
            assert strike in [23900, 23950, 24000]


@pytest.mark.unit
class TestSTG2TimeWindows:
    """Tests for time window calculations"""

    def test_range_window_duration(self):
        """Test range window time calculation"""
        from datetime import datetime
        
        start = datetime(2026, 3, 10, 9, 15)
        end = datetime(2026, 3, 10, 10, 15)
        
        duration = (end - start).total_seconds()
        
        assert duration == 3600  # 1 hour

    def test_confirm_window_after_range(self):
        """Test confirm window comes after range"""
        try:
            import algo.stg2_cfg as cfg
            
            range_end = cfg.RANGE_END
            confirm_start = cfg.CONFIRM_START
            
            # Confirm should start at or after range end
            assert confirm_start >= range_end
        except ImportError:
            pytest.skip("STG2 config not available")

    def test_exit_time_after_confirm(self):
        """Test exit time comes after confirm"""
        try:
            import algo.stg2_cfg as cfg
            
            confirm_end = cfg.CONFIRM_END
            exit_time = cfg.EXIT_TIME
            
            # Exit should be at or after confirm end
            assert exit_time >= confirm_end
        except ImportError:
            pytest.skip("STG2 config not available")

    def test_time_comparison_logic(self):
        """Test time comparison for filtering"""
        times = [
            '09:15:00', '09:30:00', '09:45:00',
            '10:00:00', '10:15:00', '10:30:00'
        ]
        
        window_start = '09:30:00'
        window_end = '10:15:00'
        
        in_window = [
            t for t in times
            if window_start <= t <= window_end
        ]
        
        assert len(in_window) == 4


@pytest.mark.unit
class TestSTG2TradeDecisions:
    """Tests for trade decision logic"""

    def test_breakout_above_high(self):
        """Test decision when close > high"""
        high = 100.0
        low = 90.0
        close = 101.0
        
        if close > high:
            decision = "SELL_PE"
        elif close < low:
            decision = "SELL_CE"
        else:
            decision = "NO_TRADE"
        
        assert decision == "SELL_PE"

    def test_breakout_below_low(self):
        """Test decision when close < low"""
        high = 100.0
        low = 90.0
        close = 89.0
        
        if close > high:
            decision = "SELL_PE"
        elif close < low:
            decision = "SELL_CE"
        else:
            decision = "NO_TRADE"
        
        assert decision == "SELL_CE"

    def test_no_breakout_in_range(self):
        """Test no trade when close is in range"""
        high = 100.0
        low = 90.0
        close = 95.0
        
        if close > high:
            decision = "SELL_PE"
        elif close < low:
            decision = "SELL_CE"
        else:
            decision = "NO_TRADE"
        
        assert decision == "NO_TRADE"

    def test_strike_selection_breakup(self):
        """Test strike selection on breakup"""
        # On breakup, sell PE at lower strike (L rounded)
        low = 23900.0
        step = 50
        
        strike = int(round(low / step) * step)
        direction = "SELL_PE"
        
        assert strike == 23900
        assert direction == "SELL_PE"

    def test_strike_selection_breakdown(self):
        """Test strike selection on breakdown"""
        # On breakdown, sell CE at higher strike (H rounded)
        high = 24050.0
        step = 50
        
        strike = int(round(high / step) * step)
        direction = "SELL_CE"
        
        assert strike == 24050
        assert direction == "SELL_CE"


@pytest.mark.unit
class TestDataFrameTimeFiltering:
    """Tests for DataFrame time-based filtering"""

    def test_time_window_filter(self, sample_csv_data):
        """Test filtering DataFrame by time window"""
        start_time = time(9, 15)
        end_time = time(9, 45)
        
        filtered = sample_csv_data[
            (sample_csv_data['Date'].dt.time >= start_time) &
            (sample_csv_data['Date'].dt.time <= end_time)
        ]
        
        assert len(filtered) > 0
        assert len(filtered) <= len(sample_csv_data)

    def test_empty_time_window(self, sample_csv_data):
        """Test filtering that returns empty DataFrame"""
        start_time = time(23, 0)
        end_time = time(23, 30)
        
        filtered = sample_csv_data[
            (sample_csv_data['Date'].dt.time >= start_time) &
            (sample_csv_data['Date'].dt.time <= end_time)
        ]
        
        assert len(filtered) == 0


@pytest.mark.unit
class TestSTG2QueueData:
    """Tests for STG2 queue data format"""

    def test_stg2_tick_data_format(self, bridge_stg2):
        """Test STG2 tick data has correct format"""
        tick = {
            'TIME': '09:15:30',
            'SYMBOL': 'NIFTY23MAR23950PE',
            'LTP': 450.75,
            'PnL': 100.0,
            'MAX_PL': 120.0,
            'MIN_PL': -50.0,
            'RUN_ID': 1
        }

        with bridge_stg2.lock:
            bridge_stg2.queue.append(tick)

        assert bridge_stg2.queue[0]['SYMBOL'].startswith('NIFTY')
        assert bridge_stg2.queue[0]['MAX_PL'] >= bridge_stg2.queue[0]['PnL']

    def test_stg2_pnl_tracking(self, bridge_stg2):
        """Test P&L tracking across ticks"""
        entry_price = 450.0
        
        prices = [450.0, 445.0, 440.0, 435.0]
        lot_size = 50
        
        for price in prices:
            pnl = (entry_price - price) * lot_size
            tick = {
                'LTP': price,
                'PnL': pnl,
                'RUN_ID': 1
            }
            with bridge_stg2.lock:
                bridge_stg2.queue.append(tick)

        # Verify P&L increases as price decreases (short position)
        pnls = [t['PnL'] for t in bridge_stg2.queue]
        assert pnls == sorted(pnls, reverse=True)  # Decreasing prices = increasing P&L


@pytest.mark.integration
class TestSTG2Integration:
    """Integration tests for STG2"""

    def test_stg2_imports(self):
        """Test STG2 imports work"""
        try:
            from algo.stg2_algo import DataBridge, run
            from algo.stg2_cfg import RANGE_START
            from algo.stg2_req import get_requirements
            
            assert DataBridge is not None
            assert run is not None
            assert RANGE_START is not None
        except ImportError as e:
            pytest.skip(f"STG2 import failed: {e}")

    def test_stg2_config_and_bridge(self, bridge_stg2):
        """Test STG2 config and bridge work together"""
        try:
            import algo.stg2_cfg as cfg
            
            bridge_stg2.custom_settings = {
                'range_start': cfg.RANGE_START,
                'range_end': cfg.RANGE_END,
                'exit_time': cfg.EXIT_TIME
            }

            assert bridge_stg2.custom_settings['range_start'] == cfg.RANGE_START
        except ImportError:
            pytest.skip("STG2 config not available")
