"""
JavaScript monitoring scripts for injection into pages.
These scripts capture real-time data that Playwright APIs cannot provide.
"""

MONITOR_INIT_SCRIPT = """
() => {
    // Only inject once
    if (window.__BROWSER_USE_MONITOR) return false;

    window.__BROWSER_USE_MONITOR = {
        networkRequests: [],
        networkErrors: [],
        consoleErrors: [],
        performanceMarks: [],
        startTime: Date.now(),
        version: '1.0.0'
    };

    return true;
}
"""

XHR_INTERCEPT_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__xhrPatched) return;
    window.__BROWSER_USE_MONITOR.__xhrPatched = true;

    const originalOpen = XMLHttpRequest.prototype.open;
    const originalSend = XMLHttpRequest.prototype.send;

    XMLHttpRequest.prototype.open = function(method, url) {
        this._monitorData = {
            method: method,
            url: url,
            startTime: performance.now()
        };
        return originalOpen.apply(this, arguments);
    };

    XMLHttpRequest.prototype.send = function() {
        const xhr = this;
        const monitorData = this._monitorData;

        xhr.addEventListener('load', function() {
            const duration = performance.now() - monitorData.startTime;
            window.__BROWSER_USE_MONITOR.networkRequests.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                status: xhr.status,
                statusText: xhr.statusText,
                duration: duration,
                timestamp: Date.now(),
                responseSize: xhr.response ? xhr.response.length : 0
            });
        });

        xhr.addEventListener('error', function() {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                error: 'Network error',
                timestamp: Date.now()
            });
        });

        xhr.addEventListener('timeout', function() {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                error: 'Timeout',
                timestamp: Date.now()
            });
        });

        return originalSend.apply(this, arguments);
    };
}
"""

FETCH_INTERCEPT_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__fetchPatched) return;
    window.__BROWSER_USE_MONITOR.__fetchPatched = true;

    const originalFetch = window.fetch;

    window.fetch = async function(...args) {
        const startTime = performance.now();
        const request = args[0];
        const options = args[1] || {};

        const url = typeof request === 'string' ? request : request.url;
        const method = options.method || (request.method ? request.method : 'GET');

        try {
            const response = await originalFetch.apply(this, args);
            const duration = performance.now() - startTime;

            window.__BROWSER_USE_MONITOR.networkRequests.push({
                type: 'fetch',
                method: method,
                url: url,
                status: response.status,
                statusText: response.statusText,
                duration: duration,
                timestamp: Date.now(),
                ok: response.ok
            });

            return response;
        } catch (error) {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'fetch',
                method: method,
                url: url,
                error: error.message,
                timestamp: Date.now()
            });
            throw error;
        }
    };
}
"""

CONSOLE_ERROR_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__consolePatched) return;
    window.__BROWSER_USE_MONITOR.__consolePatched = true;

    const originalError = console.error;
    const originalWarn = console.warn;

    console.error = function(...args) {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'console.error',
            message: args.map(a => {
                try {
                    return typeof a === 'object' ? JSON.stringify(a) : String(a);
                } catch {
                    return String(a);
                }
            }).join(' '),
            timestamp: Date.now(),
            stack: new Error().stack
        });
        return originalError.apply(this, args);
    };

    console.warn = function(...args) {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'console.warn',
            message: args.map(a => String(a)).join(' '),
            timestamp: Date.now()
        });
        return originalWarn.apply(this, args);
    };
}
"""

WINDOW_ERROR_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__errorHandlerPatched) return;
    window.__BROWSER_USE_MONITOR.__errorHandlerPatched = true;

    window.addEventListener('error', (event) => {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'window.error',
            message: event.message,
            filename: event.filename,
            lineno: event.lineno,
            colno: event.colno,
            timestamp: Date.now()
        });
    });

    window.addEventListener('unhandledrejection', (event) => {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'unhandledrejection',
            message: String(event.reason),
            timestamp: Date.now()
        });
    });
}
"""

# Combined script for single injection
FULL_MONITORING_SCRIPT = f"""
() => {{
    // Initialize
    {MONITOR_INIT_SCRIPT.strip()[:-1]}();

    // Patch XHR
    {XHR_INTERCEPT_SCRIPT.strip()[:-1]}();

    // Patch Fetch
    {FETCH_INTERCEPT_SCRIPT.strip()[:-1]}();

    // Patch Console
    {CONSOLE_ERROR_SCRIPT.strip()[:-1]}();

    // Window errors
    {WINDOW_ERROR_SCRIPT.strip()[:-1]}();

    console.log('[BrowserUseMonitor] Monitoring initialized');
    return true;
}}
"""


def get_data_retrieval_script(data_type: str) -> str:
    """Get script to retrieve specific monitoring data."""
    scripts = {
        "all": """
            () => window.__BROWSER_USE_MONITOR || null
        """,
        "network": """
            () => ({
                requests: window.__BROWSER_USE_MONITOR?.networkRequests || [],
                errors: window.__BROWSER_USE_MONITOR?.networkErrors || []
            })
        """,
        "console": """
            () => window.__BROWSER_USE_MONITOR?.consoleErrors || []
        """,
        "performance": """
            () => ({
                marks: window.__BROWSER_USE_MONITOR?.performanceMarks || [],
                timing: window.performance.timing,
                navigation: window.performance.navigation
            })
        """,
    }
    return scripts.get(data_type, scripts["all"])
