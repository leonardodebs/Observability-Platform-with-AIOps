# k6 Load Test Runner

## Run Load Tests

### Prerequisites
- Install k6: `brew install k6` (macOS) or `choco install k6` (Windows)

### Basic Test
```bash
k6 run k6/load-test.js
```

### With Environment Variables
```bash
BASE_URL=http://localhost:8000 ENV=production k6 run k6/load-test.js
```

### Cloud Execution
```bash
k6 cloud k6/load-test.js
```

### Export Results
```bash
k6 run k6/load-test.js --summary-export=results.json
```

## Test Scenarios

The load test includes two scenarios:
1. **Spike Test**: Ramps from 0 to 100 VUs over 2 minutes
2. **Soak Test**: 50 VUs for 5 minutes

## Thresholds
- 95th percentile response time < 500ms
- Error rate < 1%
- Request failure rate < 10%

## Simulates
- 100 services sending metrics every 1 second
- Log ingestion with various severity levels
- Read operations (metrics, logs, health checks)