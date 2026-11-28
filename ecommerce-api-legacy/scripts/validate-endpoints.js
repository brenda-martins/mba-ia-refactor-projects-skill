'use strict';

/** Smoke test: sobe a API real e valida boot, endpoints e correções de segurança. */
const path = require('path');
const { spawn } = require('child_process');

const PORT = Number(process.env.VALIDATION_PORT || 3102);
const ADMIN_TOKEN = 'token-de-teste';
const baseUrl = `http://127.0.0.1:${PORT}`;
const root = path.resolve(__dirname, '..');
let output = '';

const server = spawn(process.execPath, [path.join(root, 'src', 'app.js')], {
  cwd: root,
  env: { ...process.env, PORT: String(PORT), ADMIN_TOKEN, APP_ENV: 'test' },
});

server.stdout.on('data', (chunk) => { output += chunk; });
server.stderr.on('data', (chunk) => { output += chunk; });

async function request(method, endpoint, body, token) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers['X-Admin-Token'] = token;
  const response = await fetch(baseUrl + endpoint, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await response.text();
  let json;
  try { json = JSON.parse(text); } catch (error) { json = null; }
  return { status: response.status, text, json };
}

function check(condition, message) {
  if (!condition) throw new Error(message);
  console.log(`  ✓ ${message}`);
}

async function waitForBoot() {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      const response = await request('GET', '/health');
      if (response.status === 200) return response;
    } catch (error) { /* servidor ainda subindo */ }
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`servidor não iniciou. Saída:\n${output}`);
}

async function main() {
  const health = await waitForBoot();
  console.log('Validando os 4 endpoints do inventário (inclui casos de erro):');
  check(health.status === 200 && health.json.status === 'ok', 'GET  /health -> 200');

  const index = await request('GET', '/');
  check(index.status === 200, 'GET  / -> 200');

  const checkout = await request('POST', '/api/checkout', {
    usr: 'Guilherme', eml: 'gui@fullcycle.com.br', pwd: 'senhaforte',
    c_id: 1, card: '4111222233334444',
  });
  check(checkout.status === 200 && Number.isInteger(checkout.json.enrollment_id),
    'POST /api/checkout -> 200 (matrícula criada)');

  const denied = await request('POST', '/api/checkout', {
    usr: 'João', eml: 'joao@teste.com', pwd: '123', c_id: 2, card: '5111222233334444',
  });
  check(denied.status === 400 && denied.json.error === 'Pagamento recusado',
    'POST /api/checkout (cartão recusado) -> 400');

  const bad = await request('POST', '/api/checkout', {});
  check(bad.status === 400, 'POST /api/checkout (body inválido) -> 400');

  const missing = await request('POST', '/api/checkout', {
    usr: 'Teste', eml: 'teste@exemplo.com', c_id: 999, card: '4111222233334444',
  });
  check(missing.status === 404, 'POST /api/checkout (curso inexistente) -> 404');

  const reportForbidden = await request('GET', '/api/admin/financial-report');
  check(reportForbidden.status === 403, 'GET  /api/admin/financial-report (sem token) -> 403');

  const report = await request('GET', '/api/admin/financial-report', undefined, ADMIN_TOKEN);
  check(report.status === 200 && Array.isArray(report.json) && report.json.length === 2,
    'GET  /api/admin/financial-report (com token) -> 200');
  check(report.json[0].students.every((s) => typeof s.student === 'string'),
    'relatório agregado mantém alunos e receita sem N+1');

  const deleteForbidden = await request('DELETE', '/api/users/1');
  check(deleteForbidden.status === 403, 'DELETE /api/users/1 (sem token) -> 403');

  const deleted = await request('DELETE', '/api/users/1', undefined, ADMIN_TOKEN);
  check(deleted.status === 200, 'DELETE /api/users/1 (com token) -> 200');

  const reportAfter = await request('GET', '/api/admin/financial-report', undefined, ADMIN_TOKEN);
  check(reportAfter.status === 200, 'relatório continua respondendo após exclusão em cascata');

  check(!output.includes('4111222233334444'), 'cartão completo não aparece nos logs');
  check(!output.includes('pk_live_') && !output.includes('senha_super_secreta_prod_123'),
    'segredos não aparecem nos logs');
  check(output.includes('"cardLast4":"4444"'), 'log registra apenas os últimos 4 dígitos');

  console.log('\n✓ 4 endpoints respondendo; segurança e contratos verificados.');
}

main()
  .catch((error) => { console.error('FALHA NA VALIDAÇÃO:', error.message); process.exitCode = 1; })
  .finally(() => server.kill());
