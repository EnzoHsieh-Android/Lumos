# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_wall_clock:擋「拿牆鐘時間當門檻判快慢」的測試。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 牆鐘:實際經過的時間。機器忙時它會把排隊等 CPU 的時間也算進去,程式沒變慢也會紅。
# 量快慢改用 _cpu_now()(CPU 時間);測逾時、等待機制本身的可以留牆鐘,但要在比較式同一行或緊接的上一行寫:
#   # wall-ok 逾時 正常<秒數> 壞了<秒數>:理由       正常時大約幾秒、機制壞掉時會等多久;門檻要離兩邊都夠遠,數字由守衛核對
#   # wall-ok 時刻:理由                             比的是「某個時間點對不對」,不是用了多久
# 盤點與每處的選擇寫在圖譜 Verification/2026-12-25_測試牆鐘門檻盤點。
# ruff: noqa: F821
import ast
import re

_WALL_CLOCKS = ("time", "monotonic", "perf_counter", "time_ns", "monotonic_ns", "perf_counter_ns")
_WALL_OK_RE = re.compile(r"# wall-ok (?:逾時 正常([0-9.]+) 壞了([0-9.]+)|時刻):[ ]*(.*)$")


class _WallFn:
    """巢狀函式:kind 是它回傳值的種類。"""

    def __init__(self, kind):
        self.kind = kind


