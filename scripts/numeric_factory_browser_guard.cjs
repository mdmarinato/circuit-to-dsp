/* Preloaded only by the selected KiCad Factory checks. No playback or media. */
const helper = require('./factory_browser.cjs');
const launch = helper.launchFactoryBrowser;
helper.launchFactoryBrowser = async (...args) => {
  const browser = await launch(...args);
  const newPage = browser.newPage.bind(browser), close = browser.close.bind(browser);
  const violations = [];
  browser.newPage = async (options) => {
    const page = await newPage(options);
    await page.exposeFunction('numericFactoryForbidden', name => violations.push(name));
    await page.addInitScript(() => {
      function deny(name) {
        void globalThis.numericFactoryForbidden(name);
        throw Error('Media is disabled in the numerical Factory checks: ' + name);
      }
      for (const name of ['AudioContext','webkitAudioContext','OfflineAudioContext','webkitOfflineAudioContext','Audio'])
        if (name in globalThis) globalThis[name] = function () { deny(name); };
      HTMLMediaElement.prototype.play = function () { deny('HTMLMediaElement.play'); };
    });
    await page.route('**/*', route => {
      const request = route.request(), url = new URL(request.url());
      if (request.resourceType() === 'media' || !['http:','https:'].includes(url.protocol) ||
          url.hostname !== '127.0.0.1') {
        violations.push('blocked non-loopback or media browser request');
        return route.abort();
      }
      return route.continue();
    });
    return page;
  };
  browser.close = async () => {
    await close();
    if (violations.length) throw Error(violations.join(', '));
  };
  return browser;
};
