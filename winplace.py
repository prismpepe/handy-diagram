"""ウィンドウの位置を、前回の場所へ戻し、画面（作業領域）からはみ出さないようにする。

大きさだけを戻して位置を戻さないと、既定の中央に置かれたウィンドウの下端が、画面の下からはみ出すことがある
（前回、高いウィンドウで終えたとき）。ここでは、座標をすべて実際の画素（物理ピクセル）で扱い、
表示できた時点で、ウィンドウのあるモニターの作業領域（タスクバーを除いた範囲）に収める。
どこかで失敗しても、位置を直さないだけで、アプリの動作には影響しない。
"""
import os


def fit_into(rect, work):
    """rect=(左, 上, 幅, 高さ) を、work=(左, 上, 右, 下) の中に収める。大きすぎれば縮め、はみ出せばずらす。
    戻り値は (左, 上, 幅, 高さ)。"""
    x, y, w, h = rect
    wl, wt, wr, wb = work
    w, h = min(w, wr - wl), min(h, wb - wt)
    x = min(max(x, wl), wr - w)
    y = min(max(y, wt), wb - h)
    return (x, y, w, h)


def visible_enough(rect, screen, need_w=120, need_h=60):
    """保存した位置のウィンドウが、画面（すべてのモニターを含む範囲 (左, 上, 右, 下)）の中に、十分見えるか。
    モニターを外したあとなどに、画面の外へ出てしまうのを防ぐ。"""
    if screen is None:
        return False
    x, y, w, h = rect
    sl, st, sr, sb = screen
    return min(x + w, sr) - max(x, sl) >= min(need_w, w) and min(y + h, sb) - max(y, st) >= min(need_h, h)


def virtual_screen():
    """すべてのモニターを含む範囲 (左, 上, 右, 下)。分からなければ None。"""
    if os.name != "nt":
        return None
    try:
        import ctypes
        u = ctypes.windll.user32
        l, t, w, h = u.GetSystemMetrics(76), u.GetSystemMetrics(77), u.GetSystemMetrics(78), u.GetSystemMetrics(79)
        return (l, t, l + w, t + h)
    except Exception:
        return None


def _user32():
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    u.MonitorFromWindow.restype = wintypes.HANDLE
    u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    return u, wintypes


def window_rect(hwnd):
    """(左, 上, 幅, 高さ)。取れなければ None。"""
    try:
        import ctypes
        u, wt = _user32()
        r = wt.RECT()
        if not u.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
        return (r.left, r.top, r.right - r.left, r.bottom - r.top)
    except Exception:
        return None


def work_area(hwnd):
    """ウィンドウのあるモニターの作業領域 (左, 上, 右, 下)。取れなければ None。"""
    try:
        import ctypes
        u, wt = _user32()

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]

        mon = u.MonitorFromWindow(hwnd, 2)                  # MONITOR_DEFAULTTONEAREST
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not mon or not u.GetMonitorInfoW(mon, ctypes.byref(info)):
            return None
        r = info.rcWork
        return (r.left, r.top, r.right, r.bottom)
    except Exception:
        return None


def set_rect(hwnd, rect):
    try:
        u, _ = _user32()
        x, y, w, h = rect
        return bool(u.SetWindowPos(hwnd, None, int(x), int(y), int(w), int(h), 0x0004 | 0x0010))      # Z 順を変えない・活性化しない
    except Exception:
        return False


def restore(window, saved, maximized):
    """表示できた時点で呼ぶ。前回の位置へ戻し（画面の中に見えるときだけ）、作業領域からはみ出していれば収める。
    saved=(x, y) は、前回保存した実際の画素の位置、なければ None。最大化して開くときは、何もしない。"""
    if maximized:
        return
    try:
        hwnd = window.native.Handle.ToInt32()
    except Exception:
        return
    cur = window_rect(hwnd)
    if not cur:
        return
    if saved:
        want = (saved[0], saved[1], cur[2], cur[3])
        if visible_enough(want, virtual_screen()):
            if set_rect(hwnd, want):
                cur = window_rect(hwnd) or want
    work = work_area(hwnd)
    if work:
        fit = fit_into(cur, work)
        if fit != cur:
            set_rect(hwnd, fit)