class _WallScan:
    """單一份原文的掃描狀態。值的種類:"dur" 經過秒數、"now" 某個時刻、{位置: 種類} 元組、("seq", 種類) 清單或字典、_WallFn 回傳那種值的巢狀函式、None 跟時間無關。"""

    def __init__(self, src, tree, returns, alias=(), bare=()):
        self.lines = src.split("\n")
        self.alias = {"time", *alias}       # 別的分檔在最外層匯入的名字這裡也用得到(整套共用一個命名空間)
        self.bare = set(bare)
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                self.alias |= {a.asname for a in n.names if a.name == "time" and a.asname}
            elif isinstance(n, ast.ImportFrom) and n.module == "time":
                self.bare |= {a.asname or a.name for a in n.names if a.name in _WALL_CLOCKS}
        self.returns = returns      # 最外層的函式名 → 回傳值的種類(各分檔共用一份;巢狀的只記在外層那支的變數表,不跟別支同名的混在一起)

    def clock(self, n):
        f = n.func
        if isinstance(f, ast.Name):
            return f.id in self.bare
        if not isinstance(f, ast.Attribute) or f.attr not in _WALL_CLOCKS:
            return False
        v = f.value
        if isinstance(v, ast.Call):
            return isinstance(v.func, ast.Name) and v.func.id == "__import__"
        return (v.id if isinstance(v, ast.Name) else v.attr if isinstance(v, ast.Attribute) else "") in self.alias

    @staticmethod
    def flat(k):
        if isinstance(k, dict):
            ks = [_WallScan.flat(x) for x in k.values()]
            return "dur" if "dur" in ks else "now" if "now" in ks else None
        return _WallScan.flat(k[1]) if isinstance(k, tuple) else None if isinstance(k, _WallFn) else k

    def kind(self, e, env):
        kind, flat = self.kind, self.flat
        if isinstance(e, ast.Name):
            return env.get(e.id)
        if isinstance(e, ast.Call):
            if self.clock(e):
                return "now"
            if isinstance(e.func, ast.Name):
                name = e.func.id
                if isinstance(env.get(name), _WallFn):
                    return env[name].kind
                if name in self.returns:
                    return self.returns[name]
                if name == "dict":
                    return {w.arg: v for w in e.keywords for v in [kind(w.value, env)] if v} or None
                if name in ("min", "max") and len(e.args) == 1:
                    k = kind(e.args[0], env)
                    return k[1] if isinstance(k, tuple) else k
                if name in ("min", "max", "abs", "round", "float", "int", "sum"):
                    ks = [flat(kind(a, env)) for a in e.args]
                    return "dur" if "dur" in ks else "now" if "now" in ks else None
            return None
        if isinstance(e, ast.BinOp):
            left, right = flat(kind(e.left, env)), flat(kind(e.right, env))
            if isinstance(e.op, ast.Sub) and "now" in (left, right) and "dur" not in (left, right) and not isinstance(e.right, ast.Constant):
                return "dur"
            return "dur" if "dur" == left == right else (left if left == "now" or right is None else right) if left or right else None
        if isinstance(e, ast.Subscript):
            k = kind(e.value, env)
            if isinstance(k, dict):
                return k.get(e.slice.value) if isinstance(e.slice, ast.Constant) else flat(k)
            return k[1] if isinstance(k, tuple) else None
        if isinstance(e, (ast.Tuple, ast.List)):
            got = {i: k for i, x in enumerate(e.elts) for k in [kind(x, env)] if k}
            return got or None
        if isinstance(e, (ast.GeneratorExp, ast.ListComp)):
            env = dict(env)
            for g in e.generators:
                self.bind(env, g.target, self.item(kind(g.iter, env)))
            k = kind(e.elt, env)
            return ("seq", k) if k else None
        if isinstance(e, ast.Dict):
            return {k.value if isinstance(k, ast.Constant) else i: v for i, (k, x) in enumerate(zip(e.keys, e.values)) for v in [kind(x, env)] if v} or None
        if isinstance(e, ast.NamedExpr):
            return kind(e.value, env)
        if isinstance(e, ast.IfExp):
            return kind(e.body, env) or kind(e.orelse, env)
        return None

    @staticmethod
    def item(k):
        """走訪一個值會拿到的東西的種類。"""
        if isinstance(k, tuple):
            return k[1]
        return next(iter(k.values())) if isinstance(k, dict) else None

    def bind(self, env, target, k):
        if isinstance(target, ast.Name):
            env[target.id] = k
        elif isinstance(target, (ast.Tuple, ast.List)):
            for i, t in enumerate(target.elts):
                self.bind(env, t, k.get(i) if isinstance(k, dict) else k[1] if isinstance(k, tuple) else None)
        elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and k:
            env[target.value.id] = ("seq", k)

    def assign(self, env, target, value, aug):
        """一次指定。先擺 None 再補值的寫法(含 a, b = None, e):保留先前認得的種類。"""
        if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
            for t, v in zip(target.elts, value.elts):
                self.assign(env, t, v, aug)
            return
        if isinstance(value, ast.Constant) and value.value is None:
            return
        k = self.kind(value, env)
        if k or not aug:
            self.bind(env, target, k)

    def walk(self, fn, found, outer=None):
        """照原始碼順序走一支函式:記變數的種類、收比較式;外層的變數巢狀函式也看得到。"""
        env, shared = dict(outer or {}), set()      # shared:用 nonlocal 講明是外層的名字

        def visit(n, poll=False, checked=False):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.walk(n, found, env)
                return
            if isinstance(n, ast.While):
                visit(n.test, True, checked)
                for x in n.body + n.orelse:
                    visit(x)
                return
            if isinstance(n, ast.Nonlocal):
                shared.update(n.names)
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):      # not 秒數 > 5 就是上限
                checked = False
            if isinstance(n, ast.Compare) and not poll:
                self.compare(n, env, checked, found, fn)
            if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and n.value is not None:
                visit(n.value, poll, checked)
                for t in n.targets if isinstance(n, ast.Assign) else [n.target]:
                    self.assign(env, t, n.value, isinstance(n, ast.AugAssign))
                return
            if isinstance(n, (ast.For, ast.AsyncFor)):
                self.bind(env, n.target, self.item(self.kind(n.iter, env)))
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and f.attr in ("append", "extend") and isinstance(f.value, ast.Name) and n.args:
                    k = self.kind(n.args[0], env)
                    if k:
                        env[f.value.id] = ("seq", k if f.attr == "append" else self.item(k))
                checked = checked or (isinstance(f, ast.Name) and f.id == "check")
            if isinstance(n, ast.Return) and n.value is not None:
                k = self.kind(n.value, env)
                if k and self.flat(k):
                    if outer is None:
                        self.returns[fn.name] = k
                    else:
                        outer[fn.name] = _WallFn(k)
            for c in ast.iter_child_nodes(n):
                visit(c, poll, checked)

        for st in fn.body:
            visit(st)
        if outer is not None:       # 巢狀函式(多半是執行緒)動到的外層變數帶回去;它自己的參數與區域變數不帶
            own = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {n.arg for n in ast.walk(fn.args) if isinstance(n, ast.arg)}
            outer.update({name: k for name, k in env.items() if k and not isinstance(k, _WallFn) and name not in own - shared})

    def compare(self, n, env, checked, found, fn):
        sides = [n.left, *n.comparators]
        for a, op, b in zip(sides, n.ops, sides[1:]):
            if isinstance(op, (ast.Gt, ast.GtE)):
                a, b = b, a
            elif not isinstance(op, (ast.Lt, ast.LtE)):
                continue
            small, big = self.flat(self.kind(a, env)), self.flat(self.kind(b, env))
            late = small == "now" == big and checked and isinstance(b, ast.BinOp)          # check(…, 現在 < 開始 + 5)
            if small == "dur" or late or (big == "dur" and not checked):
                lim = b if small == "dur" else a
                found[n.lineno, n.col_offset] = (fn.name, n.lineno, float(lim.value) if isinstance(lim, ast.Constant) else None, self.note(n))
                return

    def note(self, n):
        """比較式所在的行(或往下到這個比較式結尾),或緊接在上面的整行註解。"""
        for ln in [*range(n.lineno, n.end_lineno + 1), n.lineno - 1]:
            text = self.lines[ln - 1]
            m = _WALL_OK_RE.search(text)
            if m and (ln >= n.lineno or text.lstrip().startswith("#")):
                return m.groups()
        return None


