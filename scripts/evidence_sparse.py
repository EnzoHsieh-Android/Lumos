#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""審查證據補取:工作樹可以不把 governance/review-reports/ 放到磁碟(git 稀疏取出),要讀寫證據的指令在主程式入口先叫這裡補回來。

為什麼在入口、不在每個讀取點:讀證據的地方有三十幾處,各自寫「缺了怎麼辦」一定會漏,漏的那處就安靜給錯答案
(Projects/審查證據不隨工作區取出_計劃)。這支不匯入主程式:跑 git 與開鎖檔都用主程式傳進來的那一份。
哪支指令要哪些證據,登記在主程式的 EVIDENCE_NEEDS。"""
import contextlib
import fnmatch
import hashlib
import json
import os
import shlex
import time
import unicodedata
from pathlib import Path

ROOT = "governance/review-reports"
LOCK_NAME = "lumos-evidence.lock"
LOCK_WAIT = 60          # 等別的程序補完的上限(秒)
PENDING_NAME = "lumos-evidence.pending"      # 正在補哪幾份;補完才刪。留著=上一次補到一半就斷了


class Unavailable(Exception):
    """證據沒取出而且補不到。訊息直接給人看。"""


def _key(name):
    """比對鍵:不分大小寫、不分 Unicode 寫法。算法同主程式的 _canon_caseless(這支不匯入主程式)。"""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())


def find_root(path):
    """path(可以不存在)往上第一個有 .git 的資料夾;沒有回 None。"""
    p = Path(os.path.abspath(path))
    return next((d for d in (p, *p.parents) if os.path.lexists(d / ".git")), None)


def _git_dir(root):
    p = Path(root) / ".git"
    if p.is_dir():
        return p
    try:
        line = os.fsdecode(p.read_bytes())
    except OSError:
        return None
    # 自己讀、不問 git:沒瘦身的工作樹一次 git 都不開。去尾只去換行(git 讀這個檔也是);目錄名可以以空白結尾,同主程式 _git_line
    return Path(root) / line[len("gitdir: "):].rstrip("\r\n") if line.startswith("gitdir: ") else None


class Tree:
    """一個工作樹裡「版本庫有、磁碟上沒放」的證據。git(root, *args, timeout=, data=) 是主程式的 git 包裝
    (輸出是位元組、掛鉤留下的環境變數已經拿掉),open_lock(path) 回檔案描述子或 None。"""

    def __init__(self, root, git, open_lock):
        self.root, self._git, self._open_lock = Path(root), git, open_lock
        self._hidden = self._present = self._sparse = None
        self._locked = False
        self._git_dir = _git_dir(root)
        self._rules = self._git_dir / "info" / "sparse-checkout" if self._git_dir else None

    @property
    def sparse(self):
        """這棵工作樹開著稀疏取出嗎。規則檔在、設定卻關著的是開過又關掉:檔都在磁碟上,也不能再加範圍。"""
        if self._sparse is None:
            self._sparse = self._rules is not None and self._rules.is_file() and self._config("core.sparseCheckout")
        return self._sparse

    def _run(self, *args, **kw):
        return self._git(self.root, *args, **kw)

    def _config(self, name):
        r = self._run("config", "--type=bool", name)
        if r is None or r.returncode not in (0, 1):            # 1=沒有這個設定;其他是問不到,不能當成沒開
            raise Unavailable(f"問不到 {self.root} 的 git 設定 {name},不知道有沒有證據沒取出。")
        return r.stdout.strip() == b"true"

    def recover(self):
        """上一次補取沒做完(記錄還在)就先補寫完整;做不到丟 Unavailable。每支指令一開始都要叫:半截檔在磁碟上,之後哪一段讀到都不會自己發現。
        補到一半斷掉之後可能有人關掉稀疏取出,所以不看 sparse。"""
        if self._git_dir is not None and not self._locked and os.path.lexists(self._git_dir / PENDING_NAME):
            with self._lock():
                self._finish_half()

    def hidden(self, fresh=False):
        """沒取出的證據路徑(照索引裡的寫法)。沒開過稀疏取出就不開 git;被人刪掉的檔不算(索引沒有那個記號)。"""
        self.recover()
        if not self.sparse:
            return frozenset()
        if self._hidden is None or fresh:
            r = self._run("ls-files", "-t", "-z", "--", ROOT + "/", timeout=60)
            if r is None or r.returncode != 0:
                raise Unavailable(f"問不到 {self.root} 有哪些證據沒取出(git ls-files 失敗)。")
            names = (os.fsdecode(x[2:]) for x in r.stdout.split(b"\0") if x[:2] == b"S ")
            self._hidden = frozenset(n for n in names if not os.path.lexists(self.root / n))
            self._present = None
        return self._hidden

    def has(self, rel, file_only=False):
        """rel(repo 根起算)是不是「版本庫裡有、只是沒取出」的檔,或(file_only 假時)底下有這種檔的資料夾。不補取。"""
        if self._present is None:
            files, dirs = set(), set()
            for p in self.hidden():
                p = unicodedata.normalize("NFC", p)
                files.add(p)
                d = p.rpartition("/")[0]
                while d and d not in dirs:
                    dirs.add(d)
                    d = d.rpartition("/")[0]
            self._present = files, dirs
        rel = unicodedata.normalize("NFC", os.path.normpath(str(rel)))
        return rel in self._present[0] or (not file_only and rel in self._present[1])

    def loop_dirs(self):
        """有檔沒取出的迴圈資料夾名(照索引裡的寫法)。"""
        return {p.split("/")[2] for p in self.hidden() if p.count("/") > 2}

    def mentioned(self, value):
        """value(字串、清單、字典都行)裡提到的證據,回 (迴圈資料夾名集合, 散檔路徑集合)。只認真的沒取出的。
        字串本身是 JSON 就拆開再看:凍結判定檔把帳列原文整行存成字串,中文會是跳脫寫法。"""
        rests, todo = [], [value]
        while todo:
            v = todo.pop()
            if isinstance(v, dict):
                todo += [*v.keys(), *v.values()]
            elif isinstance(v, (list, tuple)):
                todo += v
            elif isinstance(v, str):
                if v[:1] in ("{", "["):
                    try:
                        todo.append(json.loads(v))
                        continue
                    except (ValueError, RecursionError):
                        pass
                rests += _key(v).split(ROOT + "/")[1:]
        loops, files, dirs, loose = set(), set(), {}, {}
        for p in self.hidden() if rests else ():      # 一句都沒提到證據就不去列缺了哪些
            if p.count("/") > 2:
                dirs.setdefault(_key(p.split("/")[2]), set()).add(p.split("/")[2])
            else:
                loose.setdefault(_key(p.split("/")[2]), set()).add(p)
        for rest in rests:
            loops |= _starts(rest, dirs)
            files |= _starts(rest, loose)
        return loops, files

    @contextlib.contextmanager
    def _lock(self):
        with _Lock(self._git_dir / LOCK_NAME, self._open_lock):
            self._locked = True
            try:
                yield
            finally:
                self._locked = False

    def _finish_half(self):
        """上一次(或剛才那次)補取沒做完:寫到一半的檔補寫完整,不然會被當成已經取出、拿殘缺的內容去算。
        記錄裡每一份都確定完整才刪記錄;有一份判不出來就擋下,不跳過(跳過=殘缺的內容從此被當成完整的)。
        不叫 git 取出或比對:那會執行打開的目錄自帶的內容轉換程式(見 Systems/hook信任邊界),索引鎖還在時也做不了。"""
        note = self._git_dir / PENDING_NAME
        try:
            names = json.loads(note.read_text(encoding="utf-8"))
            if not (isinstance(names, list) and all(isinstance(n, str) for n in names)):
                raise ValueError("內容不是檔名清單")
        except FileNotFoundError:
            return
        except (OSError, ValueError) as e:      # 記錄是整份換上去的,壞了就不是這支寫的:不猜是哪幾份,猜錯會動到使用者改短的檔
            raise Unavailable(f"補取證據的記錄讀不了({e}),不知道上次補到哪。\n  先用 git status 看有沒有殘缺的證據檔,處理完刪掉這份記錄再跑一次:{note}") from None
        rows = self._must(self._run("ls-files", "-s", "-z", "--", ROOT + "/", timeout=60), "問不到有哪些證據(git ls-files 失敗),分不出哪些檔只寫了一半")
        ids = {os.fsdecode(n): meta.split()[1].decode() for meta, _, n in (x.partition(b"\t") for x in rows.split(b"\0") if x)}
        try:
            odd = [n for n in names if os.path.lexists(self.root / n) and not self._mend(n, ids.get(n))]
            if not odd:
                note.unlink()
        except OSError as e:
            raise Unavailable(f"上一次補取證據沒做完,寫到一半的檔補不完整:{e}\n  排除之後再跑一次。") from None
        if odd:
            raise Unavailable("上一次補取證據沒做完,這幾份跟版本庫的不一樣,分不出是只寫了一半還是你改過的(都沒動):\n    " + "\n    ".join(map(_show, odd[:10]))
                              + (f"\n    …共 {len(odd)} 份" if len(odd) > 10 else "")
                              + f"\n  只寫了一半的:git -C {shlex.quote(str(self.root))} checkout -- <檔> 取回;你改過的留著。都看過之後刪掉這份記錄再跑一次:{note}")

    def _mend(self, name, oid):
        """磁碟上這一份確定完整(本來就是,或補寫好了)回 True;判不出來回 False、不動它。"""
        p = self.root / name
        # 一層一層問是不是捷徑,不拿真實路徑的字串來比:Windows 的真實路徑全是反斜線、git 的檔名是斜線,永遠不相等
        if oid is None or any(q.is_symlink() or q.is_junction() for q in (p, *p.parents)[:name.count("/") + 1]) or not p.is_file():
            return False
        have = p.read_bytes()
        whole = self._whole(oid, have, name)
        if whole is not None and whole != have:
            p.write_bytes(whole)
        return whole is not None

    def _whole(self, oid, have, name):
        """have 是版本庫那一份的開頭一段(磁碟滿、程序被終止留下的樣子)或整份 → 完整內容;認不出 → None(使用者改過、或取出時有別種內容轉換)。
        取出時可能開著換行轉換,LF 與 CRLF 兩種寫法都認;CRLF 照 git 的轉法,本來就是 CRLF 的不再補。"""
        new = hashlib.sha1 if len(oid) == 40 else hashlib.sha256
        if new(b"blob %d\0" % len(have) + have).hexdigest() == oid:
            return have
        blob = self._must(self._run("cat-file", "blob", oid, timeout=None), f"從版本庫讀不到 {_show(name)},分不出它是不是只寫了一半")
        if blob.startswith(have):
            return blob
        crlf = blob.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return crlf if crlf.startswith(have) else None

    def _must(self, r, what):
        """git 跑成功就回標準輸出,不然擋下。"""
        if r is None or r.returncode != 0:
            raise Unavailable(f"上一次補取證據沒做完:{self.root} {what}。" + _git_said(r))
        return r.stdout

    def _missing(self, loops, files, globs, fresh=True):
        out = set()
        for p in self.hidden(fresh=fresh):
            parts = p.split("/")
            by_glob = len(parts) == 4 and any(fnmatch.fnmatchcase(parts[3], g) for g in globs)
            if p in files or by_glob or (len(parts) > 3 and parts[2] in loops):
                out.add(p)
        return out

    def _outside(self, loops):
        """loops 裡資料夾不在取出範圍的:全新的迴圈、只補過某種檔的迴圈都沒有缺檔,寫出來的檔卻加不進 git。"""
        if not loops:
            return set()
        probe = {f"{ROOT}/{n}/r0-probe.bin": n for n in loops}
        r = self._run("sparse-checkout", "check-rules", "-z", data=b"\0".join(map(os.fsencode, probe)) + b"\0")
        if r is not None and r.returncode == 0:
            inside = {os.fsdecode(x) for x in r.stdout.split(b"\0")}
            return {n for p, n in probe.items() if p not in inside}
        # 舊版 git 沒有 check-rules:看規則檔有沒有指名這個資料夾(沒指名就加,加了就會有)。目錄模式指名上層就涵蓋下層,
        # 再加也不會多寫一行;「!/上層/*/」那種是只取上層直屬的檔,不算涵蓋
        have = {ln.rstrip("/") for ln in self._rules.read_text(encoding="utf-8", errors="surrogateescape").splitlines()}
        if self._config("core.sparseCheckoutCone") and any(f"/{d}" in have and f"!/{d}/*" not in have for d in ("governance", ROOT)):
            return set()
        return {n for n in loops if f"/{ROOT}/{_escape(n)}" not in have}

    def fetch(self, loops=(), files=(), globs=(), writes=()):
        """補取,回補了幾份;補不齊丟 Unavailable。不重試。writes=要寫檔進去的迴圈(可以還不存在)。"""
        if not self.sparse:
            return 0
        loops, files = set(loops), set(files)
        # 手上的名字可能是分解形(macOS 檔案系統給的):git add 會換成合成形再對規則,兩種都要在範圍裡
        writes = {x for n in writes for x in (n, unicodedata.normalize("NFC", n))}
        if not (loops or files or globs or writes):
            return 0
        odd = next((n for n in (*loops, *writes, *files) if any(unicodedata.category(c) == "Cc" for c in n)), None)
        if odd is not None:      # 規則一行一條:名字帶換行會變成另一條規則,把別的檔從工作樹拿掉
            raise Unavailable(f"證據的名字帶控制字元,寫不進取出規則:{odd!a}")
        if not (self._missing(loops, files, globs, fresh=False) or self._outside(writes)):
            return 0
        with self._lock():
            self._finish_half()
            want, new = self._missing(loops, files, globs), self._outside(writes)     # 等鎖的時候別的程序可能補好了
            if not (want or new):
                return 0
            self._note(want)
            ok, said = self._add(loops | new, files, globs, want)
            if ok:
                (self._git_dir / PENDING_NAME).unlink()
            else:
                self._finish_half()
            left, still = self._missing(loops, files, globs), self._outside(writes)
        if left or still or not ok:
            raise Unavailable(_why(self.root, left, still, said))
        return len(want)

    def _note(self, want):
        """記下正在補哪幾份。先寫旁邊再換上去:寫到一半斷掉的只會是旁邊那份。"""
        note = self._git_dir / PENDING_NAME
        side = note.with_name(PENDING_NAME + ".new")
        try:
            side.write_text(json.dumps(sorted(want)), encoding="utf-8")
            side.replace(note)
        except OSError as e:
            raise Unavailable(f"補取證據的記錄寫不進去({e}),還沒開始補。") from None

    def _add(self, loops, files, globs, want):
        extra = []
        if self._config("core.sparseCheckoutCone"):
            if any(p in files or p.split("/")[2] not in loops for p in want):
                raise Unavailable(f"{self.root} 的稀疏取出是目錄模式,只能指名資料夾,補不了單一檔或某一種檔。\n"
                                  f"  改成另一種模式(已經取出的檔不動)再跑一次:git -C {shlex.quote(str(self.root))} sparse-checkout reapply --no-cone")
            rules = [f"{ROOT}/{n}" for n in sorted(loops)]      # 目錄模式自己會跳脫;名字像樣式的要明講不是打錯
            extra = ["--skip-checks"] if any(_escape(n) != n for n in loops) else []
        else:
            rules = ([f"/{ROOT}/{_escape(n)}" for n in sorted(loops)] + ["/" + _escape(p) for p in sorted(files)]
                     + [f"/{ROOT}/*/{g}" for g in globs])
        # 不設時間上限:到時間強制終止會留下 git 的殘鎖,之後連提交都卡住
        r = self._run("sparse-checkout", "add", *extra, "--stdin", data=os.fsencode("\n".join(rules) + "\n"), timeout=None)
        return r is not None and r.returncode == 0, _git_said(r)


def _starts(rest, names):
    """rest 開頭是 names(比對鍵 → 原名集合)裡哪幾個:後面要接 / 或不像檔名的字。先試到下一個 / 為止的那一段,通常一次就中。"""
    head = rest.partition("/")[0]
    if head in names:
        return names[head]
    return {n for k, v in names.items() if rest.startswith(k) and not _name_char(rest[len(k):len(k) + 1]) for n in v}


def _name_char(c):
    return bool(c) and (c.isalnum() or c in ("-", "_") or unicodedata.combining(c) > 0)


def _escape(name):
    """放進稀疏規則:樣式字元照字面。"""
    return "".join("\\" + c if c in "\\*?[" else c for c in name)


def _show(name):
    """檔名放進訊息:控制字元改成跳脫寫法。訊息會給 AI 讀,帶換行的檔名不能自成一行、看起來像工具講的話。"""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in name)


def _git_said(r):
    said = "git 跑不起來" if r is None else r.stderr.decode("utf-8", errors="replace").strip()
    return f"\n  git 說:{said[-400:]}" if said else ""


def _why(root, left, still, said):
    names = sorted({p.split("/")[2] for p in left} | still) or ["這次要的"]
    show = "、".join(map(_show, names[:3])) + (f" 等 {len(names)} 個" if len(names) > 3 else "")
    return (f"{show} 的審查證據沒取出,補不到(還缺 {len(left)} 份)。" + said
            + f"\n  先排除上面的原因再跑一次;要全部取回:git -C {shlex.quote(str(root))} sparse-checkout disable")


class _Lock:
    """補取排隊:git 撞到自己的索引鎖會直接失敗,所以外面先排好。程序沒了核心會放鎖;沒有檔案鎖的平台(Windows)不排。"""

    def __init__(self, path, open_lock):
        self.path, self.open_lock, self.fd = path, open_lock, None

    def __enter__(self):
        try:
            import fcntl
        except ImportError:
            return self
        self.fd = self.open_lock(self.path)
        if self.fd is None:
            raise Unavailable(f"補取證據的鎖檔開不了:{self.path}")
        end = time.monotonic() + LOCK_WAIT
        while True:
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except BlockingIOError:
                if time.monotonic() >= end:
                    self.__exit__()
                    raise Unavailable(f"等別的程序補取證據等了 {LOCK_WAIT} 秒還沒輪到,沒取出的證據還沒補。") from None
                time.sleep(0.1)

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
