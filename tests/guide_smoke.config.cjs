// Servers and pages for tests/guide_smoke.cjs (BCI startup factory).
const fs = require('fs'), os = require('os'), path = require('path');
const data = fs.mkdtempSync(path.join(os.tmpdir(), 'guide-bci-'));
module.exports = {
  prefix: '/guide/',
  servers: {
    main: p => ({ cmd: [process.platform === 'win32' ? 'python' : 'python3', 'gateway.py'], ready: '/health',
                  env: { PORT: String(p.main), NEUROFORGE_RATE_LIMIT_RPM: '100000', SF_DATA_DIR: data, SF_LAUNCH_APPS_DIR: path.join(data, 'apps') } }),
  },
  statePages: list => ['', list.startups[0].sheet],
  // the console, every workbench, and every startup's landing page, slides and white paper
  extraPages: list => [list.bench].concat(list.startups.flatMap(s => [s.bench, ...(s.pages || [])])).filter(Boolean),
  // A startup whose standards the readiness table cannot score answers with a real empty result, not an error.
  allowEmpty: true,
  statusChecks: [['startups/no-such-startup.html', 404], ['assets/%2e%2e/%2e%2e/gateway.py', 404]],
};