def _wall_scan(src):
    """一份原文裡拿牆鐘時間當上限的比較式:[(函式名, 行號, 上限是常數就是那個數、不然 None, 註解的三格或 None)]。
    照每個分檔開頭的版權行切開再剖析:十幾萬行一次剖析要三十幾秒(剖析時間比行數漲得快),切開只要幾秒。"""
    returns, found, tops, words, done, at = {}, {}, [], {}, {}, 0
    parts = [(p, ast.parse(p)) for p in re.split(r"(?m)^(?=# SPDX-FileCopyrightText)", src)]
    top = _WallScan("", ast.Module([n for _p, t in parts for n in t.body if isinstance(n, (ast.Import, ast.ImportFrom))], []), {})
    for part, tree in parts:
        s = _WallScan(part, tree, returns, top.alias, top.bare)
        fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        for f in fns:
            words[f] = set(re.findall(r"\w+(?=\()", "\n".join(s.lines[f.lineno - 1:f.end_lineno])))
        tops += [(f, s, at) for f in fns]
        at += part.count("\n")
    bare = {x for _f, s, _at in tops for x in s.bare}      # from time import monotonic as 別名:叫它的函式裡看不到原名
    while True:                  # 直接讀鐘的先走;走完又多認得幾支「回傳秒數」的小工具,就再走叫到它們的那幾支
        known = set(returns) | set(_WALL_CLOCKS) | bare
        todo = [t for t in tops if done.get(t[0], set()) != words[t[0]] & known]
        if not todo:
            return [found[k] for k in sorted(found)]
        for f, s, at in todo:
            done[f], got = words[f] & known, {}
            s.walk(f, got)
            found.update({(ln + at, col): (r[0], ln + at, *r[2:]) for (ln, col), r in got.items()})


def _wall_problems(src):
    """整份原文裡不合規矩的牆鐘門檻:[(函式名, 那一行的原文, 哪裡不對)]。"""
    out, lines = [], src.split("\n")
    for fn, ln, lim, note in _wall_scan(src):
        why = ""
        if note is None:
            why = "拿牆鐘時間當門檻:量快慢請改用 _cpu_now(),測逾時或等待機制請加 # wall-ok 註解"
        elif len(note[2].strip()) < 6:
            why = "wall-ok 註解沒寫理由"
        elif note[0] is not None:
            ok, bad = float(note[0]), float(note[1])
            at = lim if lim is not None else ok * 3
            if at < ok * 3 and at < ok + 3:
                why = f"門檻 {at:g} 秒離正常的 {ok:g} 秒太近,機器一忙就會誤報(至少 3 倍,或多 3 秒)"
            elif bad < at * 1.5:
                why = f"壞掉時的 {bad:g} 秒離門檻 {at:g} 秒太近,分不出來(至少 1.5 倍);把壞掉時要等的時間拉長"
        if why:
            out.append((fn, lines[ln - 1].strip(), why))
    return out


def t_wall_clock_guard():
    """整套測試裡不准有「拿牆鐘時間當門檻判快慢」的寫法;測逾時機制的要附理由,而且門檻離正常與壞掉兩邊都夠遠。
    應抓到的錯:新寫的測試量 time.monotonic() 差距判「幾秒內跑完」,機器一忙就誤報紅。
    ★認不出的寫法★(只能靠人看):寫在字串裡、交給子程序跑的計時;只用 subprocess 的 timeout= 當快慢門檻;把時間差寫進檔案再讀回來比;存進物件的屬性、當參數傳進別的函式再比。"""
    src = _suite_text()
    found = _wall_scan(src)
    check("★前置★ 掃得到整套裡既有的牆鐘門檻(都有註解的那些)", len(found) > 40, len(found))
    bad = _wall_problems(src)
    check("整套測試沒有不合規矩的牆鐘門檻", not bad, "\n" + "\n".join(f"    {fn}:{why}\n      {line[:160]}" for fn, line, why in bad))


