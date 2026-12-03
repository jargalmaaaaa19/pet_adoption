import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';

const assets = new Map();
for (const [route, name, type] of [
  ['/', 'index.html', 'text/html'],
  ['/demoPetListings.js', 'demoPetListings.js', 'text/javascript'],
  ['/petFilters.js', 'petFilters.js', 'text/javascript'],
  ['/petListingPrice.js', 'petListingPrice.js', 'text/javascript'],
]) {
  assets.set(route, {
    body: readFileSync(new URL(`../../app/catalog/${name}`, import.meta.url)),
    type,
  });
}
assets.set('/index.html', assets.get('/'));

let requestCount = 0;
let totalSeconds = 0;
let serverErrors = 0;

function metrics() {
  return [
    '# HELP pet_http_requests_total Completed application requests.',
    '# TYPE pet_http_requests_total counter',
    `pet_http_requests_total ${requestCount}`,
    '# HELP pet_http_request_duration_seconds Application response duration summary.',
    '# TYPE pet_http_request_duration_seconds summary',
    `pet_http_request_duration_seconds_count ${requestCount}`,
    `pet_http_request_duration_seconds_sum ${totalSeconds}`,
    '# HELP pet_http_server_errors_total Application 5xx responses.',
    '# TYPE pet_http_server_errors_total counter',
    `pet_http_server_errors_total ${serverErrors}`,
    '',
  ].join('\n');
}

function send(response, status, type, body) {
  response.writeHead(status, {
    'Content-Type': `${type}; charset=utf-8`,
    'X-Content-Type-Options': 'nosniff',
  });
  response.end(body);
}

const server = createServer((request, response) => {
  const route = request.url.split('?', 1)[0];
  if (request.method === 'GET' && route === '/metrics') {
    return send(response, 200, 'text/plain; version=0.0.4', metrics());
  }

  const started = process.hrtime.bigint();
  response.once('finish', () => {
    requestCount += 1;
    totalSeconds += Number(process.hrtime.bigint() - started) / 1e9;
    if (response.statusCode >= 500) serverErrors += 1;
  });

  if (request.method !== 'GET' && request.method !== 'HEAD') {
    response.setHeader('Allow', 'GET, HEAD');
    return send(response, 405, 'text/plain', 'Method not allowed');
  }

  const asset = assets.get(route);
  if (!asset) return send(response, 404, 'text/plain', 'Not found');
  return send(response, 200, asset.type, asset.body);
});

server.listen(8080, '0.0.0.0');
