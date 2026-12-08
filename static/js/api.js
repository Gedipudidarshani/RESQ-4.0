/**
 * RESQ 4.0 API Client & Real-time EventSource (SSE) Listener
 */
const API = {
    baseUrl: '',

    // When the server sets RESQ_OPERATOR_KEY, store it once in the browser console:
    //   localStorage.setItem('resqOperatorKey', '<key>')
    headers() {
        const h = { 'Content-Type': 'application/json' };
        const key = localStorage.getItem('resqOperatorKey');
        if (key) h['X-Operator-Key'] = key;
        return h;
    },

    async get(endpoint) {
        try {
            const res = await fetch(`${this.baseUrl}${endpoint}`);
            if (!res.ok) throw new Error(`HTTP error ${res.status}`);
            return await res.json();
        } catch (err) {
            console.error(`API GET ${endpoint} error:`, err);
            throw err;
        }
    },

    async post(endpoint, data = {}) {
        try {
            const res = await fetch(`${this.baseUrl}${endpoint}`, {
                method: 'POST',
                headers: this.headers(),
                body: JSON.stringify(data)
            });
            if (!res.ok) throw new Error(`HTTP error ${res.status}`);
            return await res.json();
        } catch (err) {
            console.error(`API POST ${endpoint} error:`, err);
            throw err;
        }
    },

    // SSE Real-time Subscription
    initSSE(onEventReceived) {
        if (!window.EventSource) {
            console.warn('EventSource not supported by browser.');
            return;
        }
        const sse = new EventSource('/api/events/stream');
        sse.onmessage = (event) => {
            try {
                const parsed = JSON.parse(event.data);
                if (onEventReceived) onEventReceived(parsed);
            } catch (e) {
                console.error('Error parsing SSE event:', e);
            }
        };
        sse.onerror = (err) => {
            console.warn('SSE connection disrupted, browser will reconnect...', err);
        };
        return sse;
    }
};
