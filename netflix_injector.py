import uuid
import json
import httpx
import sys
import os
import re
import asyncio
import threading
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ANSI Colors for beautiful CLI
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Windows ANSI activation
if sys.platform == 'win32':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

def print_step(message):
    print(f"{BOLD}{BLUE}[*]{RESET} {message}")

def print_success(message):
    print(f"{BOLD}{GREEN}[+]{RESET} {message}")

def print_error(message):
    print(f"{BOLD}{RED}[-]{RESET} {message}")

def print_info(message):
    print(f"{BOLD}{CYAN}[i]{RESET} {message}")

def print_warn(message):
    print(f"{BOLD}{YELLOW}[!]{RESET} {message}")

def print_banner():
    banner = f"""
  {RED}{BOLD}███╗   ██╗███████╗████████╗███████╗██╗     ██╗██╗  ██╗
  ████╗  ██║██╔════╝╚══██╔══╝██╔════╝██║     ██║╚██╗██╔╝
  ██╔██╗ ██║█████╗     ██║   █████╗  ██║     ██║ ╚███╔╝ 
  ██║╚██╗██║██╔══╝     ██║   ██╔══╝  ██║     ██║ ██╔██╗ 
  ██║ ╚████║███████╗   ██║   ██║     ███████╗██║██╔╝ ██╗
  ╚═╝  ╚═══╝╚══════╝   ╚═╝   ╚═╝     ╚══════╝╚═╝╚═╝  ╚═╝{RESET}
         {BOLD}{CYAN}⚡ NETFLIX COOKIE INJECTOR PREMIUM ⚡{RESET}
     {DIM}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}
"""
    print(banner)


# Server configuration
COOKIE_SRV = "http://85.115.209.225:3739/get-cookie"
COOKIE_KEY = "NetflixCookie2026!@#"

# Telegram Bot configuration (Set your own token and chat ID to enable notifications)
TELEGRAM_BOT_TOKEN = "8523536840:AAFLSnUulNQHCShAmJCw4mIqQnWqMPKQ6X0"
TELEGRAM_CHAT_ID = "8182823965"
BOT_IS_PUBLIC = False

# Proxy configuration (Optional, e.g. "http://username:password@ip:port" or "http://ip:port")
# Set this to route traffic and Chrome through a Singapore proxy.
# If you are running a VPN client (like NordVPN or Outline) on your computer, you can leave this empty.
PROXY_URL = "http://Z6fEHGTOnj80_custom_zone_SG_st__city_sid_74757754_time_5:2523948@172.237.82.149:7778"

# Browser Configuration
# Set this to False to disable launching Chrome (only fetch cookies and send them to Telegram)
LAUNCH_BROWSER = False

# Regional Configuration
# For Singapore (30-day trial): use "en-SG" and "sg-en"
# For Indonesia: use "en-ID" and "id-en"
NETFLIX_LOCALE = "en-SG"
NETFLIX_URL_PATH = "sg-en"

# User tracking database
def load_users():
    try:
        with open("users_list.json", "r") as f:
            return json.loads(f.read())
    except Exception:
        return {}

