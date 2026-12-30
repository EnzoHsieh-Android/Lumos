#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""審查證據補取與瘦身:工作樹可以不把 governance/review-reports/ 放到磁碟(git 稀疏取出),要讀寫證據的指令在主程式入口先叫這裡補回來。
瘦身(把證據收起來)、開瘦的審查複本、量證據多大也在這裡(Projects/新工作區自動瘦身與證據上限_計劃)。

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
SLIMMING_NAME = "lumos-evidence.slimming"    # 正在瘦身;做完才刪
READING_NAME = "lumos-evidence.reading"      # 讀證據的指令持共享鎖,瘦身要拿到獨占鎖才動手
MODULE = "scripts/evidence_sparse.py"        # 沒有這支檔的提交(舊提交),它的主程式不會自己補證據
HOOK_MARK = "# lumos-evidence-hook"          # 我們的 post-checkout 才有這一行
SLIM_RULES = ("/*", f"!/{ROOT}/*/")          # 都放,但迴圈資料夾一個都不放;不列名,之後併進來的新迴圈也不會放
FILE_MAX, TOTAL_MAX, TREE_MAX = 5_000_000, 20_000_000, 250_000_000      # 單檔、整條分支新增的證據合計、證據以外的檔合計(位元組)


class Unavailable(Exception):
    """證據補不到、收不了、或量不出來。訊息直接給人看。"""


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
        """這棵工作樹開著稀疏取出嗎。規則檔在、設定卻關著的是開過又關掉:檔都在磁碟上,也不能再加範圍。
        設定關著、檔卻真的缺著,是個別設定讀不到了(共用設定那一行被拿掉):當成沒開過會安靜用缺的證據去算,所以擋下。"""
        if self._sparse is None:
            has = self._rules is not None and self._rules.is_file()
            on = has and self._config("core.sparseCheckout")
            if has and not on and self._absent():
                raise Unavailable(f"{self.root} 有證據沒取出,git 卻讀不到這個工作區的稀疏取出設定(多半是共用設定的 extensions.worktreeConfig 被拿掉了)。\n"
                                  f"  放回那一行再跑一次:git -C {shlex.quote(str(self.root))} config extensions.worktreeConfig true")
            self._sparse = on
        return self._sparse

    def _run(self, *args, **kw):
        return self._git(self.root, *args, **kw)

    def _config(self, name, *where):
        r = self._run("config", *where, "--type=bool", name)
        if r is None or r.returncode not in (0, 1):            # 1=沒有這個設定;其他是問不到,不能當成沒開
            raise Unavailable(f"問不到 {self.root} 的 git 設定 {name},不知道有沒有證據沒取出。")
        return r.stdout.strip() == b"true"

    def recover(self):
        """上一次補取或瘦身沒做完(記錄還在)就先補完整;做不到丟 Unavailable。每支指令一開始都要叫:半截檔在磁碟上,之後哪一段讀到都不會自己發現。
        補到一半斷掉之後可能有人關掉稀疏取出,所以不看 sparse。"""
        if self._git_dir is not None and not self._locked and any(os.path.lexists(self._git_dir / n) for n in (PENDING_NAME, SLIMMING_NAME)):
            with self._lock():
                self._finish_half()
                self._finish_slim()

    def hidden(self, fresh=False):
        """沒取出的證據路徑(照索引裡的寫法)。沒開過稀疏取出就不開 git;被人刪掉的檔不算(索引沒有那個記號)。"""
        self.recover()
        if not self.sparse:
            return frozenset()
        if self._hidden is None or fresh:
            self._hidden = self._absent()
            self._present = None
        return self._hidden

    def _absent(self, tag=b"S ", top=ROOT):
        """top 底下索引裡有、磁碟上沒有的檔。tag 是 git 的記號:S=標成沒取出;H=沒標(看起來像被刪掉)。"""
        r = self._run("ls-files", "-t", "-z", "--", top + "/", timeout=60)
        if r is None or r.returncode != 0:
            raise Unavailable(f"問不到 {self.root} 有哪些證據沒取出(git ls-files 失敗)。" + _git_said(r))
        names = (os.fsdecode(x[2:]) for x in r.stdout.split(b"\0") if x[:2] == tag)
        return frozenset(n for n in names if not os.path.lexists(self.root / n))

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

    def entries(self, top):
        """governance/<top>/ 底下沒取出的項目 → {(名字, 是不是資料夾)}(照索引裡的寫法)。
        補取與瘦身只管審查報告那個資料夾,別的資料夾沒有清單可用,另外問 git。"""
        paths = self.hidden() if f"governance/{top}" == ROOT else self._absent(top=f"governance/{top}")
        return {(p.split("/")[2], p.count("/") > 2) for p in paths}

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

    def reading(self):
        """讀證據期間要持著的共享鎖(呼叫端進出),瘦身看到有人持著就不收。"""
        return _Lock((self._git_dir or self.root / ".git") / READING_NAME, self._open_lock, shared=True, busy=f"等別的程序瘦身等了 {LOCK_WAIT} 秒還沒好,先不讀證據。")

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
            self._put(self._git_dir / PENDING_NAME, json.dumps(sorted(want)), "還沒開始補,補取證據的記錄")
            ok, said = self._add(loops | new, files, globs, want)
            if ok:
                (self._git_dir / PENDING_NAME).unlink()
            else:
                self._finish_half()
            left, still = self._missing(loops, files, globs), self._outside(writes)
        if left or still or not ok:
            raise Unavailable(_why(self.root, left, still, said))
        return len(want)

    def _put(self, path, text, what):
        """先寫旁邊再換上去:寫到一半斷掉的只會是旁邊那份。"""
        side = path.with_name(path.name + ".new")
        try:
            side.write_text(text, encoding="utf-8")
            side.replace(path)
        except OSError as e:
            raise Unavailable(f"{what}寫不進去({e})。") from None

    # ── 瘦身 ──

    def own_rules(self):
        """稀疏取出的規則檔裡不是工具寫的行(使用者自己設的)。只看內容,不看開著還是關著。"""
        if self._rules is None or not self._rules.is_file():
            return []
        lines = self._rules.read_text(encoding="utf-8", errors="surrogateescape").splitlines()
        return [ln for ln in lines if ln and ln not in SLIM_RULES and not ln.startswith(f"/{ROOT}/")]

    def slim(self):
        """把這個工作樹重設成只有基本規則:迴圈資料夾都不在磁碟上。回收了幾份;不能收就丟 Unavailable、什麼都不動。
        順序固定:規則寫好、先標成沒取出,才從磁碟拿掉。不管斷在哪一步,git commit -a 都不會把證據刪出版本庫;
        剩下的由記錄叫下一支指令補標(_finish_slim)。"""
        if self._git_dir is None:
            raise Unavailable(f"沒有瘦身:{self.root} 不是 git 工作區。")
        with (_Lock(self._git_dir / READING_NAME, self._open_lock, wait=0, busy="沒有瘦身:有別的 lumos 指令正在讀證據,等它跑完再試。"),
              self._lock()):
            self._finish_half()
            self._finish_slim()
            self._may_slim()
            loops = [n for n in self._indexed() if n.count("/") > 2]
            had = sum(os.path.lexists(self.root / n) for n in loops)
            self._put(self._git_dir / SLIMMING_NAME, "", "瘦身的記錄")
            if not self.sparse:            # 已經開著就跳過:重設成全部都放會把 2 GB 寫回來
                self._step("sparse-checkout", "set", "--no-cone", "--stdin", data=b"/*\n")
            self._put(self._rules, "\n".join(SLIM_RULES) + "\n", "稀疏取出的規則")
            self._mark(loops)
            self._step("sparse-checkout", "reapply", "--no-cone")
            self._sparse = self._hidden = None
            left = [n for n in loops if os.path.lexists(self.root / n)]
            if left:
                raise Unavailable(f"瘦身做完還有 {len(left)} 份證據在磁碟上,git 不肯拿掉:\n    " + "\n    ".join(map(_show, left[:10])))
            (self._git_dir / SLIMMING_NAME).unlink()
        return had

    def _may_slim(self):
        """不能收的情況丟 Unavailable。只管收;放回來(git sparse-checkout disable)沒有條件。"""
        def no(why):
            raise Unavailable("沒有瘦身:" + why)
        if not self._out("ls-files", "-z", "--", MODULE):
            no(f"這個提交沒有 {MODULE},它的 lumos 不會自己把證據取回來。換到有它的提交再收。")
        own = self.own_rules()
        if own:
            no(f"稀疏取出有你自己設的規則(例如「{_show(own[0])}」),收了會蓋掉。")
        dirty = self._out("--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all", "--", ROOT)
        if dirty:
            no("審查證據有還沒提交的改動或還沒加進 git 的檔,先提交:\n    " + "\n    ".join(_show(os.fsdecode(x)) for x in dirty.split(b"\0")[:10] if x))
        self._hook_ready(no)
        if self._config("extensions.worktreeConfig", "--local"):
            return
        r = self._run("config", "--local", "--get", "core.worktree")
        if r is None or r.returncode not in (0, 1):
            raise Unavailable("沒有瘦身:問不到 git 的共用設定。" + _git_said(r))
        bad = "core.bare" if self._config("core.bare", "--local") else "core.worktree" if r.returncode == 0 else ""
        if bad:
            no(f"共用設定裡有 {bad},開始用個別設定之前要先把它搬到主目錄自己的設定。搬法見 https://git-scm.com/docs/git-worktree 的 CONFIGURATION FILE 一節。")

    def _hook_ready(self, no):
        """切到舊提交時會把證據放回來的那支掛鉤要真的在、是我們的、而且不會隨切換提交不見。"""
        # 只去 git 自己加的那一個換行:目錄名可以以換行結尾,同主程式 _git_line
        common = Path(os.path.realpath(self.root / os.fsdecode(self._out("rev-parse", "--git-common-dir").removesuffix(b"\n"))))
        # 主程式的 git 包裝用命令列把掛鉤路徑蓋成空的,所以問每一層設定、去掉命令列那一層,不問 git 目前生效的
        r = self._run("config", "--show-scope", "-z", "--type=path", "--get-all", "core.hooksPath")
        if r is None or r.returncode not in (0, 1):
            raise Unavailable("沒有瘦身:問不到 git 的掛鉤路徑。" + _git_said(r))
        parts = r.stdout.split(b"\0")
        layer, path = ([(k, os.fsdecode(v)) for k, v in zip(parts[::2], parts[1::2]) if k != b"command"] or [(b"", common / "hooks")])[-1]
        at = Path(os.path.realpath(self.root / path))
        hook = at / "post-checkout"
        if at.is_relative_to(os.path.realpath(self.root)) and not at.is_relative_to(common):
            no(f"git 掛鉤用的是這個工作區自己的檔({at}),切到舊提交時 post-checkout 會跟著不見,證據就不會放回來。\n"
               "  把掛鉤路徑設成主目錄那份的絕對路徑,另開的工作區就收得了;主目錄自己收不了,留著完整的:\n"
               f"    git config {'--worktree ' if layer == b'worktree' else ''}core.hooksPath \"<主目錄>/scripts/hooks\"")
        if not (_our_hook(hook) and os.access(hook, os.X_OK)):
            no(f"{hook} 不是 lumos 的那支掛鉤(或不存在、不能執行),切到舊提交時沒有人把證據放回來。")

    def _finish_slim(self):
        """上一次瘦身斷在半路:檔已經從磁碟拿掉、「沒取出」的記號卻沒留住的,補上記號。只改索引,不取出也不拿掉任何檔
        (取出會執行打開的目錄自帶的內容轉換程式)。稀疏取出已經關掉的是人自己還原了,只刪記錄。"""
        note = self._git_dir / SLIMMING_NAME
        if not os.path.lexists(note):
            return
        self._sparse = self._hidden = None
        if self.sparse:
            self._mark([n for n in self._absent(b"H ") if n.count("/") > 2])
        try:
            note.unlink()
        except OSError as e:
            raise Unavailable(f"上一次瘦身的記錄刪不掉:{e}") from None

    def _mark(self, names):
        if names:
            self._step("update-index", "-z", "--skip-worktree", "--stdin", data=b"\0".join(map(os.fsencode, names)) + b"\0")

    def _step(self, *args, **kw):
        """瘦身裡會改東西的一步。不設時間上限:到時間強制終止會留下 git 的殘鎖。"""
        r = self._run(*args, timeout=None, **kw)
        if _failed(r):
            raise Unavailable("瘦身沒做完,證據一份都沒少;排除下面的原因再跑一次 lumos evidence slim。" + _git_said(r))

    def _out(self, *args, **kw):
        r = self._run(*args, timeout=60, **kw)
        if _failed(r):
            raise Unavailable(f"問不到 {self.root} 的狀態(git {args[0]} 失敗)。" + _git_said(r))
        return r.stdout

    def _indexed(self):
        return [os.fsdecode(x) for x in self._out("ls-files", "-z", "--", ROOT + "/").split(b"\0") if x]

    def known_loops(self, names):
        """names 照版本庫(沒有就磁碟)的寫法 → 迴圈資料夾名集合;有一個找不到就丟 Unavailable。不分 Unicode 寫法,分大小寫。"""
        have = {}
        base = self.root / ROOT
        for n in [p.name for p in base.iterdir() if p.is_dir()] if base.is_dir() else ():
            have[unicodedata.normalize("NFC", n)] = {n}
        for p in self._indexed():
            if p.count("/") > 2:
                have.setdefault(unicodedata.normalize("NFC", p.split("/")[2]), set()).add(p.split("/")[2])
        odd = [n for n in names if unicodedata.normalize("NFC", n) not in have]
        if odd:
            raise Unavailable(f"{ROOT}/ 底下沒有這個迴圈資料夾,一個都沒取:" + "、".join(map(_show, odd)))
        return set().union(*(have[unicodedata.normalize("NFC", n)] for n in names))

    def clone(self, dest, at, hook):
        """在 dest 開一份停在 at 的複本,跟這個版本庫共用物件。回 (完整編號, 是不是瘦的)。條件不合就不建任何資料夾。"""
        dest = Path(os.path.abspath(dest))
        if not _our_hook(hook):
            raise Unavailable(f"沒有開複本:這份 lumos 旁邊沒有 {hook},複本切到舊提交時沒有人把證據放回來。用 Lumos 自己的工作區裡那一份 lumos。")
        if os.path.lexists(dest):
            raise Unavailable(f"沒有開複本:{dest} 已經存在。")
        inside = find_root(os.path.realpath(dest))
        if inside:
            raise Unavailable(f"沒有開複本:{dest} 在另一個 git 工作區({inside})裡面,換一個外面的位置。")
        r = self._run("rev-parse", "--verify", "-q", "--end-of-options", at + "^{commit}")
        if _failed(r):
            raise Unavailable(f"沒有開複本:找不到提交 {_show(at)}。" + _git_said(r))
        sha = r.stdout.decode().strip()
        slim = bool(self._out("ls-tree", "--name-only", sha, "--", MODULE))

        def step(root, *args, **kw):
            r = self._git(root, *args, timeout=None, **kw)
            if _failed(r):
                raise Unavailable("複本沒開完" + (f",半套留在 {dest},看過再自己刪。" if os.path.lexists(dest) else "。") + _git_said(r))
        # 不套使用者的 git 範本:裡面的捷徑(檔或整個資料夾)會讓後面寫的東西落到複本外面。資料夾由我們新建,已經有了就是範本還是套進來,停下
        # 主程式不准 git 連任何遠端;本機複製也算一種(file),只在這一步放行。來源那一側是 git 另開的程式,再關一次:它碰到來源缺的內容會自己去補抓
        step(self.root, "clone", "-q", "--shared", "--no-checkout", "--template=", "--upload-pack=GIT_ALLOW_PROTOCOL= git-upload-pack",
             "--", str(self.root), str(dest), env={"GIT_ALLOW_PROTOCOL": "file"})
        try:
            hooks = dest / ".git" / "hooks"
            hooks.mkdir()
            (hooks / hook.name).write_bytes(hook.read_bytes())
            (hooks / hook.name).chmod(0o755)
        except OSError as e:
            raise Unavailable(f"複本沒開完,半套留在 {dest},看過再自己刪:{e}") from None
        step(dest, "config", "core.hooksPath", str(hooks))      # 明確指到複本自己的:使用者全域可能另設了掛鉤路徑
        if slim:                                                # 取檔之前先設好規則,證據從頭就不寫到磁碟
            step(dest, "sparse-checkout", "set", "--no-cone", "--stdin", data=("\n".join(SLIM_RULES) + "\n").encode())
        step(dest, "checkout", "-q", "--detach", sha)
        return sha, slim

    # ── 量大小 ──

    def grown(self, tip, known):
        """tip 的歷史裡有、known 那幾個提交都沒有的證據內容 → [(位元組, 路徑)],大的在前。看歷史不看最後的樣子:先加再刪的也在版本庫裡。"""
        # --full-history:不帶的話,旁支上加了又刪、再併回來的那一段會被 git 的歷史簡化掉
        rows = self._out("rev-list", "--objects", "--full-history", tip, "--not", *known, "--", ROOT).splitlines()
        paths = {ln[:n].decode(): os.fsdecode(ln[n + 1:]) for ln in rows if (n := ln.find(b" ")) > 0}
        if not paths:
            return []
        got = [x.split() for x in self._out("cat-file", "--batch-check=%(objecttype) %(objectsize) %(objectname)", data="\n".join(paths).encode() + b"\n").decode().splitlines()]
        if len(got) != len(paths) or any(len(x) != 3 for x in got):
            raise Unavailable("問不到新證據有多大:git cat-file 少回了幾份。")
        return sorted(((int(size), paths[oid]) for kind, size, oid in got if kind == "blob"), reverse=True)

    def rest(self, tip):
        """tip 那一版證據以外的檔加起來多大(位元組)。"""
        rows = (x.partition(b"\t") for x in self._out("ls-tree", "-r", "-l", "-z", tip).split(b"\0") if x)
        sizes = (meta.split()[3] for meta, _, name in rows if not name.startswith(ROOT.encode() + b"/"))
        return sum(int(n) for n in sizes if n != b"-")            # 「-」是子模組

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


