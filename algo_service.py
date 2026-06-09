"""
api/algo_service.py — Flask REST API for bkite algo engines
Runs on EC2, provides endpoints for STG1/STG2 execution
"""

import os
import sys
import json
import logging
import threading
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from algo import stg1_algo, stg2_algo
except ImportError as e:
    print(f"Warning: Could not import algos: {e}")

# ════════════════════════════════════════════════════════════════════════════════
#  SETUP
# ════════════════════════════════════════════════════════════════════════════════

app = Flask(__name__)
CORS(app)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/algo_service.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# AWS clients
s3 = boto3.client('s3', region_name='us-east-1')
secrets = boto3.client('secretsmanager', region_name='us-east-1')
logs = boto3.client('logs', region_name='us-east-1')

# Global state
active_runs = {}  # {run_id: {bridge, thread, status}}
run_counter = 0

# ════════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════════════════════════

def get_secret(secret_name):
    """Fetch secret from AWS Secrets Manager"""
    try:
        response = secrets.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except Exception as e:
        logger.error(f"Failed to fetch secret {secret_name}: {e}")
        return None

def upload_to_s3(file_path, s3_key):
    """Upload file to S3 bucket"""
    bucket = 'bkite-data'
    try:
        s3.upload_file(file_path, bucket, s3_key)
        logger.info(f"Uploaded {file_path} to s3://{bucket}/{s3_key}")
        return True
    except Exception as e:
        logger.error(f"S3 upload failed: {e}")
        return False

def log_to_cloudwatch(message, log_group='/bkite/algo-runs'):
    """Stream logs to CloudWatch"""
    try:
        logs.put_log_events(
            logGroupName=log_group,
            logStreamName=f"algo-{datetime.now().strftime('%Y-%m-%d')}",
            logEvents=[{
                'timestamp': int(datetime.now().timestamp() * 1000),
                'message': message
            }]
        )
    except Exception as e:
        logger.debug(f"CloudWatch logging failed: {e}")

# ════════════════════════════════════════════════════════════════════════════════
#  HEALTH CHECK
# ════════════════════════════════════════════════════════════════════════════════

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'active_runs': len(active_runs)
    }), 200

# ════════════════════════════════════════════════════════════════════════════════
#  STG1 ENDPOINTS
# ════════════════════════════════════════════════════════════════════════════════

@app.route('/api/stg1/run', methods=['POST'])
def run_stg1():
    """
    POST /api/stg1/run
    {
        "cfg_file": "stg1.cfg",
        "cfg_mode": "default",  # or "custom"
        "is_test": true,
        "custom_settings": {
            "entry": "10:30",
            "exit": "14:55",
            "sl": 1.7,
            "lot": 65
        }
    }
    """
    global run_counter
    run_counter += 1
    run_id = run_counter

    try:
        data = request.get_json()
        cfg_file = data.get('cfg_file', 'stg1.cfg')
        cfg_mode = data.get('cfg_mode', 'default')
        is_test = data.get('is_test', False)
        custom_settings = data.get('custom_settings', {})

        logger.info(f"[RUN-{run_id}] STG1 start — cfg={cfg_file} mode={cfg_mode} test={is_test}")

        # Create bridge
        bridge = stg1_algo.DataBridge()
        bridge.run_id = run_id
        bridge.custom_settings = custom_settings
        bridge.is_running = True

        # Run in background thread
        def worker():
            try:
                stg1_algo.run_trading("api", cfg_mode, 1 if is_test else 0, bridge)
                active_runs[run_id]['status'] = 'completed'
                logger.info(f"[RUN-{run_id}] STG1 completed")
            except Exception as e:
                logger.error(f"[RUN-{run_id}] STG1 failed: {e}")
                active_runs[run_id]['status'] = 'failed'
                active_runs[run_id]['error'] = str(e)

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

        active_runs[run_id] = {
            'bridge': bridge,
            'thread': thread,
            'status': 'running',
            'strategy': 'stg1',
            'start_time': datetime.now().isoformat()
        }

        return jsonify({
            'run_id': run_id,
            'status': 'started',
            'message': f'STG1 run {run_id} started'
        }), 202

    except Exception as e:
        logger.error(f"[RUN-{run_id}] Error: {e}")
        return jsonify({'error': str(e)}), 400

# ════════════════════════════════════════════════════════════════════════════════
#  STG2 ENDPOINTS
# ════════════════════════════════════════════════════════════════════════════════