def t_wall_clock_guard_cases():
    """守衛自己認不認得出來:每種寫法各一段小程式,左邊要抓、右邊不抓。判準來源:盤點時整套裡實際出現過的寫法。"""
    pre = "import time\nimport time as _t\nfrom time import monotonic\n"
    hit = {
        "兩次讀鐘相減": "def f():\n    t0 = time.monotonic()\n    g()\n    check('x', time.monotonic() - t0 < 5)\n",
        "先存進變數、鏈式比較": "def f():\n    t0 = _t.time()\n    g()\n    dt = _t.time() - t0\n    check('x', ok and 0 <= dt < 5)\n",
        "反過來寫(上限在左邊)": "def f():\n    t0 = time.perf_counter()\n    check('x', 5 > time.perf_counter() - t0)\n",
        "from time import 的名字": "def f():\n    t0 = monotonic()\n    check('x', monotonic() - t0 <= 5)\n",
        "現在跟開始加幾秒比": "def f():\n    t0 = time.time()\n    g()\n    check('x', time.time() < t0 + 5)\n",
        "經過小工具回傳的元組": "def run():\n    t0 = time.time()\n    return 1, time.time() - t0\n\n\ndef f():\n    rc, took = run()\n    check('x', rc == 1 and took < 5)\n",
        "收進清單再取最大": "def f():\n    ts = []\n    for _ in range(3):\n        t0 = time.time()\n        ts.append(time.time() - t0)\n    check('x', max(ts) < 5)\n",
        "超過就丟錯": "def f():\n    t0 = time.time()\n    g()\n    if time.time() - t0 > 5:\n        raise RuntimeError('慢')\n",
        "兩段牆鐘比倍數": "def f():\n    t0 = time.time()\n    a = time.time() - t0\n    t1 = time.time()\n    b = time.time() - t1\n    check('x', b < a * 9)\n",
        "例外那條路先擺 None": "def f():\n    t0 = time.time()\n    try:\n        d = time.time() - t0\n        e = None\n    except ValueError as x:\n        d, e = None, x\n    check('x', d < 5)\n",
        "取元組、清單的第幾個": "def f():\n    t0 = time.time()\n    got = (1, time.time() - t0)\n    check('x', got[1] < 5)\n",
        "用變數當鍵收進字典": "def f():\n    d = {}\n    for k in 'ab':\n        t0 = time.time()\n        d[k] = time.time() - t0\n    check('x', d['a'] < 5)\n",
        "走訪收好的秒數": "def f():\n    t0 = time.time()\n    ts = [time.time() - t0]\n    for d in ts:\n        check('x', d < 5)\n",
        "推導式收集再取最小": "def f():\n    t0 = time.time()\n    ts = [time.time() - t0]\n    check('x', min(d for d in ts) < 5)\n",
        "條件式二選一": "def f():\n    t0 = time.time()\n    d = None if g() else time.time() - t0\n    check('x', d < 5)\n",
        "絕對值": "def f():\n    t0 = time.time()\n    check('x', abs(t0 - time.time()) < 5)\n",
        "累加": "def f():\n    n = 0\n    t0 = time.time()\n    n += time.time() - t0\n    check('x', n < 5)\n",
        "成對指定": "def f():\n    t0, n = time.time(), 0\n    check('x', time.time() - t0 < 5)\n",
        "模組屬性上的 time": "def f():\n    t0 = m.time.monotonic()\n    check('x', m.time.monotonic() - t0 < 5)\n",
        "臨時匯入": "def f():\n    t0 = __import__('time').time()\n    check('x', __import__('time').time() - t0 < 5)\n",
        "巢狀小工具回傳秒數": "def f():\n    def run():\n        t0 = time.time()\n        return time.time() - t0\n    check('x', run() < 5)\n",
        "巢狀函式比外層的開始時刻": "def f():\n    t0 = time.time()\n\n    def late():\n        check('x', time.time() - t0 < 5)\n    late()\n",
        "小工具寫在用它的人後面": "def f():\n    check('x', run() < 5)\n\n\ndef run():\n    t0 = time.time()\n    return time.time() - t0\n",
        "先加再減才是秒數": "def f():\n    t0 = time.time()\n    left = t0 + 9 - time.time()\n    check('x', left < 5)\n",
        "收進字典字面值": "def f():\n    t0 = time.time()\n    got = {'rc': 0, 'secs': time.time() - t0}\n    check('x', got['secs'] < 5)\n",
        "收進 dict()": "def f():\n    t0 = time.time()\n    got = dict(rc=0, secs=time.time() - t0)\n    check('x', got['secs'] < 5)\n",
        "執行緒往外層的清單加": "def f():\n    ts = []\n\n    def one():\n        t0 = time.time()\n        ts.append(time.time() - t0)\n    one()\n    check('x', max(ts) < 5)\n",
        "nonlocal 寫回外層": "def f():\n    d = 0\n\n    def one():\n        nonlocal d\n        t0 = time.time()\n        d = time.time() - t0\n    one()\n    check('x', d < 5)\n",
        "執行緒按位置寫進外層的清單": "def f():\n    res = [0]\n\n    def one():\n        t0 = time.time()\n        res[0] = time.time() - t0\n    one()\n    check('x', res[0] < 5)\n",
        "執行緒整批加進外層的清單": "def f():\n    ts = []\n\n    def one():\n        t0 = time.time()\n        ts.extend([time.time() - t0])\n    one()\n    check('x', max(ts) < 5)\n",
        "用 not 反過來寫": "def f():\n    t0 = time.time()\n    d = time.time() - t0\n    check('x', not d > 5)\n",
        "邊算邊存": "def f():\n    t0 = time.time()\n    check('x', (d := time.time() - t0) < 5, d)\n",
        "註解寫在別的行": "def f():\n    # wall-ok 時刻:這一行不是緊接在比較式上面\n    t0 = time.time()\n    check('x', time.time() - t0 < 5)\n",
    }
    for name, body in hit.items():
        check(f"要抓:{name}", len(_wall_problems(pre + body)) == 1, _wall_problems(pre + body))
    miss = {
        "CPU 時間": "def f():\n    t0 = _cpu_now()\n    g()\n    check('x', _cpu_now() - t0 < 5)\n",
        "只比下限(真的有等)": "def f():\n    t0 = time.time()\n    g()\n    check('x', time.time() - t0 >= 1)\n",
        "輪詢等待的迴圈": "def f():\n    t0 = time.time()\n    while time.time() - t0 < 30 and not done():\n        time.sleep(0.1)\n    check('x', done())\n",
        "跟時間無關的比較": "def f():\n    n = count()\n    check('x', n < 5)\n",
        "秒數不當上限,只印出來": "def f():\n    t0 = time.time()\n    d = time.time() - t0\n    check('x', len(rows) < 5, f'{d}')\n",
        "兩個時刻比先後": "def f():\n    a = time.time()\n    b = time.time()\n    check('x', a <= b)\n",
        "剩下的時間不夠就不跑": "def f(end):\n    left = end - 3\n    if left < 1:\n        return\n",
        "變數改裝別的東西": "def f():\n    t0 = time.time()\n    d = time.time() - t0\n    d = count()\n    check('x', d < 5)\n",
        "元組的另一格": "def f():\n    t0 = time.time()\n    n, d = 1, time.time() - t0\n    got = (n, d)\n    check('x', got[0] < 5)\n",
        "字典的另一格": "def f():\n    t0 = time.time()\n    got = {'rc': 0, 'secs': time.time() - t0}\n    check('x', got['rc'] < 5)\n",
        "內層自己的同名清單": "def f():\n    d = count()\n\n    def one():\n        t0 = time.time()\n        d = []\n        d.append(time.time() - t0)\n    one()\n    check('x', d < 5)\n",
        "內層同名的參數": "def f():\n    d = count()\n\n    def one(d):\n        t0 = time.time()\n        d.append(time.time() - t0)\n    one([])\n    check('x', d < 5)\n",
        "讀鐘只當檔案時間用": "def f():\n    now = time.time()\n    os.utime(p, (now - 90, now - 90))\n    check('x', len(rows) < 5)\n",
    }
    for name, body in miss.items():
        check(f"不抓:{name}", _wall_problems(pre + body) == [], _wall_problems(pre + body))
    one = "def f():\n    t0 = time.time()\n    g()\n    # wall-ok {}\n    check('x', time.time() - t0 < 15)\n"
    same = "def f():\n    t0 = time.time()\n    check('x', time.time() - t0 < 15)   # wall-ok 逾時 正常1 壞了30:替身睡 30 秒\n"
    check("註解寫在同一行也認", _wall_problems(pre + same) == [], _wall_problems(pre + same))
    two = "# SPDX-FileCopyrightText: 甲\n" + pre + "\n\n# SPDX-FileCopyrightText: 乙\nimport time\n" + one.replace("    # wall-ok {}\n", "")
    got = _wall_scan(two)
    check("兩份分檔接在一起:行號指得到第二份裡的那一行", len(got) == 1 and "- t0 < 15" in two.split("\n")[got[0][1] - 1], got)
    far = "# SPDX-FileCopyrightText: 甲\nimport time as _far\nfrom time import monotonic as _fm\n\n\n# SPDX-FileCopyrightText: 乙\ndef f():\n    t0 = {0}\n    check('x', {0} - t0 < 5)\n"
    check("別的分檔最外層匯入的別名也認(整套共用一個命名空間)", all(len(_wall_scan(far.format(c))) == 1 for c in ("_far.time()", "_fm()")), "")
    twice = "def f():\n    t0 = time.time()\n    d = time.time() - t0\n    check('x', d < 0.5 and d < 15)   # wall-ok 逾時 正常1 壞了30:替身睡 30 秒\n"
    check("同一行兩個上限:各自核對,寬的那個不替窄的過關", len(_wall_problems(pre + twice)) == 1, _wall_problems(pre + twice))
    rel = "def f():\n    t0 = time.time()\n    # wall-ok 逾時 正常1 壞了{}:替身睡很多秒\n    check('x', time.time() - t0 < limit)\n"
    check("上限不是常數:照正常的 3 倍當上限核對", _wall_problems(pre + rel.format("4.5")) == [] and len(_wall_problems(pre + rel.format("4.4"))) == 1, "")
    for name, note, want in (("剛好 3 倍", "逾時 正常5 壞了30:替身睡 30 秒", ""), ("不到 3 倍但多 3 秒", "逾時 正常12 壞了30:替身睡 30 秒", ""),
                             ("兩樣都不到", "逾時 正常12.1 壞了30:替身睡 30 秒", "太近,機器一忙"), ("壞了剛好 1.5 倍", "逾時 正常1 壞了22.5:替身睡這麼久", ""),
                             ("理由 5 個字", "時刻:比收據時間", "沒寫理由"), ("理由 6 個字", "時刻:比收據的時間", ""),
                             ("差距夠大", "逾時 正常1 壞了30:替身睡 30 秒", ""), ("時刻", "時刻:比的是收據寫的時間點", ""),
                             ("沒寫理由", "逾時 正常1 壞了30:", "沒寫理由"), ("離正常太近", "逾時 正常13 壞了60:替身睡 60 秒", "太近,機器一忙"),
                             ("離壞掉太近", "逾時 正常1 壞了20:替身睡 20 秒", "分不出來"), ("少了數字", "逾時:替身睡 30 秒", "拿牆鐘時間當門檻")):
        got = _wall_problems(pre + one.format(note))
        check(f"註解 {name} → {want or '放行'}", (got == []) if not want else (len(got) == 1 and want in got[0][2]), got)