def _our_hook(hook):
    """這支掛鉤是不是我們的:識別註解要自成一行,別人的掛鉤只是提到它不算。"""
    try:
        return HOOK_MARK in hook.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False


def _failed(r):
    """git 沒跑成:叫不起來、逾時(None),或離開碼不是 0。"""
    return r is None or r.returncode != 0


def _git_said(r):
    said = "git 跑不起來" if r is None else r.stderr.decode("utf-8", errors="replace").strip()
    return f"\n  git 說:{said[-400:]}" if said else ""


def _why(root, left, still, said):
    names = sorted({p.split("/")[2] for p in left} | still) or ["這次要的"]
    show = "、".join(map(_show, names[:3])) + (f" 等 {len(names)} 個" if len(names) > 3 else "")
    return (f"{show} 的審查證據沒取出,補不到(還缺 {len(left)} 份)。" + said
            + f"\n  先排除上面的原因再跑一次;要全部取回:git -C {shlex.quote(str(root))} sparse-checkout disable")


class _Lock:
    """補取排隊:git 撞到自己的索引鎖會直接失敗,所以外面先排好。程序沒了核心會放鎖;沒有檔案鎖的平台(Windows)不排。
    shared=讀的那一方:彼此不互等,鎖檔開不了(git 資料夾唯讀)就不持鎖——那種環境也瘦不了。"""

    def __init__(self, path, open_lock, shared=False, wait=None, busy=None):
        self.path, self.open_lock, self.fd, self.shared = path, open_lock, None, shared
        self.wait = LOCK_WAIT if wait is None else wait
        self.busy = busy or f"等別的程序補取證據等了 {LOCK_WAIT} 秒還沒輪到,沒取出的證據還沒補。"

    def __enter__(self):
        try:
            import fcntl
        except ImportError:
            return self
        self.fd = self.open_lock(self.path)
        if self.fd is None:
            if self.shared:
                return self
            raise Unavailable(f"補取證據的鎖檔開不了:{self.path}")
        end = time.monotonic() + self.wait
        while True:
            try:
                fcntl.flock(self.fd, (fcntl.LOCK_SH if self.shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
                return self
            except BlockingIOError:
                if time.monotonic() >= end:
                    self.__exit__()
                    raise Unavailable(self.busy) from None
                time.sleep(0.1)

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
