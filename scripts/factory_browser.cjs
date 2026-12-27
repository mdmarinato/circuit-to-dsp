/* Local smoke runners share engine selection but never change user settings. */
async function launchFactoryBrowser() {
  const runtime=process.env.PLAYWRIGHT_PACKAGE || "playwright";
  const {chromium,firefox}=require(require.resolve(runtime,{paths:[process.cwd(),__dirname]}));
  const engine=process.env.C2DSP_BROWSER || "chromium";
  if(engine==="firefox"){
    return firefox.launch({firefoxUserPrefs:{
      // Several assertions start native audio elements programmatically.
      "media.autoplay.default":0
    }});
  }
  if(engine!=="chromium")throw Error("C2DSP_BROWSER must be chromium or firefox.");
  return chromium.launch({executablePath:process.env.CHROMIUM_PATH || "/usr/bin/chromium",
    args:["--autoplay-policy=no-user-gesture-required"]});
}
module.exports={launchFactoryBrowser};
