import http from 'k6/http';
import { check, sleep, group } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  scenarios: {
    spike_test: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 50 },
        { duration: '1m', target: 100 },
        { duration: '30s', target: 0 },
      ],
      gracefulRampDown: '10s',
    },
    soak_test: {
      executor: 'constant-vus',
      vus: 50,
      duration: '5m',
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<500'],
    http_req_failed: ['rate<0.01'],
    errors: ['rate<0.1'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const SERVICES = ['api', 'database', 'cache', 'worker', 'queue'];
const SEVERITIES = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'];

function randomItem(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function generateMetrics() {
  return {
    timestamp: new Date().toISOString() + 'Z',
    cpu: {
      usage_percent: Math.random() * 100,
    },
    memory: {
      total: 16,
      used: Math.random() * 16,
      free: 16 - Math.random() * 16,
      percent: Math.random() * 100,
    },
    disk: {
      total: 500,
      used: Math.random() * 500,
      free: 500 - Math.random() * 500,
      percent: Math.random() * 100,
    },
    network: {
      bytes_sent: Math.floor(Math.random() * 1000000),
      bytes_recv: Math.floor(Math.random() * 1000000),
    },
  };
}

function generateLog(serviceName) {
  const severity = randomItem(SEVERITIES);
  const messages = [
    'Connection timeout to database',
    'Request processed successfully',
    'Cache miss for key',
    'Memory usage exceeds threshold',
    'Invalid request parameters',
    'Service health check passed',
    'Rate limit exceeded',
    'Authentication failed',
  ];

  return {
    timestamp: new Date().toISOString() + 'Z',
    source: serviceName,
    service: serviceName,
    severity: severity,
    message: `${randomItem(messages)} - ${Math.random().toString(36).substring(7)}`,
    environment: __ENV.ENV || 'production',
    hostname: `host-${Math.floor(Math.random() * 100)}`,
  };
}

export default function () {
  const serviceName = randomItem(SERVICES);

  group('Metrics Ingestion', () => {
    const payload = {
      metrics: generateMetrics(),
      labels: {
        env: __ENV.ENV || 'production',
        service: serviceName,
      },
      source: `${serviceName}-${Math.floor(Math.random() * 10)}`,
    };

    const res = http.post(`${BASE_URL}/api/v1/metrics`, JSON.stringify(payload), {
      headers: {
        'Content-Type': 'application/json',
      },
    });

    check(res, {
      'metrics submitted successfully': (r) => r.status === 200 || r.status === 201,
    });
    errorRate.add(res.status !== 200 && res.status !== 201);
  });

  group('Log Ingestion', () => {
    const payload = generateLog(serviceName);

    const res = http.post(`${BASE_URL}/api/v1/logs`, JSON.stringify(payload), {
      headers: {
        'Content-Type': 'application/json',
      },
    });

    check(res, {
      'log submitted successfully': (r) => r.status === 200 || r.status === 201,
    });
    errorRate.add(res.status !== 200 && res.status !== 201);
  });

  group('Read Metrics', () => {
    const res = http.get(`${BASE_URL}/api/v1/metrics?limit=50`, {
      headers: {
        'Content-Type': 'application/json',
      },
    });

    check(res, {
      'metrics retrieved': (r) => r.status === 200,
      'response has data': (r) => r.json().length > 0,
    });
    errorRate.add(res.status !== 200);
  });

  group('Read Logs', () => {
    const params = new URLSearchParams({
      limit: '50',
      service: serviceName,
    });

    const res = http.get(`${BASE_URL}/api/v1/logs?${params}`, {
      headers: {
        'Content-Type': 'application/json',
      },
    });

    check(res, {
      'logs retrieved': (r) => r.status === 200,
    });
    errorRate.add(res.status !== 200);
  });

  group('Health Check', () => {
    const res = http.get(`${BASE_URL}/api/v1/health`);

    check(res, {
      'health check passed': (r) => r.status === 200,
    });
    errorRate.add(res.status !== 200);
  });

  sleep(1);
}

export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'summary.json': JSON.stringify(data),
  };
}

function textSummary(data, options) {
  const indent = options.indent || '';
  const enableColors = options.enableColors || false;

  let output = `\n${indent}Test Summary:\n`;
  output += `${indent}===============\n`;
  output += `${indent}Total Requests: ${data.metrics.http_reqs.values.count}\n`;
  output += `${indent}Failed Requests: ${data.metrics.http_req_failed.values.passes}\n`;
  output += `${indent}Avg Response Time: ${data.metrics.http_req_duration.values.avg.toFixed(2)}ms\n`;
  output += `${indent}95th Percentile: ${data.metrics.http_req_duration.values['p(95)'].toFixed(2)}ms\n`;

  return output;
}