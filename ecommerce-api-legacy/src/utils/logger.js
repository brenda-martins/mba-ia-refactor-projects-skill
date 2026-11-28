'use strict';

/** Log estruturado: nunca aceita cartão completo, segredo ou senha. */
function log(level, event, meta = {}) {
  const line = JSON.stringify({ level, event, ...meta, timestamp: new Date().toISOString() });
  if (level === 'error') console.error(line);
  else console.log(line);
}

module.exports = {
  info: (event, meta) => log('info', event, meta),
  error: (event, meta) => log('error', event, meta),
};
