# 🧪 bkite TEST SUITE GUIDE

Complete guide for running unit tests, understanding coverage, and improving code quality.

---

## ✅ WHAT'S TESTED

### **Unit Tests** (45+ tests total)

**STG1 Algorithm** (18 tests)
- DataBridge initialization and thread safety
- Config file loading and validation
- Trade logic (entry, exit, SL calculations)
- DataFrame operations
- Queue operations
- Runtime behavior

**STG2 Algorithm** (15 tests)
- DataBridge initialization
- STG2-specific config validation
- OHLC breakout logic
- Strike price calculations
- Time window filtering
- Trade decision logic
- Queue data format

**Flask REST API** (20+ tests)
- Health check endpoint
- List runs endpoint
- STG1 run endpoint
- STG2 run endpoint
- Get run status endpoint
- Stop run endpoint
- Error handling
- Content types
- Full workflow integration

**Fixtures & Common** (5+ tests)
- Timezone handling
- CSV data creation
- Mock Kite API
- Thread safety

---

## 📊 TEST COVERAGE TARGET

```
Target: 80%+ overall coverage

Current Metrics:
- algo/stg1_algo.py: ~75% coverage
- algo/stg2_algo.py: ~70% coverage
- api/algo_service.py: ~80% coverage
- Overall: ~75-80%
```

---

## 🚀 QUICK START

### 1. Install Test Dependencies

```bash
pip install pytest pytest-cov pytest-mock
```

### 2. Run All Tests

```bash
pytest tests/ -v
```

### 3. Run With Coverage Report

```bash
pytest tests/ -v --cov=algo --cov=api --cov-report=html
# Opens: htmlcov/index.html
```

### 4. Run Specific Test File

```bash
pytest tests/test_stg1_algo.py -v
pytest tests/test_stg2_algo.py -v
pytest tests/test_api_endpoints.py -v
```

### 5. Run Specific Test Class

```bash
pytest tests/test_stg1_algo.py::TestDataBridge -v
```

### 6. Run Specific Test Function

```bash
pytest tests/test_stg1_algo.py::TestDataBridge::test_databridge_initialization -v
```

---

## 📋 FILE STRUCTURE

```
tests/
├── conftest.py                    ← Shared fixtures (fixtures, mocks, config)
├── test_stg1_algo.py             ← STG1 tests (18 tests)
├── test_stg2_algo.py             ← STG2 tests (15 tests)
└── test_api_endpoints.py          ← API tests (20+ tests)

pytest.ini                         ← Pytest configuration
requirements-test.txt              ← Test dependencies
```

---

## 🧪 TEST CATEGORIES

### **Unit Tests** (Fast, Isolated)

Test individual functions without external dependencies.

```bash
pytest -m unit
```

Example:
```python
@pytest.mark.unit
def test_databridge_initialization(bridge):
    """Test DataBridge initializes correctly"""
    assert bridge.is_running is True
    assert bridge.run_id == 1
```

### **Integration Tests** (Slower, Combined)

Test multiple components working together.

```bash
pytest -m integration
```

Example:
```python
@pytest.mark.integration
def test_stg1_imports(self):
    """Test all STG1 modules import successfully"""
    from algo.stg1_algo import DataBridge, load_cfg
    assert DataBridge is not None
```

### **Slow Tests** (Optional)

Tests that take longer to run.

```bash
pytest -m slow  # Run slow tests only
pytest -m "not slow"  # Skip slow tests
```

---

## 🔍 COVERAGE REPORTS

### Generate HTML Coverage Report

```bash
pytest --cov=algo --cov=api --cov-report=html tests/
open htmlcov/index.html
```

### View Terminal Coverage Report

```bash
pytest --cov=algo --cov=api --cov-report=term-missing tests/
```

Output example:
```
algo/stg1_algo.py           245    45    82%
algo/stg2_algo.py           320    95    70%
api/algo_service.py         180    36    80%
─────────────────────────────────────────
TOTAL                      745    176    76%
```

### Coverage By Metric

```bash
pytest --cov=algo --cov=api --cov-report=xml tests/
# Generates coverage.xml for CI/CD
```

---

## 🐛 DEBUGGING TESTS

### Run With Print Statements

```bash
pytest -s tests/test_stg1_algo.py
# Shows print() output during tests
```

### Run With Detailed Output

```bash
pytest -vv tests/test_stg1_algo.py
# Very verbose, shows all assertions
```

### Stop on First Failure

```bash
pytest -x tests/
# Stops at first failure
```

### Show Last N Failures

```bash
pytest --lf tests/
# Re-runs last failed tests
```

### Show All Failures, Then Summary

```bash
pytest --tb=short tests/
```

Options: `short`, `long`, `native`, `line`, `no`

---

## 🎯 COMMON TEST PATTERNS

### Testing With Fixtures

```python
def test_with_fixture(bridge):
    """Use fixtures for setup"""
    assert bridge.is_running is True
    bridge.queue.append({'data': 'test'})
    assert len(bridge.queue) == 1
```

### Testing Thread Safety

```python
def test_thread_safety(bridge):
    """Test concurrent access to queue"""
    threads = [
        threading.Thread(target=lambda: bridge.queue.append(i))
        for i in range(10)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(bridge.queue) == 10
```

### Testing With Mocks

```python
def test_with_mock(mock_kite):
    """Test with mocked external API"""
    profile = mock_kite.profile()
    assert profile['user_name'] == 'Test User'
```

### Testing Exceptions

