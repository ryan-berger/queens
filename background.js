let port;
browser.runtime.onConnect.addListener((p) => {
    port = p;
});

browser.browserAction.onClicked.addListener(() => {
    if (!port) {
        return;
    }
    port.postMessage({"solve": true});
});
