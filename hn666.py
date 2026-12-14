import argparse
import ctypes
import ctypes.wintypes as wt
import os
import random
import re
import subprocess
import sys
import time
# ---------------------------------------------------------------------------
# psutil (tự cài nếu thiếu) - từ h.py
# ---------------------------------------------------------------------------
try:
    import psutil
except ImportError:
    print("[*] Chưa có psutil, đang tự động cài...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
    import psutil
    print("[OK] Đã cài xong psutil.")

# ---------------------------------------------------------------------------
# Bật ANSI escape trên Windows (virtual terminal processing)
# ---------------------------------------------------------------------------
def _enable_ansi():
    if os.name != 'nt':
        return True
    try:
        os.system('')
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        handle = kernel32.GetStdHandle(-11)
        if handle == -1:
            return False
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        if not kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING):
            return False
        return True
    except Exception:
        return False

ANSI_OK = _enable_ansi()

if ANSI_OK:
    GREEN   = "\033[92m"
    GREEN_D = "\033[32m"
    CYAN    = "\033[96m"
    YELLOW  = "\033[93m"
    RED     = "\033[91m"
    MAGENTA = "\033[95m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RESET   = "\033[0m"
else:
    GREEN = GREEN_D = CYAN = YELLOW = RED = MAGENTA = BOLD = DIM = RESET = ""


# ==================== REMOTE CONTROL ====================
import socket, uuid, threading, urllib.request, json as _json

ADMIN_BASE = "https://hieunguyxn.pythonanywhere.com"

def _get_device_id():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".hn666_device")
    if os.path.exists(path):
        return open(path).read().strip()
    did = str(uuid.uuid4())
    with open(path, "w") as f:
        f.write(did)
    return did

DEVICE_ID = _get_device_id()
DEVICE_NAME = socket.gethostname()

def check_remote_state():
    """Trả về True nếu được phép chạy, False nếu bị tắt từ xa."""
    try:
        with urllib.request.urlopen(ADMIN_BASE + "/hn666/status/", timeout=5) as r:
            return _json.loads(r.read().decode()).get("active", True)
    except Exception:
        return True

