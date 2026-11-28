# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: screens.spec.ts >> D02 capture matrix >> light/desktop >> captive C1 Phone entry
- Location: screenshots\specs\screens.spec.ts:53:11

# Error details

```
Error: browserContext.newPage: Target page, context or browser has been closed
Browser logs:

<launching> C:\Users\Erick Juma\AppData\Local\ms-playwright\chromium-1254\chrome-win64\chrome.exe --disable-field-trial-config --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-back-forward-cache --disable-breakpad --disable-component-extensions-with-background-pages --disable-component-update --no-default-browser-check --disable-default-apps --disable-dev-shm-usage --disable-edgeupdater --disable-extensions --disable-features=AvoidUnnecessaryBeforeUnloadCheckSync,DestroyProfileOnBrowserClose,HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,LensOverlay,MediaRouter,PaintHolding,ThirdPartyStoragePartitioning,AvoidCorsURLLoaderRestartOnRedirect,TcpPortRandomizationWin,OptimizationHints,NetworkTimeServiceQuerying,AimEnabled,PreconnectToSearch,msForceBrowserSignIn,msEdgeUpdateLaunchServicesPreferredVersion --enable-features=CDPScreenshotNewSurface,SkipListAccountsWithoutGaiaCookies --allow-pre-commit-input --disable-hang-monitor --disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-updater-scheduler --force-color-profile=srgb --metrics-recording-only --no-first-run --password-store=basic --use-mock-keychain --no-service-autorun --disable-search-engine-choice-screen --unsafely-disable-devtools-self-xss-warnings --enable-unsafe-swiftshader --edge-skip-compat-layer-relaunch --disable-stack-profiler --disable-infobars --disable-sync --do-not-de-elevate --headless --hide-scrollbars --mute-audio --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4 --no-sandbox --single-process --no-zygote --no-sandbox --disable-gpu --disable-dev-shm-usage --disable-crash-reporter --user-data-dir=C:\Users\ERICKJ~1\AppData\Local\Temp\playwright_chromiumdev_profile-GmJuYU --remote-debugging-pipe --no-startup-window
<launched> pid=10892
[pid=10892][err] [10892:11024:1114/231912.804:ERROR:chrome\browser\net\system_network_context_manager.cc:1018] Cannot use V8 Proxy resolver in single process mode.
[pid=10892][err] [10892:11024:1114/231925.860:ERROR:chrome\browser\net\system_network_context_manager.cc:1018] Cannot use V8 Proxy resolver in single process mode.
[pid=10892][err] [10892:11024:1114/232019.806:ERROR:chrome\browser\net\system_network_context_manager.cc:1018] Cannot use V8 Proxy resolver in single process mode.
```