"""
Anti-bot stealth techniques, human behavior simulation, and modal handling.
"""
import asyncio
import logging
import random
import time
from typing import Optional

logger = logging.getLogger("instagram_downloader")

# Comprehensive script injected before any page scripts load
STEALTH_INIT_SCRIPT = """
(() => {
    // 1. Mask navigator.webdriver
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined,
        configurable: true
    });

    // 2. Realistic window.chrome object
    if (!window.chrome) {
        window.chrome = {};
    }
    window.chrome.runtime = {
        PlatformOs: { MAC: 'mac', WIN: 'win', ANDROID: 'android', CROS: 'cros', LINUX: 'linux', OPENBSD: 'openbsd' },
        PlatformArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        PlatformNaclArch: { ARM: 'arm', X86_32: 'x86-32', X86_64: 'x86-64' },
        onMessage: { addListener: () => {} },
        sendMessage: () => {}
    };

    // 3. Realistic navigator.plugins & mimeTypes
    const fakePlugins = [
        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: '' },
        { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' }
    ];
    Object.defineProperty(navigator, 'plugins', {
        get: () => fakePlugins,
        configurable: true
    });
    Object.defineProperty(navigator, 'languages', {
        get: () => ['en-US', 'en'],
        configurable: true
    });
    Object.defineProperty(navigator, 'hardwareConcurrency', {
        get: () => 8,
        configurable: true
    });
    Object.defineProperty(navigator, 'deviceMemory', {
        get: () => 8,
        configurable: true
    });

    // 4. WebGL Vendor spoofing
    const getParameter = WebGLRenderingContext.prototype.getParameter;
    WebGLRenderingContext.prototype.getParameter = function(parameter) {
        if (parameter === 37445) { // UNMASKED_VENDOR_WEBGL
            return 'Intel Inc.';
        }
        if (parameter === 37446) { // UNMASKED_RENDERER_WEBGL
            return 'Intel Iris OpenGL Engine';
        }
        return getParameter.apply(this, arguments);
    };

    // 5. Mock notification permissions
    const originalQuery = window.navigator.permissions ? window.navigator.permissions.query : null;
    if (originalQuery) {
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
    }
})();
"""

def random_delay(min_s: float, max_s: float):
    """
    Synchronous humanized delay with natural variance.
    """
    delay = random.uniform(min_s, max_s)
    time.sleep(delay)

async def async_random_delay(min_s: float, max_s: float):
    """
    Asynchronous humanized delay with natural variance.
    """
    delay = random.uniform(min_s, max_s)
    await asyncio.sleep(delay)

async def simulate_human_viewing_playwright(page, min_watch: float = 1.5, max_watch: float = 3.5):
    """
    Simulates a human viewer on the reel page:
    - Moves mouse randomly
    - Gently scrolls down a few pixels
    - Waits for the natural duration of viewing
    - Dismisses any login/cookies prompt if visible
    """
    try:
        # Move mouse slightly
        x = random.randint(300, 700)
        y = random.randint(200, 500)
        await page.mouse.move(x, y, steps=5)
        
        # Small scroll
        await page.mouse.wheel(0, random.randint(50, 150))
        await async_random_delay(0.3, 0.7)
        await page.mouse.wheel(0, -random.randint(20, 80))

        # Dismiss modal/dialog if present
        await page.evaluate("""() => {
            const elements = document.querySelectorAll('div[role="dialog"] button, button[type="button"], div[role="button"]');
            for (const el of elements) {
                const txt = (el.innerText || el.getAttribute('aria-label') || '').toLowerCase();
                if (txt.includes('close') || txt.includes('not now') || txt.includes('cancel')) {
                    if (typeof el.click === 'function') {
                        el.click();
                    } else {
                        el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                    }
                    break;
                }
            }
        }""")

        # Watch delay
        await async_random_delay(min_watch, max_watch)
    except Exception as e:
        logger.debug(f"Human simulation exception (ignorable): {e}")

def simulate_human_viewing_selenium(driver, min_watch: float = 1.5, max_watch: float = 3.5):
    """
    Simulates human viewer in Selenium.
    """
    try:
        # Small scroll
        scroll_amt = random.randint(50, 150)
        driver.execute_script(f"window.scrollBy(0, {scroll_amt});")
        time.sleep(random.uniform(0.3, 0.6))
        driver.execute_script(f"window.scrollBy(0, {-random.randint(20, 50)});")

        # Dismiss modal if present
        driver.execute_script("""
            const elements = document.querySelectorAll('div[role="dialog"] button, button[type="button"], div[role="button"]');
            for (const el of elements) {
                const txt = (el.innerText || el.getAttribute('aria-label') || '').toLowerCase();
                if (txt.includes('close') || txt.includes('not now') || txt.includes('cancel')) {
                    if (typeof el.click === 'function') {
                        el.click();
                    } else {
                        el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                    }
                    break;
                }
            }
        """)
        random_delay(min_watch, max_watch)
    except Exception as e:
        logger.debug(f"Selenium human simulation exception (ignorable): {e}")