def send_heartbeat():
    data = _json.dumps({"device_id": DEVICE_ID, "name": DEVICE_NAME}).encode()
    req = urllib.request.Request(
        ADMIN_BASE + "/hn666/heartbeat/", data=data,
        headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass

def heartbeat_loop():
    while True:
        send_heartbeat()
        time.sleep(45)

def start_heartbeat():
    threading.Thread(target=heartbeat_loop, daemon=True).start()
# ---------------------------------------------------------------------------
# Hằng số
# ---------------------------------------------------------------------------
THREAD_SUSPEND_RESUME = 0x0002

# ---------------------------------------------------------------------------
# Bind API
# ---------------------------------------------------------------------------
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
shl = ctypes.WinDLL('shell32', use_last_error=True)

k32.OpenThread.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
k32.OpenThread.restype = wt.HANDLE
k32.SuspendThread.argtypes = (wt.HANDLE,)
k32.SuspendThread.restype = wt.DWORD
k32.CloseHandle.argtypes = (wt.HANDLE,)
k32.CloseHandle.restype = wt.BOOL

shl.IsUserAnAdmin.restype = wt.BOOL
shl.ShellExecuteW.argtypes = (wt.HWND, wt.LPCWSTR, wt.LPCWSTR,
                              wt.LPCWSTR, wt.LPCWSTR, ctypes.c_int)
shl.ShellExecuteW.restype = wt.HINSTANCE

# ---------------------------------------------------------------------------
# Output helper - hacker real style
# ---------------------------------------------------------------------------
def _ts():
    """Timestamp kiểu syslog."""
    return time.strftime("%H:%M:%S")

def _hex(n, width=8):
    return f"0x{n & 0xFFFFFFFF:0{width}X}"

def _rand_hex(n=8):
    return "".join(random.choice("0123456789abcdef") for _ in range(n))

def _log(level, msg, color=GREEN, extra=""):
    """Log kiểu syslog: [HH:MM:SS] [LEVEL] msg extra"""
    lvl_color = {
        "INFO": CYAN, "OK": GREEN, "WARN": YELLOW,
        "ERR": RED, "EXEC": MAGENTA, "PROC": GREEN_D,
    }.get(level, GREEN)
    print(f"  {DIM}[{_ts()}]{RESET} {lvl_color}[{level:<4}]{RESET} {color}{msg}{RESET}{extra}")
    sys.stdout.flush()

def confirm(msg):
    try:
        return input(f"  {RED}{BOLD}[hn666@control]{RESET} {CYAN}{msg}{RESET} {YELLOW}[y/N]{RESET} ").strip().lower() in ('y', 'yes')
    except EOFError:
        return False

# ---------------------------------------------------------------------------
# Hiệu ứng virus takeover - hacker real terminal
# ---------------------------------------------------------------------------

HACKER_BANNER = r"""
    ╔══════════════════════════════════════════════════════════════════════╗
    ║          [ H N 6 6 6  -  B Y P A S S N E T C L I E N T ]             ║
    ║                                                                      ║
    ║           by: HN666                                                  ║
    ║           support: MM12                                              ║
    ╚══════════════════════════════════════════════════════════════════════╝
"""

def _typewriter(text, color=GREEN, delay=0.02):
    for ch in text:
        sys.stdout.write(color + ch + RESET)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def _progress_bar(label, duration=0.6, width=30, color=GREEN):
    steps = width
    for i in range(steps + 1):
        filled = int(width * i / steps)
        bar = "█" * filled + "░" * (width - filled)
        pct = int(100 * i / steps)
        sys.stdout.write(f"\r  {DIM}[{_ts()}]{RESET} {color}[EXEC]{RESET} {label} [{bar}] {pct:3d}%")
        sys.stdout.flush()
        time.sleep(duration / steps)
    print()


def _fake_decrypt(text, duration=1.0, color=GREEN):
    n = len(text)
    start = time.monotonic()
    while time.monotonic() - start < duration:
        progress = int(n * (time.monotonic() - start) / duration)
        out = []
        for i, ch in enumerate(text):
            if i < progress or ch == " ":
                out.append(ch)
            else:
                out.append(random.choice("0123456789ABCDEF!@#$%^&*"))
        sys.stdout.write("\r  " + color + "".join(out) + RESET)
        sys.stdout.flush()
        time.sleep(0.03)
    sys.stdout.write("\r  " + color + text + RESET + "\n")
    sys.stdout.flush()


def virus_takeover_effect():
    print()
    print(YELLOW + BOLD + HACKER_BANNER + RESET)
    time.sleep(0.3)

    _log("INFO", f"session id={_rand_hex(12)} established", CYAN)
    _log("INFO", f"remote host=hn666.c2.local port=31337 proto=tcp", CYAN)
    _log("EXEC", f"shellcode injected at {_hex(random.randint(0x10000000, 0x7FFFFFFF))}", MAGENTA)
    time.sleep(0.2)

    _progress_bar("Bypass UAC       ", 0.5)
    _progress_bar("Escalate SYSTEM  ", 0.5)
    _progress_bar("Disable Shutdown ", 0.5)
    _progress_bar("Inject Payload   ", 0.5)
    _progress_bar("Suspend Threads  ", 0.5)
    _progress_bar("Establish Persist", 0.5)
    _progress_bar("Wipe Traces      ", 0.5)

    print()
    _fake_decrypt(">> TARGET LOCKED : HN666 OWNS THIS SYSTEM <<", 0.8, GREEN)
    _fake_decrypt(">> ACCESS LEVEL : ROOT / SYSTEM / ADMIN <<", 0.6, CYAN)

    print()
    print(RED + BOLD + "  ╔══════════════════════════════════════════════════╗" + RESET)
    print(RED + BOLD + "  ║   !!! SYSTEM HAS BEEN COMPROMISED BY HN666 !!!   ║" + RESET)
    print(RED + BOLD + "  ╚══════════════════════════════════════════════════╝" + RESET)
    time.sleep(0.2)

    _typewriter("  >> CONTROL TRANSFERRED. EXECUTING. <<", GREEN, 0.015)
    print()


def virus_prompt():
    print("\n" + CYAN + "  ┌──────────────────────────────────────────────────────────┐" + RESET)
    print(CYAN + "  │  [ HN666 ]  SYSTEM BREACH MODE : TARGET SELECTION        │" + RESET)
    print(CYAN + "  └──────────────────────────────────────────────────────────┘" + RESET)
    try:
        raw = input(CYAN + "   root@hn666:~# target> " + RESET).strip()
    except EOFError:
        raw = ""

    if not raw:
        raw = "FNetClient"
        print(GREEN + f"   [HN666] default target: {raw}" + RESET)
    return raw

# ---------------------------------------------------------------------------
# Quyền
# ---------------------------------------------------------------------------
def is_admin():
    try:
        return bool(shl.IsUserAnAdmin())
    except Exception:
        return False


def _console_keep_open():
    if sys.stdin.isatty():
        try:
            input("  Nhấn Enter để đóng cửa sổ...")
        except (EOFError, KeyboardInterrupt):
            pass


def self_elevate(argv=None):
    if is_admin():
        return True

    script = os.path.abspath(__file__)
    python = sys.executable or 'python.exe'

    if argv is None:
        argv = sys.argv[1:]
    args = ' '.join(f'"{a}"' for a in argv) if argv else ''

    print()
    print("  HN666...")
    print("  01001000011010010110010101110101010011100110011101110101011110010111100001101110")
    print()

    rc = shl.ShellExecuteW(None, "runas", python, f'"{script}" {args}', None, 1)
    if rc > 32:
        return False
    if rc == 5:
        print("  Bạn đã bấm NO trên hộp thoại UAC.", file=sys.stderr)
    elif rc == 31:
        print(f"  Không tìm thấy '{python}'. Cài lại Python hoặc thêm vào PATH.", file=sys.stderr)
    else:
        print(f"  Không khởi động được tiến trình admin (ShellExecute rc={rc}).", file=sys.stderr)
    return False

# ---------------------------------------------------------------------------
# TẦNG 2 - Xoá SeShutdownPrivilege (giữ nguyên 100% logic)
# ---------------------------------------------------------------------------
def _secedit_path(suffix):
    base = os.path.dirname(os.path.abspath(sys.argv[0] or __file__)) or os.getcwd()
    return os.path.join(base, f'fnet_secpol.{suffix}')

def layer2(assume_yes=False):
    if not assume_yes:
        if not confirm("Kích hoạt giao thức xâm nhập hệ thống?"):
            _log("WARN", "protocol aborted by user, retreating", YELLOW)
            return False

    _log("EXEC", "secedit /export /areas USER_RIGHTS", MAGENTA)
    inf_path    = _secedit_path('inf')
    backup_path = _secedit_path('backup.inf')
    sdb_path    = _secedit_path('sdb')

    r = subprocess.run(['secedit', '/export', '/cfg', inf_path, '/areas', 'USER_RIGHTS'],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(inf_path):
        _log("ERR", f"secedit export failed rc={r.returncode}", RED, f" {DIM}{r.stdout.strip()}{RESET}")
        return False

    with open(inf_path, 'r', encoding='utf-16') as f:
        original = f.read()
    with open(backup_path, 'w', encoding='utf-16') as f:
        f.write(original)
    _log("OK", f"policy backup saved -> {os.path.basename(backup_path)}", GREEN,
         f" {DIM}({len(original)} bytes){RESET}")

    lines = original.splitlines(keepends=True)
    changed = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith('SeShutdownPrivilege'):
            lines[i] = 'SeShutdownPrivilege =\r\n' if ln.endswith('\r\n') else 'SeShutdownPrivilege =\n'
            changed = True
            break
    if not changed:
        _log("WARN", "SeShutdownPrivilege entry not found in policy", YELLOW)
        return False

    with open(inf_path, 'w', encoding='utf-16') as f:
        f.writelines(lines)

    _log("EXEC", "secedit /configure /db sdb /cfg inf", MAGENTA)
    r = subprocess.run(['secedit', '/configure', '/db', sdb_path,
                        '/cfg', inf_path, '/areas', 'USER_RIGHTS'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        _log("ERR", f"secedit configure failed rc={r.returncode}", RED, f" {DIM}{r.stdout.strip()}{RESET}")
        return False
    _log("OK", "SeShutdownPrivilege revoked from security policy", GREEN)
    _log("INFO", "restore via: python hn666.py --restore", CYAN)
    _log("WARN", "changes lost on reboot if C: is frozen", YELLOW)
    return True

def layer2_restore():
    _log("EXEC", "secedit /configure (restore from backup)", MAGENTA)
    backup_path = _secedit_path('backup.inf')
    sdb_path    = _secedit_path('sdb')
    if not os.path.exists(backup_path):
        _log("ERR", f"backup not found: {backup_path}", RED)
        return False
    r = subprocess.run(['secedit', '/configure', '/db', sdb_path,
                        '/cfg', backup_path, '/areas', 'USER_RIGHTS'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        _log("ERR", f"secedit restore failed rc={r.returncode}", RED, f" {DIM}{r.stdout.strip()}{RESET}")
        return False
    _log("OK", "SeShutdownPrivilege restored to original state", GREEN)
    return True

# ---------------------------------------------------------------------------
# h.py - suspend theo tên (giữ nguyên 100% logic)
# ---------------------------------------------------------------------------
def parse_targets(raw: str):
    parts = re.split(r"[,;\s]+", raw.strip())
    targets = []
    seen = set()
    for name in parts:
        if not name:
            continue
        name = name.strip()
        if not name.lower().endswith(".exe"):
            name += ".exe"
        key = name.lower()
        if key not in seen:
            seen.add(key)
            targets.append(name)
    return targets


def suspend_by_name(name):
    name_lower = name.lower()
    found = 0
    suspended = 0

    _log("PROC", f"scanning process list for target='{name}'", GREEN_D)
    print(CYAN + f"  ┌──────────────────────────────────────────────────────────┐" + RESET)
    print(CYAN + f"  │  [ HN666 ]  ĐANG KIỂM SOÁT MỤC TIÊU                      │" + RESET)
    print(CYAN + f"  └──────────────────────────────────────────────────────────┘" + RESET)

    for p in psutil.process_iter(['pid', 'name']):
        try:
            pname = p.info.get('name')
            if not pname or pname.lower() != name_lower:
                continue
            found += 1
            pid = p.info['pid']
            threads = p.threads()
            nthreads = len(threads)
            mem = p.memory_info().rss

            _log("OK", f"target acquired: {pname}", GREEN,
                 f" {DIM}pid={pid} threads={nthreads} rss={mem//1024}KB{RESET}")

            suspended_threads = 0
            last_handle = 0
            for thread in threads:
                handle = k32.OpenThread(
                    THREAD_SUSPEND_RESUME, False, thread.id
                )
                if handle:
                    k32.SuspendThread(handle)
                    k32.CloseHandle(handle)
                    suspended_threads += 1
                    last_handle = handle

            suspended += 1
            _log("EXEC", f"thread suspension complete: {suspended_threads}/{nthreads}", MAGENTA,
                 f" {DIM}pid={pid} handle={_hex(last_handle)}{RESET}")

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            _log("WARN", f"skip pid={p.info.get('pid')}: {e}", YELLOW)
        except Exception as e:
            _log("ERR", f"error pid={p.info.get('pid')}: {e}", RED)

    if found == 0:
        _log("WARN", f"target not found: '{name}'", YELLOW)
    else:
        _log("OK", f"control established over {suspended}/{found} process(es)", GREEN)

    return found, suspended


def elapsed_timer():
    start_time = time.monotonic()
    _log("INFO", "kernel-level control active, press Ctrl+C to detach", CYAN)
    try:
        while True:
            elapsed = int(time.monotonic() - start_time)
            mins, secs = divmod(elapsed, 60)
            line = f"[*] HN666 uptime: {mins:02d}:{secs:02d} "
            sys.stdout.write("\r" + GREEN + line + RESET)
            sys.stdout.flush()
            time.sleep(1)
    except KeyboardInterrupt:
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()
        elapsed = int(time.monotonic() - start_time)
        mins, secs = divmod(elapsed, 60)
        _log("WARN", f"control session ended after {mins:02d}:{secs:02d}", YELLOW)


def run_h_py():
    raw = virus_prompt()

    targets = parse_targets(raw)

    if not targets:
        _log("WARN", "no target provided", YELLOW)
        return

    print(CYAN + "\n  ┌──────────────────────────────────────────────────────────┐" + RESET)
    print(CYAN + "  │  [ HN666 ]  DANH SÁCH MỤC TIÊU MUỐN CHIẾM QUYỀN          │" + RESET)
    print(CYAN + "  └──────────────────────────────────────────────────────────┘" + RESET)
    for i, t in enumerate(targets, 1):
        print(CYAN + f"   {i:02d}. {t:<52}" + RESET)

    virus_takeover_effect()

    total_found = 0
    total_suspended = 0
    results = []

    for t in targets:
        f, s = suspend_by_name(t)
        total_found += f
        total_suspended += s
        results.append((t, f, s))

    if total_suspended > 0:
        print()
        elapsed_timer()
    else:
        _log("WARN", "no process was suspended, skip timer", YELLOW)

# ---------------------------------------------------------------------------
# Main - chạy thẳng: tầng 2 trước, rồi h.py
# ---------------------------------------------------------------------------
def main(argv=None):

    if not check_remote_state():
        print("HN666 off.....")
        return 1
    start_heartbeat()


    p = argparse.ArgumentParser(
        description="Gộp tầng 2 + h.py - chạy thẳng.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    p.add_argument('--restore', action='store_true')
    p.add_argument('--yes', '-y', action='store_true')
    args_after_parse = list(argv) if argv is not None else list(sys.argv[1:])
    args = p.parse_args(args_after_parse)

    if not is_admin():
        relaunched = self_elevate(args_after_parse)
        if not relaunched:
            return 1
        print(CYAN + "  Đã chuyển sang cửa sổ Administrator." + RESET)
        return 0
    if args.restore:
        return 0 if layer2_restore() else 1

    layer2(args.yes)
    run_h_py()

    print(YELLOW + "\n  Viết tool này không có quảng cáo" + RESET)
    print(YELLOW + "  Không có anh, đời em chắc cũng chẳng sao..." + RESET)
    _console_keep_open()
    return 0

if __name__ == '__main__':
    sys.exit(main())