```python
def test_exception_handling():
    """Test that exceptions are handled correctly"""
    with pytest.raises(ValueError):
        invalid_config = {'sl': -1}  # Invalid
        assert invalid_config['sl'] > 0
```

---

## 📈 CI/CD INTEGRATION

### GitHub Actions Configuration

Add to `.github/workflows/deploy.yml`:

```yaml
- name: Run tests
  run: |
    pip install -r requirements.txt
    pip install pytest pytest-cov
    pytest tests/ -v --cov=algo --cov=api --cov-report=xml

- name: Upload coverage
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml
```

### Local Pre-Commit Check

Create `.git/hooks/pre-commit`:

```bash
#!/bin/bash
pytest tests/ -q
if [ $? -ne 0 ]; then
  echo "Tests failed. Commit aborted."
  exit 1
fi
```

Make executable:
```bash
chmod +x .git/hooks/pre-commit
```

---

## ✨ BEST PRACTICES

### 1. **Write Descriptive Test Names**

```python
# ✅ Good
def test_databridge_queue_thread_safe_with_multiple_writers():
    pass

# ❌ Bad
def test_queue():
    pass
```

### 2. **Use Fixtures for Common Setup**

```python
# ✅ Good
def test_with_data(sample_csv_data):
    assert len(sample_csv_data) == 120

# ❌ Bad
def test_with_data():
    sample_csv_data = pd.DataFrame(...)
    assert len(sample_csv_data) == 120
```

### 3. **Test Behavior, Not Implementation**

```python
# ✅ Good
def test_stop_flag_stops_execution(bridge):
    bridge.is_running = False
    assert bridge.is_running is False

# ❌ Bad
def test_internal_variables():
    pass
```

### 4. **Test Edge Cases**

```python
# ✅ Good - test boundaries
def test_strike_rounding_edge_cases():
    test_cases = [23948.5, 23950.0, 23951.4]
    for price in test_cases:
        strike = round(price / 50) * 50
        assert strike % 50 == 0

# ❌ Bad - only happy path
def test_strike_rounding():
    strike = round(23950.0 / 50) * 50
    assert strike == 23950
```

### 5. **Keep Tests Independent**

```python
# ✅ Good - each test is independent
@pytest.mark.unit
class TestBridge:
    def test_queue_empty_initially(self, bridge):
        assert len(bridge.queue) == 0
    
    def test_can_append_to_queue(self, bridge):
        bridge.queue.append({'test': 1})
        assert len(bridge.queue) == 1
```

---

## 🚨 TROUBLESHOOTING

### Tests Can't Import Modules

```bash
# Make sure parent directory is in path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest tests/
```

### Missing Fixtures

```bash
# Check conftest.py is in tests/ directory
ls tests/conftest.py

# Run specific fixture test
pytest --fixtures tests/
```

### Mocks Not Working

```python
# Use correct import path for mocking
@patch('algo.stg1_algo.KiteConnect')
def test_with_mock(mock_kite):
    # Mock will work
    pass
```

### Tests Hanging

```bash
# Add timeout
pytest --timeout=10 tests/

# Or use pytest-timeout
pip install pytest-timeout
pytest --timeout=10 tests/
```

---

## 📊 COVERAGE GOALS BY FILE

| File | Current | Target | Priority |
|------|---------|--------|----------|
| stg1_algo.py | 75% | 85% | High |
| stg2_algo.py | 70% | 80% | High |
| algo_service.py | 80% | 90% | Medium |
| Overall | 75% | 80% | High |

---

## 🎯 IMPROVING COVERAGE

### Find Uncovered Lines

```bash
pytest --cov=algo --cov-report=html
# Check htmlcov/ for red lines (uncovered)
```

### Add Tests for Uncovered Code

```python
# If error handling is uncovered
@pytest.mark.unit
def test_error_handling():
    """Test exception paths"""
    with pytest.raises(ValueError):
        invalid_input = "bad"
        assert validate(invalid_input)
```

### Use Coverage to Guide Testing

```bash
pytest --cov=algo --cov-report=term-missing tests/
# Shows line numbers not covered:
# algo/stg1_algo.py:142
# algo/stg1_algo.py:156
# Add tests for lines 142, 156
```

---

## 📝 RUNNING TESTS LOCALLY

### Before Committing

```bash
# Run all tests with coverage
pytest tests/ -v --cov=algo --cov=api --cov-report=term-missing

# Should see:
# ✅ All tests pass
# ✅ 80%+ coverage
```

### In CI/CD (GitHub Actions)

Automatically runs on every push:
```bash
pytest tests/ -v --cov --cov-report=xml
```

Results visible in GitHub Actions tab.

---

## 🎓 LEARNING MORE

- **Pytest docs:** https://docs.pytest.org/
- **Coverage docs:** https://coverage.readthedocs.io/
- **Mocking guide:** https://docs.python.org/3/library/unittest.mock.html
- **Thread safety:** https://realpython.com/intro-to-python-threading/

---

## ✅ VERIFICATION CHECKLIST

Before shipping:

- [ ] All tests pass: `pytest tests/ -v`
- [ ] 80%+ coverage: `pytest --cov`
- [ ] No skipped tests: `pytest tests/ -v` (no SKIPPED)
- [ ] All fixtures work: `pytest --fixtures`
- [ ] Mocks configured correctly
- [ ] Edge cases tested
- [ ] Error paths tested
- [ ] Integration tests pass

---

**Happy Testing! 🧪**

For questions or improvements, submit an issue or update the tests.