@app.route('/api/stg2/run', methods=['POST'])
def run_stg2():
    """
    POST /api/stg2/run
    {
        "time_mode": "default",  # or "custom"
        "is_test": true,
        "custom_times": {
            "range_start": "11:15",
            "range_end": "11:45",
            "confirm_end": "12:15",
            "exit_time": "12:15"
        }
    }
    """
    global run_counter
    run_counter += 1
    run_id = run_counter

    try:
        data = request.get_json()
        time_mode = data.get('time_mode', 'default')
        is_test = data.get('is_test', False)
        custom_times = data.get('custom_times', {})

        logger.info(f"[RUN-{run_id}] STG2 start — mode={time_mode} test={is_test}")

        # Create bridge
        bridge = stg2_algo.DataBridge()
        bridge.run_id = run_id
        bridge.is_running = True

        # Apply custom times to stg2_cfg if provided
        if time_mode == "custom" and custom_times:
            import algo.stg2_cfg as cfg
            cfg.TIME_MODE = "custom"
            cfg.CUSTOM_RANGE_START = custom_times.get('range_start', '11:15')
            cfg.CUSTOM_RANGE_END = custom_times.get('range_end', '11:45')
            cfg.CUSTOM_CONFIRM_END = custom_times.get('confirm_end', '12:15')
            cfg.CUSTOM_EXIT = custom_times.get('exit_time', '12:15')

        # Run in background thread
        def worker():
            try:
                stg2_algo.run(bridge=bridge)
                active_runs[run_id]['status'] = 'completed'
                logger.info(f"[RUN-{run_id}] STG2 completed")
            except Exception as e:
                logger.error(f"[RUN-{run_id}] STG2 failed: {e}")
                active_runs[run_id]['status'] = 'failed'
                active_runs[run_id]['error'] = str(e)

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

        active_runs[run_id] = {
            'bridge': bridge,
            'thread': thread,
            'status': 'running',
            'strategy': 'stg2',
            'start_time': datetime.now().isoformat()
        }

        return jsonify({
            'run_id': run_id,
            'status': 'started',
            'message': f'STG2 run {run_id} started'
        }), 202

    except Exception as e:
        logger.error(f"[RUN-{run_id}] Error: {e}")
        return jsonify({'error': str(e)}), 400

# ════════════════════════════════════════════════════════════════════════════════
#  RUN STATUS & DATA
# ════════════════════════════════════════════════════════════════════════════════

@app.route('/api/run/<int:run_id>', methods=['GET'])
def get_run_status(run_id):
    """Get status of a running algo"""
    if run_id not in active_runs:
        return jsonify({'error': f'Run {run_id} not found'}), 404

    run = active_runs[run_id]
    bridge = run['bridge']

    # Get latest data from bridge queue
    latest_rows = []
    if hasattr(bridge, 'queue'):
        with bridge.lock:
            latest_rows = list(bridge.queue)[:20]  # Last 20 rows

    return jsonify({
        'run_id': run_id,
        'strategy': run['strategy'],
        'status': run['status'],
        'start_time': run['start_time'],
        'latest_data': latest_rows,
        'error': run.get('error', None)
    }), 200

@app.route('/api/run/<int:run_id>/stop', methods=['POST'])
def stop_run(run_id):
    """Stop a running algo"""
    if run_id not in active_runs:
        return jsonify({'error': f'Run {run_id} not found'}), 404

    run = active_runs[run_id]
    run['bridge'].is_running = False
    run['status'] = 'stopped'

    return jsonify({
        'run_id': run_id,
        'status': 'stopped'
    }), 200

@app.route('/api/runs', methods=['GET'])
def list_runs():
    """List all active and recent runs"""
    runs_summary = [
        {
            'run_id': rid,
            'strategy': run['strategy'],
            'status': run['status'],
            'start_time': run['start_time']
        }
        for rid, run in active_runs.items()
    ]
    return jsonify({'runs': runs_summary}), 200

# ════════════════════════════════════════════════════════════════════════════════
#  ERROR HANDLERS
# ════════════════════════════════════════════════════════════════════════════════

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    return jsonify({'error': 'Internal server error'}), 500

# ════════════════════════════════════════════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    logger.info("🚀 bkite Algo Service starting...")
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=os.getenv('FLASK_ENV') == 'development',
        threaded=True
    )