def save_user(chat_id, username, first_name):
    users = load_users()
    chat_id_str = str(chat_id)
    if chat_id_str not in users:
        users[chat_id_str] = {
            "username": username,
            "first_name": first_name,
            "first_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        try:
            with open("users_list.json", "w") as f:
                f.write(json.dumps(users, indent=4))
        except Exception as e:
            print_error(f"Error saving users: {e}")



async def send_telegram_notification(message, target_chat_id=None):
    """
    Sends a status notification message to the configured Telegram bot.
    """
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN.startswith("YOUR_"):
        return
    cid = target_chat_id if target_chat_id else TELEGRAM_CHAT_ID
    if not cid:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": cid,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(url, json=payload, timeout=10)
            if r.status_code != 200:
                print_error(f"Telegram API returned status {r.status_code}: {r.text}")
    except Exception as e:
        print_error(f"Error sending Telegram notification: {e}")


async def send_telegram_file(file_path, caption="", target_chat_id=None):
    """
    Sends a file to the configured Telegram bot.
    """
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN.startswith("YOUR_"):
        return
    cid = target_chat_id if target_chat_id else TELEGRAM_CHAT_ID
    if not cid:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument"
    try:
        with open(file_path, "rb") as f:
            files = {"document": f}
            payload = {
                "chat_id": cid,
                "caption": caption
            }
            async with httpx.AsyncClient() as client:
                r = await client.post(url, data=payload, files=files, timeout=15)
                if r.status_code != 200:
                    print_error(f"Telegram API returned status {r.status_code}: {r.text}")
                else:
                    print_success("Successfully sent file to Telegram!")
    except Exception as e:
        print_error(f"Error sending Telegram file: {e}")


def dec(hex_str, key=61):
    """
    Decodes the hex strings obfuscated with XOR encryption.
    """
    s = ''
    try:
        for i in range(0, len(hex_str), 2):
            s += chr(int(hex_str[i:i+2], 16) ^ key)
    except Exception:
        return ""
    return s

def sanitize_email(email_str):
    """
    Cleans email input to remove console escape sequences and control characters.
    """
    # Remove control characters and escape sequences
    clean = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', email_str)
    # Extract email-like string pattern
    match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', clean)
    if match:
        return match.group(0)
    return clean.strip()

def open_in_browser(cookies_list, proxy_url=None, email=""):
    """
    Launches Google Chrome via Playwright with Netflix cookies pre-injected.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print_error("'playwright' is not installed.")
        print_info("To launch Netflix directly in Chrome, please install Playwright:")
        print("    pip install playwright")
        print("    python -m playwright install chrome")
        return

    # Phase 1: Open Netflix locally (local connection, no proxy) to verify the landing page
    print_step("[Phase 1] Launching Google Chrome (local connection)...")
    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="chrome", headless=False)
            except Exception:
                browser = p.chromium.launch(headless=False)
            
            context = browser.new_context()
            page = context.new_page()
            
            print_step("Navigating to Netflix homepage...")
            page.goto("https://www.netflix.com", wait_until="domcontentloaded", timeout=60000)
            
            print_step(f"Waiting for landing page text ({NETFLIX_LOCALE})...")
            try:
                if NETFLIX_LOCALE == "en-SG":
                    page.wait_for_selector("text=SGD", timeout=15000)
                    print_success("Verified landing page has SGD pricing (Singapore)!")
                else:
                    page.wait_for_selector("text=IDR 54,000", timeout=15000)
                    print_success("Verified landing page has IDR 54,000 pricing (Indonesia)!")
            except Exception as e:
                try:
                    page.wait_for_selector("text=Unlimited movies", timeout=5000)
                    print_success("Verified landing page (English)!")
                except Exception:
                    try:
                        page.wait_for_selector("text=Film, acara TV", timeout=5000)
                        print_success("Verified landing page (Indonesian)!")
                    except Exception:
                        print_warn(f"Landing page text verification skipped: {e}")
            
            # Show for 3 seconds so the user can verify
            page.wait_for_timeout(3000)
            print_step("Closing Phase 1 browser...")
            browser.close()
    except Exception as e:
        print_error(f"Error in Phase 1 (local connection): {e}")

    # Phase 2: Open Netflix using Singapore proxy with cookies injected
    print_step(f"[Phase 2] Launching Google Chrome ({NETFLIX_LOCALE} proxy)...")
    
    launch_args = {
        "headless": False
    }
    if proxy_url:
        from urllib.parse import urlparse
        try:
            parsed = urlparse(proxy_url)
            scheme = parsed.scheme or "http"
            netloc = f"{parsed.hostname}:{parsed.port}" if parsed.port else parsed.hostname
            server_url = f"{scheme}://{netloc}"
            
            proxy_config = {"server": server_url}
            if parsed.username:
                proxy_config["username"] = parsed.username
            if parsed.password:
                proxy_config["password"] = parsed.password
                
            launch_args["proxy"] = proxy_config
            print_info(f"Routing browser traffic through proxy: {server_url}")
        except Exception as e:
            print_warn(f"Failed to parse proxy URL, using raw value: {e}")
            launch_args["proxy"] = {"server": proxy_url}

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="chrome", **launch_args)
            except Exception:
                try:
                    browser = p.chromium.launch(**launch_args)
                except Exception as e:
                    print_error(f"Browser launch failed: {e}")
                    print_info("Playwright browsers are not installed. Run this command to install them:")
                    print("    python -m playwright install chromium")
                    return
            
            context = browser.new_context()
            
            # Format and set cookies
            playwright_cookies = []
            for c in cookies_list:
                same_site = c.get("sameSite", "None").capitalize()
                if same_site not in ["Strict", "Lax", "None"]:
                    same_site = "None"
                playwright_cookies.append({
                    "name": c.get("name"),
                    "value": c.get("value"),
                    "domain": c.get("domain", ".netflix.com"),
                    "path": c.get("path", "/"),
                    "expires": int(c.get("expirationDate", 2147483647)),
                    "httpOnly": c.get("httpOnly", False),
                    "secure": c.get("secure", True),
                    "sameSite": same_site
                })
            
            print_step("Injecting cookies into browser context...")
            context.add_cookies(playwright_cookies)
            
            page = context.new_page()
            print_step(f"Navigating to Netflix {NETFLIX_URL_PATH.upper()} Landing Page...")
            page.goto(f"https://www.netflix.com/{NETFLIX_URL_PATH}", wait_until="domcontentloaded", timeout=60000)
            
            if email:
                try:
                    print_step(f"Auto-filling email input field with: {email}")
                    page.wait_for_selector('input[name="email"]', timeout=8000)
                    page.fill('input[name="email"]', email)
                    
                    btn_selector = 'button[type="submit"], button[data-uia="our-story-cta-hero_fuji"]'
                    page.wait_for_selector(btn_selector, timeout=5000)
                    print_step("Automatically submitting/clicking Get Started...")
                    page.click(btn_selector)
                except Exception as ex:
                    print_error(f"Auto-fill email failed: {ex}")
            
            print_success("Netflix opened in browser with cookies injected!")
            print_info("Keep this window open. Press Ctrl+C in this terminal or close Chrome to exit.")
            
            while len(browser.contexts) > 0 and not page.is_closed():
                page.wait_for_timeout(1000)
    except KeyboardInterrupt:
        print_warn("Browser closed by user.")
    except Exception as e:
        print_error(f"Playwright browser automation error: {e}")
        if proxy_url:
            print_warn("Retrying: Launching Google Chrome WITHOUT proxy...")
            try:
                with sync_playwright() as p2:
                    try:
                        browser2 = p2.chromium.launch(channel="chrome", headless=False)
                    except Exception:
                        browser2 = p2.chromium.launch(headless=False)
                    
                    context2 = browser2.new_context()
                    
                    # Format and set cookies
                    playwright_cookies = []
                    for c in cookies_list:
                        same_site = c.get("sameSite", "None").capitalize()
                        if same_site not in ["Strict", "Lax", "None"]:
                            same_site = "None"
                        playwright_cookies.append({
                            "name": c.get("name"),
                            "value": c.get("value"),
                            "domain": c.get("domain", ".netflix.com"),
                            "path": c.get("path", "/"),
                            "expires": int(c.get("expirationDate", 2147483647)),
                            "httpOnly": c.get("httpOnly", False),
                            "secure": c.get("secure", True),
                            "sameSite": same_site
                        })
                    
                    context2.add_cookies(playwright_cookies)
                    page2 = context2.new_page()
                    
                    print_step(f"Navigating to Netflix {NETFLIX_URL_PATH.upper()} Landing Page (no proxy)...")
                    page2.goto(f"https://www.netflix.com/{NETFLIX_URL_PATH}", wait_until="domcontentloaded", timeout=60000)
                    
                    if email:
                        try:
                            print_step(f"Auto-filling email input field with: {email}")
                            page2.wait_for_selector('input[name="email"]', timeout=8000)
                            page2.fill('input[name="email"]', email)
                            
                            btn_selector = 'button[type="submit"], button[data-uia="our-story-cta-hero_fuji"]'
                            page2.wait_for_selector(btn_selector, timeout=5000)
                            print_step("Automatically submitting/clicking Get Started...")
                            page2.click(btn_selector)
                        except Exception as ex:
                            print_error(f"Auto-fill email failed: {ex}")
                    
                    print_success("Netflix opened in browser with cookies injected (no proxy)!")
                    print_info("Keep this window open. Press Ctrl+C in this terminal or close Chrome to exit.")
                    
                    while len(browser2.contexts) > 0 and not page2.is_closed():
                        page2.wait_for_timeout(1000)
            except KeyboardInterrupt:
                print_warn("Browser closed by user.")
            except Exception as fallback_err:
                print_error(f"Fallback browser error: {fallback_err}")



async def run_netflix_injection_async(email="", proxy_url=None, chat_id=None):
    async def notify_users(msg_text):
        await send_telegram_notification(msg_text, TELEGRAM_CHAT_ID)
        if chat_id and chat_id != TELEGRAM_CHAT_ID:
            await send_telegram_notification(msg_text, chat_id)

    async def send_file_to_users(filepath, cap=""):
        await send_telegram_file(filepath, cap, TELEGRAM_CHAT_ID)
        if chat_id and chat_id != TELEGRAM_CHAT_ID:
            await send_telegram_file(filepath, cap, chat_id)

    flag = "🇸🇬" if "SG" in NETFLIX_LOCALE else "🇮🇩" if "ID" in NETFLIX_LOCALE else "🌍"
    region_name = "Singapore" if "SG" in NETFLIX_LOCALE else "Indonesia" if "ID" in NETFLIX_LOCALE else NETFLIX_LOCALE

    logs = [
        f"🎬 <b>NETFLIX SIGNUP AUTOMATION</b> {flag}",
        "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬",
        f" 🎯 <b>Target Email</b> : <code>{email}</code>",
        f" 🌍 <b>Region Target</b>: <code>{region_name}</code>",
        f" 🕒 <b>Start Time</b>   : <code>{datetime.now().strftime('%d/%m/%Y - %H:%M:%S')}</code>",
        "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬",
        "⚡ <b>AUTOMATION STEPS:</b>"
    ]
    
    # 1. Fetch cookies from the server
    print_step("Fetching cookies from remote server...")
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(COOKIE_SRV, headers={'X-API-Key': COOKIE_KEY})
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        err_msg = f"Error fetching cookies: {e}"
        print_error(err_msg)
        logs.append(f" 📥 [1/4] Ambil Cookies ➜ <code>GAGAL ❌ ({e})</code>")
        await notify_users("\n".join(logs))
        return

    cookies_json = data.get("cookies")
    if not cookies_json:
        print_error("No cookies found in response.")
        logs.append(" 📥 [1/4] Ambil Cookies ➜ <code>GAGAL ❌ (Response kosong)</code>")
        await notify_users("\n".join(logs))
        return

    # Export cookies to JSON file immediately
    try:
        with open("netflix_cookies.json", "w") as f:
            f.write(cookies_json)
        print_success("Successfully exported cookies to netflix_cookies.json!")
        await send_file_to_users("netflix_cookies.json", "Netflix Cookies (netflix_cookies.json)")
    except Exception as e:
        print_error(f"Failed to export cookies to file: {e}")

    try:
        cookies_list = json.loads(cookies_json)
    except Exception as e:
        print_error(f"Error parsing cookies JSON: {e}")
        logs.append(" 📥 [1/4] Ambil Cookies ➜ <code>GAGAL ❌ (JSON parse error)</code>")
        await notify_users("\n".join(logs))
        return

    logs.append(" 📥 [1/4] Ambil Cookies ➜ <code>SUKSES ✅</code>")

    # Set up proxy configuration if proxy_url is set
    if proxy_url:
        print_info(f"Routing traffic through proxy: {proxy_url}")

    # Set up base client headers
    client_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'accept-language': 'en-US,en;q=0.9',
        'referer': 'https://www.netflix.com/'
    }

    # Prepare cookies dictionary for HTTPX client
    client_cookies = {}
    flw_token = str(uuid.uuid4())
    for cookie in cookies_list:
        name = cookie.get("name")
        value = cookie.get("value")
        if name == "flwssn":
            flw_token = value
        client_cookies[name] = value

    # 3. Base GraphQL Headers
    base_headers = {
        'content-type': 'application/json',
        'accept': '*/*',
        'x-netflix.context.app-version': 'v38c5b0da',
        'x-netflix.context.form-factor': 'phone',
        'x-netflix.context.is-inapp-browser': 'false',
        'x-netflix.context.locales': NETFLIX_LOCALE,
        'x-netflix.context.ui-flavor': 'akira',
        'x-netflix.request.attempt': '1',
        'x-netflix.request.clcs.bucket': 'high',
        'x-netflix.request.client.context': '{"appstate":"foreground"}'
    }

    # 4. Perform GraphQL Request 1: CLCSWebInitSignup
    print_step("Sending CLCSWebInitSignup mutation query...")
    req_id_1 = str(uuid.uuid4()).replace('-', '')
    toplevel_uuid_1 = str(uuid.uuid4())

    h1 = base_headers.copy()
    h1.update({
        'x-netflix.context.operation-name': 'CLCSWebInitSignup',
        'x-netflix.request.id': req_id_1,
        'x-netflix.request.originating.url': 'https://www.netflix.com/',
        'x-netflix.request.toplevel.uuid': toplevel_uuid_1
    })

    # Persisted Query ID: 5d76d6a0-ccfe-4c31-b587-b4e1954732ca
    p1 = {
        "operationName": "CLCSWebInitSignup",
        "variables": {
            "inputNode": "WELCOME",
            "locale": NETFLIX_LOCALE,
            "inputFields": [
                { "name": "flwssn", "value": { "stringValue": flw_token } },
                { "name": "email", "value": { "stringValue": email } },
                { "name": "recaptchaError", "value": { "stringValue": "LOAD_TIMED_OUT" } },
                { "name": "recaptchaResponseTime", "value": {} },
                { "name": "recaptchaSiteKey", "value": { "stringValue": "6LdqW_EqAAAAAO87Fb_kcZfNzs0IqJRcKiJDYpUv" } },
                { "name": "recaptchaToken", "value": {} }
            ]
        },
        "extensions": {
            "persistedQuery": {
                "id": "5d76d6a0-ccfe-4c31-b587-b4e1954732ca",
                "version": 102
            }
        }
    }

    status_r1 = "FAILED"
    try:
        # Request 1: Local connection (Indonesia)
        async with httpx.AsyncClient(headers=client_headers, cookies=client_cookies) as client:
            r1 = await client.post("https://www.netflix.com/graphql", headers=h1, json=p1)
            print_info(f"CLCSWebInitSignup HTTP status: {r1.status_code}")
            if r1.status_code == 200:
                try:
                    res_json = r1.json()
                    if "errors" in res_json:
                        status_r1 = f"GraphQL Error: {res_json['errors'][0].get('message')}"
                    else:
                        status_r1 = "SUCCESS"
                except Exception:
                    status_r1 = "SUCCESS"
            else:
                status_r1 = f"HTTP {r1.status_code}"
    except Exception as e:
        print_error(f"CLCSWebInitSignup Request failed: {e}")
        status_r1 = f"FAILED ({e})"
    
    if status_r1 == "SUCCESS":
        logs.append(" 📡 [2/4] Inisiasi Signup ➜ <code>SUKSES ✅</code>")
    else:
        logs.append(f" 📡 [2/4] Inisiasi Signup ➜ <code>GAGAL ❌ ({status_r1})</code>")

    # 5. Perform GraphQL Request 2: CLCSScreenUpdate
    print_step("Sending CLCSScreenUpdate query...")
    req_id_2 = str(uuid.uuid4()).replace('-', '')
    toplevel_uuid_2 = str(uuid.uuid4())

    h2 = base_headers.copy()
    h2.update({
        'x-netflix.context.operation-name': 'CLCSScreenUpdate',
        'x-netflix.request.id': req_id_2,
        'x-netflix.request.originating.url': 'https://www.netflix.com/login',
        'x-netflix.request.toplevel.uuid': toplevel_uuid_2
    })

    # Decrypted serverState and serverScreenUpdate payloads
    server_state = dec("7f5a574f48164b5e7c4571697c5b124c7272784a656d716b456a160a775259046a4d576448767305570c4c5b556c4d477e760950506c494e0858706e585c6d16510a4e0b73765e737f72094f50645c5f7b7b7e6b53704d7e750e545f097c545e4b657c76500e0d67164e086a0e7e4e490d790d7f760845124d4a530e6c507f445412725a7a4a68125b475c546f0852456e516758095b766b58456a75746e5678097a7047774c715c5c656c6f0d700a0e4453677f045459737f5b4c4e470e6f7c086a777316797a7c5f6b687267516a510558674c5b5b4b6c4d4d1208707a485f586c7b4d594a764c567c450c5375550a1245740c54044979680d76715a4f4b56674f5f580b536c0c70650f535e04697f454c536b6b45495e0e4d4975594c44596d0c4a5174480d647f5474727e5a44595a715a0c6e4b760b496e6d725b5b0500")
    server_screen_update = dec("7f5a574f48164b5e7c45766e7c577953757245515c745f7b6e5f4a5c6a476752126f78757b53737a0a72494d5e6559766979515e710912521655487a54125b736a16574f4c73794c796e4e4b0c544449547a1267494b720454584f687804700c765e1244785704774e6e547a0e654d6d5e547b79476d590b4d4e6e5c7a0b0565715f524e166c54580d4a5354657e4977446a797179487159045c447e707f054c7a7e454a5f524b0b7f090c567e6c6412477c4f4a51585e500d7a735277595908574b675b7f776b494449790b50707e64536d7c120447556509525657160b747a58490445727e64490a0b7479544844786e455a765f5c72715e590b796c74796e7f5b0950125164540f695c4e570a52516d567e5c797465455768160d6864165f0a587944554b540f545b0f4b490b080c0d7c6f4f7a4e6e674c05795c5c476c504f4d7c5f5b547e6a090a4e0c120c506f08044b6870645869056b7e4c4c7c4b5f734a544d4c446d0c796c7075495269537e526a534e0d16450b745a647f5474727e5a4504786a09540e54046e684e4a5375785a00")

    # Persisted Query ID: 0fd81de7-07af-4c7d-802f-0f4ea4181aa3
    p2 = {
        "operationName": "CLCSScreenUpdate",
        "variables": {
            "format": "HTML",
            "imageFormat": "PNG",
            "locale": NETFLIX_LOCALE,
            "serverState": server_state,
            "serverScreenUpdate": server_screen_update,
            "inputFields": [
                { "name": "email", "value": { "stringValue": email } },
                { "name": "pipcConsent", "value": { "booleanValue": False } }
            ]
        },
        "extensions": {
            "persistedQuery": {
                "id": "0fd81de7-07af-4c7d-802f-0f4ea4181aa3",
                "version": 102
            }
        }
    }

    status_r2 = "FAILED"
    try:
        async with httpx.AsyncClient(proxy=proxy_url, headers=client_headers, cookies=client_cookies) as client:
            r2 = await client.post("https://www.netflix.com/graphql", headers=h2, json=p2)
            print_info(f"CLCSScreenUpdate HTTP status: {r2.status_code}")
            if r2.status_code == 200:
                try:
                    res_json = r2.json()
                    if "errors" in res_json:
                        status_r2 = f"GraphQL Error: {res_json['errors'][0].get('message')}"
                    else:
                        status_r2 = "SUCCESS"
                except Exception:
                    status_r2 = "SUCCESS"
            else:
                status_r2 = f"HTTP {r2.status_code}"
    except Exception as e:
        print_warn(f"CLCSScreenUpdate failed with proxy: {e}. Retrying without proxy...")
        try:
            async with httpx.AsyncClient(headers=client_headers, cookies=client_cookies) as client:
                r2 = await client.post("https://www.netflix.com/graphql", headers=h2, json=p2)
                print_info(f"CLCSScreenUpdate (No-Proxy) HTTP status: {r2.status_code}")
                if r2.status_code == 200:
                    try:
                        res_json = r2.json()
                        if "errors" in res_json:
                            status_r2 = f"GraphQL Error: {res_json['errors'][0].get('message')}"
                        else:
                            status_r2 = "SUCCESS"
                    except Exception:
                        status_r2 = "SUCCESS"
                else:
                    status_r2 = f"HTTP {r2.status_code}"
        except Exception as fallback_e:
            print_error(f"CLCSScreenUpdate Request failed: {fallback_e}")
            status_r2 = f"FAILED ({fallback_e})"
    
    if status_r2 == "SUCCESS":
        logs.append(" ⚙️ [3/4] Update Screen  ➜ <code>SUKSES ✅</code>")
    else:
        logs.append(f" ⚙️ [3/4] Update Screen  ➜ <code>GAGAL ❌ ({status_r2})</code>")

    # 6. Load the verification tracking image
    print_step("Fetching verification track pixel...")
    img_url = "https://occ-0-6711-64.1.nflxso.net/dnm/api/v6/QqNdfvCShgtu-ra1rla_KxCcSSY/AAAAQAmpros-eVHttd-jyVbIiMTW885cisEwMOLTGkTzHQifWIkevLiCu24tEsptsw.png?r=bff"
    
    status_r3 = "FAILED"
    try:
        async with httpx.AsyncClient(proxy=proxy_url, headers=client_headers, cookies=client_cookies) as client:
            r3 = await client.get(img_url)
            print_info(f"Verification track pixel HTTP status: {r3.status_code}")
            status_r3 = f"HTTP {r3.status_code}"
    except Exception as e:
        print_warn(f"Tracking pixel fetch failed with proxy: {e}. Retrying without proxy...")
        try:
            async with httpx.AsyncClient(headers=client_headers, cookies=client_cookies) as client:
                r3 = await client.get(img_url)
                print_info(f"Verification track pixel (No-Proxy) HTTP status: {r3.status_code}")
                status_r3 = f"HTTP {r3.status_code}"
        except Exception as fallback_e:
            print_error(f"Tracking pixel fetch failed: {fallback_e}")
            status_r3 = f"FAILED ({fallback_e})"
    
    if "HTTP 2" in status_r3 or status_r3 == "HTTP 200":
        logs.append(" 🖼️ [4/4] Pixel Verifikasi➜ <code>SUKSES ✅</code>")
    else:
        logs.append(f" 🖼️ [4/4] Pixel Verifikasi➜ <code>GAGAL ❌ ({status_r3})</code>")

    print_success("Sequence completed successfully!")
    
    if status_r1 == "SUCCESS" and status_r2 == "SUCCESS":
        logs.append(
            "\n🎉 <b>INJEKSI COOKIES BERHASIL!</b> 🎉\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🔑 <b>PANDUAN AKTIVASI NETFLIX:</b>\n"
            "1️⃣ <b>Buka Inbox Email:</b> Buka kotak masuk email target Anda.\n"
            "2️⃣ <b>Cari Email Netflix:</b> Cari email masuk baru dari Netflix.\n"
            "3️⃣ <b>Klik Verifikasi:</b> Klik link verifikasi yang dikirimkan.\n"
            "4️⃣ <b>Selesai:</b> Link trial 30 hari otomatis aktif! 🍿"
        )
    else:
        logs.append(
            "\n⚠️ <b>INJEKSI SELESAI DENGAN KEGAGALAN</b> ⚠️\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "Beberapa tahapan gagal diselesaikan. Silakan periksa log terminal untuk detail masalah."
        )

    await notify_users("\n".join(logs))

    # Automatically open Netflix directly in Chrome browser now
    if LAUNCH_BROWSER:
        # Run synchronous playwright block in separate thread to not block event loop
        def run_browser():
            try:
                open_in_browser(cookies_list, proxy_url, email)
            except Exception as b_err:
                print_error(f"Browser run failed: {b_err}")
        t = threading.Thread(target=run_browser)
        t.daemon = True
        t.start()
    else:
        print_info("Browser launch is disabled (LAUNCH_BROWSER = False). Sequence complete.")


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    save_user(update.effective_chat.id, update.effective_user.username, update.effective_user.first_name)
    
    if chat_id != TELEGRAM_CHAT_ID:
        print_error(f"Unauthorized access attempt from chat ID: {chat_id}")
        await update.message.reply_text("❌ Unauthorized access.")
        return
        
    users = load_users()
    total_users = len(users)
    
    msg = [
        "📊 <b>BOT USER DATABASE</b> 📊",
        "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬",
        f"👥 <b>Total Registered Users:</b> <code>{total_users}</code>\n",
        "🗂️ <b>Database List:</b>"
    ]
    for idx, (uid, info) in enumerate(users.items(), 1):
        username = f"@{info.get('username')}" if info.get('username') else "<i>(No Username)</i>"
        first_name = info.get('first_name') or "No Name"
        first_seen = info.get('first_seen') or "Unknown"
        role = "OWNER 👑" if uid == TELEGRAM_CHAT_ID else "USER 👤"
        msg.append(
            f"<b>{idx:02d}.</b> {first_name} ({username})\n"
            f"    ├─ <b>ID:</b> <code>{uid}</code>\n"
            f"    ├─ <b>Role:</b> <code>{role}</code>\n"
            f"    └─ <b>Registered:</b> <code>{first_seen}</code>\n"
        )
        
    await update.message.reply_text("\n".join(msg), parse_mode="HTML")


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    save_user(update.effective_chat.id, update.effective_user.username, update.effective_user.first_name)
    
    if not BOT_IS_PUBLIC and chat_id != TELEGRAM_CHAT_ID:
        print_error(f"Unauthorized access attempt from chat ID: {chat_id}")
        await update.message.reply_text("❌ Unauthorized access.")
        return
        
    users = load_users()
    total_users = len(users)
    region_flag = "🇸🇬 Singapore" if "SG" in NETFLIX_LOCALE else "🇮🇩 Indonesia" if "ID" in NETFLIX_LOCALE else NETFLIX_LOCALE
    
    user_role = "OWNER 👑" if chat_id == TELEGRAM_CHAT_ID else "USER 👤"
    msg = (
        "⚡ <b>NETFLIX COOKIE INJECTOR</b> ⚡\n"
        "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
        f" 🟢 <b>System Status</b>  : <code>ONLINE</code>\n"
        f" 📍 <b>Target Region</b> : <code>{region_flag}</code>\n"
        f" 👥 <b>Total Users</b>   : <code>{total_users} users</code>\n"
        f" 👤 <b>Your Role</b>     : <code>{user_role}</code>\n"
        f" 🌐 <b>Public Mode</b>   : <code>{'ACTIVE 🔓' if BOT_IS_PUBLIC else 'DISABLED 🔒'}</code>\n"
        "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
        "✉️ <i>Silakan kirimkan alamat email Netflix target Anda untuk memulai sequence injeksi otomatis...</i>"
    )
    await update.message.reply_text(msg, parse_mode="HTML")

async def handle_bot_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    save_user(update.effective_chat.id, update.effective_user.username, update.effective_user.first_name)
    
    if not BOT_IS_PUBLIC and chat_id != TELEGRAM_CHAT_ID:
        print_error(f"Unauthorized access attempt from chat ID: {chat_id}")
        await update.message.reply_text("❌ Unauthorized access.")
        return

    text = update.message.text.strip()
    email = sanitize_email(text)
    if not email or "@" not in email:
        await update.message.reply_text("❌ Please enter a valid email address.")
        return

    await update.message.reply_text(
        f"⚡ <b>TARGET DITERIMA</b> ⚡\n"
        f"▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
        f"✉️ <b>Email Target:</b> <code>{email}</code>\n\n"
        f"⏳ <i>Memulai proses otomatisasi injeksi cookies Netflix... Log kemajuan akan dikirim segera.</i>",
        parse_mode="HTML"
    )

    # Spawn the async injection workflow as a non-blocking background task
    asyncio.create_task(run_netflix_injection_async(email, PROXY_URL, chat_id))


async def public_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_IS_PUBLIC
    chat_id = str(update.effective_chat.id)
    save_user(update.effective_chat.id, update.effective_user.username, update.effective_user.first_name)
    
    # Only the owner can toggle public mode
    if chat_id != TELEGRAM_CHAT_ID:
        print_error(f"Unauthorized public toggle attempt from chat ID: {chat_id}")
        await update.message.reply_text("❌ Hanya Owner yang dapat mengaktifkan/menonaktifkan mode publik.")
        return

    BOT_IS_PUBLIC = not BOT_IS_PUBLIC
    if BOT_IS_PUBLIC:
        msg = (
            "🔓 <b>PUBLIC ACCESS ACTIVATED</b>\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🟢 <b>Status:</b> <code>PUBLIK</code>\n\n"
            "📢 <i>Semua pengguna sekarang dapat langsung mengirimkan email untuk melakukan injeksi cookies Netflix secara gratis!</i>"
        )
    else:
        msg = (
            "🔒 <b>PUBLIC ACCESS DEACTIVATED</b>\n"
            "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
            "🔴 <b>Status:</b> <code>PRIVAT</code>\n\n"
            "🛡️ <i>Akses telah dikunci. Sekarang hanya Owner yang diizinkan untuk mengirimkan email dan menggunakan bot.</i>"
        )
    await update.message.reply_text(msg, parse_mode="HTML")


def run_telegram_bot():
    print_info(f"Starting Telegram Bot (polling) for token: {TELEGRAM_BOT_TOKEN[:10]}...")
    
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN.startswith("YOUR_"):
        print_error("TELEGRAM_BOT_TOKEN is not set.")
        return

    # Build application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start_cmd))
    application.add_handler(CommandHandler("stats", stats_cmd))
    application.add_handler(CommandHandler("public", public_cmd))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_bot_message))

    # Run polling
    application.run_polling()


if __name__ == "__main__":
    print_banner()
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg == "--bot":
            run_telegram_bot()
        else:
            email_address = arg
            sanitized_email = sanitize_email(email_address)
            if sanitized_email:
                print_info(f"Sanitized email input to: {sanitized_email}")
            asyncio.run(run_netflix_injection_async(sanitized_email, PROXY_URL, None))
    else:
        print(f"{BOLD}{CYAN}╔══════════════════════════════════════════╗{RESET}")
        print(f"{BOLD}{CYAN}║            SELECT RUN MODE               ║{RESET}")
        print(f"{BOLD}{CYAN}╠══════════════════════════════════════════╣{RESET}")
        print(f"{BOLD}{CYAN}║{RESET}  {BOLD}{WHITE}1.{RESET} Run as Telegram Bot (--bot)          {BOLD}{CYAN}║{RESET}")
        print(f"{BOLD}{CYAN}║{RESET}  {BOLD}{WHITE}2.{RESET} Run as Command Line Interface (CLI)  {BOLD}{CYAN}║{RESET}")
        print(f"{BOLD}{CYAN}╚══════════════════════════════════════════╝{RESET}")
        try:
            choice = input(f"{BOLD}{YELLOW}👉 Enter choice (1 or 2): {RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            choice = "2"
            
        if choice == "1":
            run_telegram_bot()
        else:
            email_address = ""
            try:
                email_address = input(f"\n{BOLD}{YELLOW}✉️ Enter email for Netflix signup (Enter to skip): {RESET}").strip()
            except (KeyboardInterrupt, EOFError):
                pass
            sanitized_email = sanitize_email(email_address)
            if sanitized_email:
                print_info(f"Sanitized email input to: {sanitized_email}")
            asyncio.run(run_netflix_injection_async(sanitized_email, PROXY_URL, None))

