import sys
import os

SETUP_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SETUP_DIR)
sys.path.insert(0, ROOT_DIR)

ICON_PATH = os.path.join(ROOT_DIR, "app", "static", "img", "IVL.ico")

import ctypes
import logging
import subprocess
import threading
import time

# Must match $AppId in setup\pin-setup.ps1
APP_ID = "IVLabels.Components.App"
LOG_PATH = os.path.join(ROOT_DIR, "app.log")

# pythonw.exe has no console, so send anything written to stdout/stderr to the log
if sys.stdout is None or sys.stderr is None:
	log_stream = open(LOG_PATH, "a", buffering=1, encoding="utf-8", errors="replace")
	sys.stdout = sys.stdout or log_stream
	sys.stderr = sys.stderr or log_stream

logging.basicConfig(
	filename=LOG_PATH,
	level=logging.DEBUG,
	format="%(asctime)s %(levelname)s %(message)s"
)

def show_error(message):
	"""Shows a Windows error popup, since there is no console to print to

	@return None Return value of type (None).
	"""
	ctypes.windll.user32.MessageBoxW(None, message, "IV/Labels/Components", 0x10)

try:
	import webview
	import requests
except Exception:
	logging.exception("Startup import failed")
	show_error(f"The app could not start. See {LOG_PATH}")
	sys.exit(1)

def update_start_menu_shortcut():
	"""Creates or refreshes the pinnable Start Menu shortcut

	@return None Return value of type (None).
	"""
	try:
		result = subprocess.run(
			["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
			 os.path.join(SETUP_DIR, "pin-setup.ps1")],
			capture_output=True, text=True, stdin=subprocess.DEVNULL,
			creationflags=subprocess.CREATE_NO_WINDOW
		)
		if result.returncode != 0:
			logging.error("pin-setup.ps1 failed: %s", result.stderr)
	except Exception:
		logging.exception("Could not run pin-setup.ps1")

APP_URL = "http://127.0.0.1:5000/iv_and_build"
STARTUP_TIMEOUT = 90  # seconds

SPLASH_HTML = """
<!DOCTYPE html>
<html>
<body style="margin:0; height:100vh; display:flex; flex-direction:column; align-items:center;
	justify-content:center; font-family:Segoe UI, sans-serif; background:#f4f6f8; color:#333">
	<style>
		.spinner { width:48px; height:48px; border:5px solid #d0d7de; border-top-color:#2563eb;
			border-radius:50%; animation:spin 1s linear infinite }
		@keyframes spin { to { transform:rotate(360deg) } }
	</style>
	<div class="spinner"></div>
	<h2>Starting IV & Labels...</h2>
</body>
</html>
"""

def wait_for_server(server_thread):
	"""Pings the server

	This function just pings the server until it is ready

	@return None Return value of type (None).
	"""
	deadline = time.time() + STARTUP_TIMEOUT
	while time.time() < deadline and server_thread.is_alive():
		try:
			r = requests.get(APP_URL, timeout=10)
			if r.status_code == 200:
				return True
		except:
			pass
		time.sleep(0.1)
	return False

# Start Flask in a thread
def run_flask():
	""" Runs Flask

	This is the function which creates the Flask app using create_app() defined in the app __init__

	@return None Return value of type (None).
	"""
	try:
		start = time.time()
		# Imported here so the splash screen can appear while this loads
		from app import create_app
		app = create_app()
		app.logger.info(f"App created in {time.time() - start:.2f}s")
		print(f"App created in {time.time() - start:.2f}s")
		app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
	except Exception:
		logging.exception("Flask thread crashed")
		print("Flask thread crashed - see app.log")

def load_app(window):
	"""Starts Flask, then swaps the splash screen for the app once it is ready

	@return None Return value of type (None).
	"""
	server_thread = threading.Thread(target=run_flask, daemon=True)
	server_thread.start()
	if wait_for_server(server_thread):
		window.load_url(APP_URL)
	else:
		show_error(f"The server never came up. See {LOG_PATH}")
		window.destroy()

def main():
	""" Main function

	This is the true entry point to the app. Opens a pywebview window showing a splash screen,
	then loads the app into it once the Flask server is up.

	@return None Return value of type (None).
	"""
	# Tells Windows this window belongs to our shortcut, not to pythonw.exe
	ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
	threading.Thread(target=update_start_menu_shortcut, daemon=True).start()

	# Disable automatic DevTools popup
	webview.settings['OPEN_DEVTOOLS_IN_DEBUG'] = False

	window = webview.create_window("IV/Labels/Components", html=SPLASH_HTML, maximized=True)
	webview.start(load_app, window, debug=True, icon=ICON_PATH)

if __name__ == "__main__":
	main()