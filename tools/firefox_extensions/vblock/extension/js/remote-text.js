// SPDX-License-Identifier: GPL-3.0-or-later
// vBlock. Share one bounded, anonymous downloader between the background
// page and the filter patch worker. Limit decoded bytes even with gzip.

export const MAX_TEXT_BYTES = 32 * 1024 * 1024;

// Parallel sublists may share one { remaining: MAX_TEXT_BYTES } budget.
export async function fetchTextHTTPS(url, timeoutMs = 30000, signal, budget) {
    const target = new URL(url);
    if ( target.protocol !== 'https:' || target.username || target.password ) {
        throw new TypeError('Expected an HTTPS URL without credentials');
    }
    if ( budget && !(budget.remaining > 0) ) { throw new RangeError('List too large'); }
    const deadline = AbortSignal.timeout(timeoutMs);
    const active = signal ? AbortSignal.any([ signal, deadline ]) : deadline;
    active.throwIfAborted();
    const response = await fetch(target.href, {
        credentials: 'omit',
        redirect: 'error',
        referrerPolicy: 'no-referrer',
        signal: active,
    });
    if ( response.status !== 200 || response.redirected || !response.body ) {
        response.body?.cancel().catch(() => {});
        throw Object.assign(new Error('Unexpected HTTP response'), { status: response.status });
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8', { fatal: true });
    let bytes = 0;
    let text = '';
    try {
        const length = Number(response.headers.get('Content-Length'));
        if ( length > MAX_TEXT_BYTES || (budget && length > budget.remaining) ) {
            throw new RangeError('Response too large');
        }
        for (;;) {
            const { done, value } = await reader.read();
            active.throwIfAborted();
            if ( done ) { return text + decoder.decode(); }
            bytes += value.byteLength;
            if ( bytes > MAX_TEXT_BYTES ) { throw new RangeError('Response too large'); }
            if ( budget ) {
                // Charge before decoding. No await between check and deduction.
                if ( value.byteLength > budget.remaining ) {
                    budget.remaining = 0;
                    throw new RangeError('List too large');
                }
                budget.remaining -= value.byteLength;
            }
            text += decoder.decode(value, { stream: true });
        }
    } catch ( error ) {
        reader.cancel().catch(() => {});
        throw error;
    } finally {
        reader.releaseLock();
    }
}