def t_cpu_now_counts_work_not_waiting():
    """_cpu_now 的意思:自己算的、已收掉的子程序(含孫程序)算的都計入;睡覺不計。
    應抓到的錯:只算自己,跑子程序的測試就永遠量到 0、變慢也抓不到;拿牆鐘頂替,機器一忙就灌水。"""
    import time as _t
    if sys.platform == "win32":
        raise _SrcOnly("Windows 沒有 resource 模組,子程序那半量不到")
    burn = "import time\nwhile time.process_time() < 0.5: pass\n"
    t0 = _cpu_now()
    _t.sleep(0.5)
    idle = _cpu_now() - t0
    check("睡 0.5 秒幾乎不算", idle < 0.2, idle)
    t0, end = _cpu_now(), _t.process_time() + 0.3
    while _t.process_time() < end:
        pass
    mine = _cpu_now() - t0
    check("自己忙 0.3 秒算進去", mine >= 0.28, mine)
    t0 = _cpu_now()
    subprocess.run([sys.executable, "-c", burn], check=True)
    child = _cpu_now() - t0
    check("子程序忙 0.5 秒算進去", child >= 0.45, child)
    t0 = _cpu_now()
    subprocess.run([sys.executable, "-c", f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {burn!r}], check=True)"], check=True)
    grand = _cpu_now() - t0
    check("孫程序忙 0.5 秒也算進去", grand >= 0.45, grand)
