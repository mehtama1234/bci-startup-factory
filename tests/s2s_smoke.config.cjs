// Servers and pages for tests/s2s_smoke.cjs (BCI startup factory).
const fs = require('fs'), os = require('os'), path = require('path');
const data = fs.mkdtempSync(path.join(os.tmpdir(), 's2s-bci-'));
module.exports = {
  prefix: '/s2s/',
  servers: {
    main: p => ({ cmd: ['python3', 'gateway.py'], ready: '/health',
                  env: { PORT: String(p.main), SF_DATA_DIR: data, SF_LAUNCH_APPS_DIR: path.join(data, 'apps') } }),
  },
  statePages: list => ['', list.startups[0].sheet],
  extraPages: [],
  // A startup whose standards the readiness table cannot score answers with a real empty result, not an error.
  allowEmpty: true,
  statusChecks: [['startups/no-such-startup.html', 404], ['assets/%2e%2e/%2e%2e/gateway.py', 404]],
};
