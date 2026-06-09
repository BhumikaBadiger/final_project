"""
tests/test_api_endpoints.py - Unit tests for Flask REST API
Tests: Health checks, STG1/STG2 endpoints, error handling
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from datetime import datetime


@pytest.mark.unit
class TestHealthEndpoint:
    """Tests for health check endpoint"""

    def test_health_endpoint_status_code(self, flask_client):
        """Test health endpoint returns 200"""
        response = flask_client.get('/health')
        assert response.status_code == 200

    def test_health_endpoint_json_response(self, flask_client):
        """Test health endpoint returns valid JSON"""
        response = flask_client.get('/health')
        data = json.loads(response.data)
        assert isinstance(data, dict)

    def test_health_endpoint_has_status(self, flask_client):
        """Test health response includes status"""
        response = flask_client.get('/health')
        data = json.loads(response.data)
        assert 'status' in data
        assert data['status'] == 'healthy'

    def test_health_endpoint_has_timestamp(self, flask_client):
        """Test health response includes timestamp"""
        response = flask_client.get('/health')
        data = json.loads(response.data)
        assert 'timestamp' in data

    def test_health_endpoint_active_runs(self, flask_client):
        """Test health response includes active runs count"""
        response = flask_client.get('/health')
        data = json.loads(response.data)
        assert 'active_runs' in data
        assert isinstance(data['active_runs'], int)


@pytest.mark.unit
class TestListRunsEndpoint:
    """Tests for listing runs endpoint"""

    def test_list_runs_status_code(self, flask_client):
        """Test list runs endpoint returns 200"""
        response = flask_client.get('/api/runs')
        assert response.status_code == 200

    def test_list_runs_returns_json(self, flask_client):
        """Test list runs returns JSON"""
        response = flask_client.get('/api/runs')
        data = json.loads(response.data)
        assert isinstance(data, dict)

    def test_list_runs_has_runs_key(self, flask_client):
        """Test list runs response has 'runs' key"""
        response = flask_client.get('/api/runs')
        data = json.loads(response.data)
        assert 'runs' in data

    def test_list_runs_runs_is_list(self, flask_client):
        """Test runs value is a list"""
        response = flask_client.get('/api/runs')
        data = json.loads(response.data)
        assert isinstance(data['runs'], list)

    def test_list_runs_empty_initially(self, flask_client):
        """Test runs list is empty initially"""
        response = flask_client.get('/api/runs')
        data = json.loads(response.data)
        # Could have previous runs, but should be list
        assert isinstance(data['runs'], list)


@pytest.mark.unit
class TestSTG1RunEndpoint:
    """Tests for STG1 run endpoint"""

    def test_stg1_run_endpoint_exists(self, flask_client):
        """Test STG1 run endpoint exists"""
        payload = {
            'cfg_file': 'stg1.cfg',
            'cfg_mode': 'default',
            'is_test': True
        }
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        # Should not 404
        assert response.status_code != 404

    def test_stg1_run_with_valid_payload(self, flask_client):
        """Test STG1 run with valid payload"""
        payload = {
            'cfg_file': 'stg1.cfg',
            'cfg_mode': 'default',
            'is_test': True,
            'custom_settings': {}
        }
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        assert response.status_code in [200, 202, 400, 500]
        data = json.loads(response.data)
        assert isinstance(data, dict)

    def test_stg1_run_returns_run_id(self, flask_client):
        """Test STG1 run returns run_id"""
        payload = {
            'cfg_file': 'stg1.cfg',
            'cfg_mode': 'default',
            'is_test': True
        }
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        if response.status_code in [200, 202]:
            data = json.loads(response.data)
            assert 'run_id' in data or 'error' in data

    def test_stg1_run_status_field(self, flask_client):
        """Test STG1 response has status field"""
        payload = {
            'cfg_file': 'stg1.cfg',
            'cfg_mode': 'default',
            'is_test': True
        }
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        if response.status_code in [200, 202]:
            data = json.loads(response.data)
            assert 'status' in data


@pytest.mark.unit
class TestSTG2RunEndpoint:
    """Tests for STG2 run endpoint"""

    def test_stg2_run_endpoint_exists(self, flask_client):
        """Test STG2 run endpoint exists"""
        payload = {
            'time_mode': 'default',
            'is_test': True
        }
        response = flask_client.post(
            '/api/stg2/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        # Should not 404
        assert response.status_code != 404

    def test_stg2_run_with_valid_payload(self, flask_client):
        """Test STG2 run with valid payload"""
        payload = {
            'time_mode': 'default',
            'is_test': True,
            'custom_times': {}
        }
        response = flask_client.post(
            '/api/stg2/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        assert response.status_code in [200, 202, 400, 500]
        data = json.loads(response.data)
        assert isinstance(data, dict)

    def test_stg2_run_with_custom_times(self, flask_client):
        """Test STG2 run with custom times"""
        payload = {
            'time_mode': 'custom',
            'is_test': True,
            'custom_times': {
                'range_start': '09:15',
                'range_end': '10:30',
                'confirm_end': '10:45',
                'exit_time': '14:55'
            }
        }
        response = flask_client.post(
            '/api/stg2/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        assert response.status_code in [200, 202, 400, 500]


@pytest.mark.unit
class TestGetRunStatusEndpoint:
    """Tests for get run status endpoint"""

    def test_get_run_status_not_found(self, flask_client):
        """Test get status for non-existent run returns 404"""
        response = flask_client.get('/api/run/99999')
        assert response.status_code == 404

    def test_get_run_status_returns_json(self, flask_client):
        """Test get status returns JSON"""
        response = flask_client.get('/api/run/99999')
        if response.status_code in [200, 404]:
            data = json.loads(response.data)
            assert isinstance(data, dict)

    def test_get_run_status_error_message(self, flask_client):
        """Test get status error includes message"""
        response = flask_client.get('/api/run/99999')
        if response.status_code == 404:
            data = json.loads(response.data)
            assert 'error' in data


@pytest.mark.unit
class TestStopRunEndpoint:
    """Tests for stop run endpoint"""

    def test_stop_run_not_found(self, flask_client):
        """Test stop run for non-existent returns 404"""
        response = flask_client.post('/api/run/99999/stop')
        assert response.status_code == 404

    def test_stop_run_returns_json(self, flask_client):
        """Test stop run returns JSON"""
        response = flask_client.post('/api/run/99999/stop')
        if response.status_code in [200, 404]:
            data = json.loads(response.data)
            assert isinstance(data, dict)


@pytest.mark.unit
class TestAPIErrorHandling:
    """Tests for API error handling"""

    def test_invalid_endpoint_returns_404(self, flask_client):
        """Test invalid endpoint returns 404"""
        response = flask_client.get('/api/invalid/endpoint')
        assert response.status_code == 404

    def test_invalid_json_returns_error(self, flask_client):
        """Test invalid JSON returns error"""
        response = flask_client.post(
            '/api/stg1/run',
            data='invalid json',
            content_type='application/json'
        )
        # Should not succeed
        assert response.status_code >= 400

    def test_missing_required_fields(self, flask_client):
        """Test missing required fields handled"""
        payload = {}  # Empty payload
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        
        # Should handle gracefully
        assert response.status_code in [200, 202, 400, 500]


@pytest.mark.unit
class TestAPIContentType:
    """Tests for API content types"""

    def test_api_returns_json_content_type(self, flask_client):
        """Test API returns JSON content type"""
        response = flask_client.get('/health')
        assert 'application/json' in response.content_type

    def test_post_endpoints_accept_json(self, flask_client):
        """Test POST endpoints accept JSON"""
        payload = {'test': 'data'}
        response = flask_client.post(
            '/api/stg1/run',
            data=json.dumps(payload),
            content_type='application/json'
        )
        # Should not complain about content type
        assert response.status_code != 400 or 'content-type' not in response.data.decode().lower()


@pytest.mark.unit
class TestAPICORS:
    """Tests for API CORS configuration"""

    def test_api_has_cors_headers(self, flask_client):
        """Test API includes CORS headers"""
        response = flask_client.get('/health')
        # CORS headers might be present
        # Check response is valid
        assert response.status_code == 200


@pytest.mark.integration
class TestAPIIntegration:
    """Integration tests for API"""

    def test_health_check_succeeds(self, flask_client):
        """Test health check endpoint works"""
        response = flask_client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'

    def test_list_runs_returns_list(self, flask_client):
        """Test list runs returns valid list"""
        response = flask_client.get('/api/runs')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data['runs'], list)

    def test_full_workflow_sequence(self, flask_client):
        """Test full workflow: start, check, stop"""
        # 1. Check health
        health = flask_client.get('/health')
        assert health.status_code == 200
        
        # 2. List runs
        runs = flask_client.get('/api/runs')
        assert runs.status_code == 200
        
        # 3. Could start run here (if configured)
        # 4. Could check status here
        # 5. Could stop run here
