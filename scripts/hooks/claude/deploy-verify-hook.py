#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
"""部署後驗收:記下「這個會談對叢集下過部署指令」(Projects/部署後驗收_計劃)。

白話:AI 代理用 Bash 跑了 kubectl 或 helm 的部署指令之後,這支鉤子把「部署到哪個叢集、哪個 namespace」記成一筆待驗收,
收工時拿這些待驗收去對驗收收據:沒對到就擋下(附可以照抄的驗收指令);同一批只擋一次,之後放行並印一行給使用者看。

- 掛在工具呼叫後與工具呼叫失敗後(只看 Bash):指令失敗時叢集可能已經被改一半,所以失敗的也記。這一半只記,不輸出任何東西給模型。
- 掛在收工(Stop):對收據、擋下或放行;擋下後請可信的 lumos 記一筆帳。
- 預篩(字串裡要同時有 kubectl 或 helm 與部署子指令字樣)與「是不是消費專案」排在最前面,不相干的呼叫不留任何痕跡。
- 讀指令那一半只開兩種不連叢集的子程序:kubectl config view(讀本機設定)與 kubectl kustomize(本機組出設定)。
- 叢集保底(Projects/部署後驗收第三批_計劃):驗收清單頂層寫 "cluster_fallback": true 的專案,收工時(就算這個會談沒有待驗收)
  平行讀清單列的目標(全部 repo 合計最多 6 個)上 Deployment 的名字、uid 與版本註記(kubectl get deployment,唯讀、最多 5 秒),
  跟這個會談上一次收工讀到的(叢集基準)比;新出現或 uid、版本註記變了的補記成待驗收(via 是 cluster),要有驗過那一版的收據才放行。
  沒開的專案收工照舊不連叢集;gate 是 off 的不讀。
- 清單有列工作負載的目標:待驗收記到的清單外服務,各要一張指名它的收據(整區收據不涵蓋,舊版整區收據除外)。
- 讀不出部署到哪裡、或寫法認不出來的,一律記成「未定」,不往寬鬆那邊猜。
- 任何失敗都放行(結束碼 0);吞掉的逾時與失敗自己記一筆存活事件。

切指令用的那一大段與逾時預算、清 PATH 是別支鉤子的逐字複本(見 [[Systems/hook信任邊界]]),有守衛測試盯著一字不差。
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from _hookevent import guard as _guard, mark
except Exception:          # 共用模組缺席也不能讓 Bash 卡住
    _guard = None

    def mark(kind, note=""):
        return None


# ── 逾時預算(逐字複本,見 impact-hook.py;有測試要求各份一模一樣)──────
#
# 天花板由註冊表 HOOK_BUDGET 一處生成,用 --budget 傳進來;這支只拿它當查遠端、查工作樹的 git 子程序逾時。
_BUDGET_RATIO = 0.7
_BUDGET_FLOOR = 1.0          # 再怎麼扣也留 1 秒,不要算出 0 或負數
_BUDGET_START = None         # 這支 hook 開始跑的時刻(第一次用到時記)


def _outer_budget(default=10.0):
    """從 argv 讀 --budget <秒>;沒有就回 default(保守值,不是猜大的)。
    ★上限夾住★:異常大的值會讓內層跟著失控放大,等於整個 fail-open 形同虛設。"""
    import sys as _s
    argv = _s.argv
    got = None
    for i, a in enumerate(argv):
        if a == "--budget" and i + 1 < len(argv):
            try:
                got = float(argv[i + 1])
            except ValueError:
                got = None
            break
        if a.startswith("--budget="):
            try:
                got = float(a.split("=", 1)[1])
            except ValueError:
                got = None
            break
    if got is None or got <= 0:
        got = default
    return min(float(got), 600.0)


def _inner_budget(elapsed=None, default=10.0):
    """內層某一段還能用幾秒:天花板 × 0.7 − 這支 hook 到目前為止已經花掉的時間,下限 1 秒。

    ★已耗時間自己算,不靠呼叫端記得傳★(2026-09-07 代碼審 r1 通才席抓到):
    第一版的 elapsed 預設 0,而六個呼叫點裡只有一個真的傳了值——於是同一支 hook
    只要依序呼叫兩次,理論上限就是 2 × 0.7 × 外層 = 1.4 倍外層,**結構性地超過天花板**。
    實測:進場提醒那支 7+7=14 秒 vs 外層 10;CI 狀態那支 10.5+10.5=21 秒 vs 外層 15。
    ★這正是這批改動宣稱要修掉的問題,只是換個地方重新發生。★

    ★★這是「還剩多少」不是「每段配額」★★——很容易誤解,所以講清楚:
    回傳的是「從現在到預算用完還有幾秒」。所以連續呼叫兩次拿到的兩個數字**不該相加**:
    第一次拿到 7 秒、真的用掉 5 秒之後,第二次會拿到 2 秒。
    只有在「第一段其實沒用多久」時第二次才會拿到接近 7 秒——那也是對的,因為時間真的還在。
    ★守衛要驗的是「真的用掉時間之後,下一次拿到的會變少,而且總和不超過天花板」★,
    不是「兩次的數字相加小於天花板」(那個判準本身就錯,會逼出錯誤的修法)。

    ★誠實邊界★:天花板小於約 1.43 秒時,下限 1 秒會反過來大於外層。各支的天花板看註冊表 HOOK_BUDGET
    (merge-claude-settings.py),目前都離這個門檻很遠;真要調到那麼小的話這個假設就不成立了。
    """
    import time as _tm
    global _BUDGET_START
    if _BUDGET_START is None:
        _BUDGET_START = _tm.monotonic()
    used = (_tm.monotonic() - _BUDGET_START) if elapsed is None else float(elapsed)
    return max(_BUDGET_FLOOR, _outer_budget(default) * _BUDGET_RATIO - used)
# ── ★逾時預算結束★ ──────────────────────────────────────────────────

# ── 切指令(逐字複本,正本在繞閘問人那支鉤子;守衛 t_deploy_hook_verbatim_copies)──────────────
MAX_LEN = 20000                     # 超過就不做結構分類,走字面判(把要掃的字數壓在幾萬步以內)
_MASK_CHARS = "();|&<>\n#`'\" \t$\\"  # 引號裡與被跳脫的這些字元先換成私用區字元,切詞時才不會被當成結構
_MASK_BASE = 0xE000
_FD_MARK = "\ue0ff"                 # 導向前的檔案代號(`2>` 的 2、`{fd}>` 的 {fd})的標記,不在遮罩範圍內
_FD_REDIR = re.compile(r"(\d+|\{[A-Za-z_][A-Za-z0-9_]*\})(?=[<>])")
_LIT_DOLLAR = "\ue0fe"             # 單引號裡或被跳脫的 `$`:還原成這個字,不會被當成變數展開(`cd '$D'` 的 $D 是字面)
_ANSI_ESC = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "v": "\v",
             "\\": "\\", "'": "'", '"': '"', "?": "?"}


def _skip_arith(cmd: str, i: int) -> int:
    """i 指在 `$((` 上;回傳配對的 `))` 之後的位置(算式裡不會有引號,直接數括號)。"""
    depth, j = 0, i + 1
    while j < len(cmd):
        if cmd[j] == "(":
            depth += 1
        elif cmd[j] == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return len(cmd)


def _read_delim(cmd: str, i: int):
    """從 i 讀 heredoc 結束字;回 (字, 新位置),讀不到回 ("", i)。"""
    while i < len(cmd) and cmd[i] in " \t":
        i += 1
    word = []
    while i < len(cmd) and cmd[i] not in " \t\n;&|<>()":
        ch = cmd[i]
        if ch in "'\"":
            j = cmd.find(ch, i + 1)
            if j == -1:
                return "", i
            word.append(cmd[i + 1:j])
            i = j + 1
        elif ch == "\\" and i + 1 < len(cmd):
            word.append(cmd[i + 1])
            i += 2
        else:
            word.append(ch)
            i += 1
    return "".join(word), i


def _find_terminator(cmd: str, pos: int, word: str, dash: bool):
    """從 pos 那一行起找獨佔一行的結束字(<<- 允許前置 Tab);回結束字那一行之後的位置,找不到回 None。"""
    n = len(cmd)
    while pos <= n:
        k = cmd.find("\n", pos)
        line = cmd[pos:k if k != -1 else n]
        if (line.lstrip("\t") if dash else line) == word:
            return k + 1 if k != -1 else n
        if k == -1:
            return None
        pos = k + 1
    return None


_ANSI_NUMERIC = (("x", re.compile(r"[0-9A-Fa-f]{1,2}"), 16), ("u", re.compile(r"[0-9A-Fa-f]{1,4}"), 16),
                 ("U", re.compile(r"[0-9A-Fa-f]{1,8}"), 16))
_ANSI_OCT = re.compile(r"[0-7]{1,3}")


def _ansi_escape(cmd: str, k: int):
    """`$'…'` 裡反斜線後面(位置 k)的數字跳脫:\\xHH、\\uHHHH、\\UHHHHHHHH、\\NNN(八進位)、\\cX(控制字元)。
    回 (解出的字, 下一個位置);不是數字跳脫回 None。比對從位置 k 原地做,不切片(切片讓整趟變平方時間,r4 併發資源席)。
    `\\c` 後面緊接結尾單引號時照字面留下,不吃掉那個引號(bash 實測;吃掉會讓引號一路開到指令尾,r4 邊界輸入席)。"""
    ch = cmd[k]
    for lead, pat, base in _ANSI_NUMERIC:
        if ch == lead:
            m = pat.match(cmd, k + 1)
            if m:
                code = int(m.group(0), base)
                return (chr(code) if code < 0x110000 else ""), m.end()
    m = _ANSI_OCT.match(cmd, k)
    if m:
        return chr(int(m.group(0), 8)), m.end()
    if ch == "c" and k + 1 < len(cmd) and cmd[k + 1] != "'":
        return chr(ord(cmd[k + 1]) & 0x1F), k + 2
    return None


def _ansi_decode(cmd: str, i: int):
    """i 指在 `$'` 上;回 (解出來的字串, 結尾單引號之後的位置)。"""
    out, j = [], i + 2
    while j < len(cmd):
        ch = cmd[j]
        if ch == "'":
            return "".join(out), j + 1
        if ch == "\\" and j + 1 < len(cmd):
            dec = _ansi_escape(cmd, j + 1)
            if dec is not None:
                out.append(dec[0])
                j = dec[1]
                continue
            out.append(_ANSI_ESC.get(cmd[j + 1], "\\" + cmd[j + 1]))
            j += 2
            continue
        out.append(ch)
        j += 1
    return "".join(out), len(cmd)


def _unescaped_tick(cmd: str, i: int) -> int:
    """從 i 起第一個沒被跳脫的反引號位置(前面連續反斜線是偶數個),找不到回 -1。
    註解裡的 \\` 不是結尾(r3 單reviewer:拿它當結尾會提早收層,換行後的繞閘落進雙引號字面而漏問)。"""
    j = cmd.find("`", i)
    while j != -1:
        k = j
        while k > i and cmd[k - 1] == "\\":
            k -= 1
        if (j - k) % 2 == 0:
            return j
        j = cmd.find("`", j + 1)
    return -1


def _comment_end(cmd: str, i: int, in_tick: bool) -> int:
    """位置 i 的 # 註解吃到哪裡(回下一個要讀的位置)。反引號層裡:bash 先找到結尾反引號才解析裡面,
    註解吃不到它(r2 單reviewer);換行只找到結尾反引號為止,不然每個註解都掃到尾。"""
    t = _unescaped_tick(cmd, i) if in_tick else -1
    k = cmd.find("\n", i, t) if t != -1 else cmd.find("\n", i)
    if k == -1:
        k = t
    return len(cmd) if k == -1 else k


def _mask(ch: str) -> str:
    k = _MASK_CHARS.find(ch)
    return chr(_MASK_BASE + k) if k >= 0 and ch else ch


def _has_mask_range(text: str) -> bool:
    return any(_MASK_BASE <= ord(c) < _MASK_BASE + len(_MASK_CHARS) for c in text)


def _unmask(tok: str) -> str:
    """遮罩字元還原成原字;被保護的 `$` 還原成 _LIT_DOLLAR(不會被當成變數展開)。"""
    if not _has_mask_range(tok):
        return tok
    return "".join(_MASK_CHARS[ord(c) - _MASK_BASE] if _MASK_BASE <= ord(c) < _MASK_BASE + len(_MASK_CHARS) else c
                   for c in tok).replace("$", _LIT_DOLLAR)


class _Normalizer:
    """一趟掃過指令:追蹤引號(`$(` 與雙引號裡的反引號各重開一層)、接起續行、拿掉註解與 heredoc 內文、引號裡與被跳脫的
    結構字元換成遮罩字元、ANSI 引號解出內容後當成引號裡的字。heredoc 找不到結束字就停止剝(寧可多問)。
    整趟是線性的;續行在這裡接(不另開一趟),才不會被註解或 heredoc 裡的撇號騙。
    雙引號裡的反引號一樣會執行(bash 實測 echo "`git status`"),原本跟其他字一起遮掉、裡面的繞閘看不到
    (2026-10-14 原生 /code-review 實跑 echo "`git commit --no-verify`" 回空清單)。現在跟 `$(` 同一套:開一層反引號層,
    裡面照引號外的規則走,遇到第一個沒被跳脫的反引號收掉(不論那時在不在內層引號裡,同 bash);反引號層沒有括號深度可數,
    層內的右括號只照字輸出、不收層。輸出保留成對反引號,交給 _split_cmdsubs 抽出另外判;層內被跳脫的反引號已遮罩,
    那邊用 find 找結尾不會誤切。層內註解只吃到下一個反引號為止。沒處理 bash 在反引號裡先把「反斜線接反斜線、反斜線接反引號」還原掉一個反斜線的那一步(引號外的反引號也一樣),
    屬有心改寫的範圍。"""

    def __init__(self, cmd: str):
        self.cmd = cmd
        self.out = []
        self.ctx = [[False, False, 0, False]]   # 每層:[在單引號裡, 在雙引號裡, 這層 `$(` 裡的括號深度, 是反引號層]
        self.pending = []
        self.heredoc_ok = True

    def run(self) -> str:
        i = 0
        while i < len(self.cmd):
            i = self.step(i)
        return "".join(self.out)

    def step(self, i: int) -> int:
        cur = self.ctx[-1]
        ch = self.cmd[i]
        if cur[3] and ch == "`":
            self.ctx.pop()                   # 反引號層:第一個沒被跳脫的反引號收層
            self.out.append(ch)
            return i + 1
        if cur[0]:
            return self._in_single(i, cur)
        if ch == "\\":
            return self._backslash(i, cur)
        if self.cmd.startswith("$(", i) and not self.cmd.startswith("$((", i):
            self.ctx.append([False, False, 0, False])
            self.out.append("$(")
            return i + 2
        if cur[1]:
            return self._in_double(i, cur, ch)
        return self._bare(i, cur, ch)

    def _backslash(self, i: int, cur) -> int:
        nxt = self.cmd[i + 1:i + 2]
        if nxt == "\n":
            return i + 2                     # 續行:bash 連反斜線帶換行一起拿掉
        self.out.append(_mask(nxt))          # 被跳脫的字元就是普通字(引號外與雙引號裡都一樣)
        return i + 2

    def _in_single(self, i: int, cur) -> int:
        ch = self.cmd[i]
        if ch == "'":
            cur[0] = False
            self.out.append(ch)
        else:
            self.out.append(_mask(ch))
        return i + 1

    def _in_double(self, i: int, cur, ch: str) -> int:
        if ch == '"':
            cur[1] = False
            self.out.append(ch)
        elif ch == "`":
            self.ctx.append([False, False, 0, True])
            self.out.append(ch)
        else:
            self.out.append(ch if ch == "$" else _mask(ch))    # 雙引號裡的 $ 照常展開("$D")
        return i + 1

    def _bare(self, i: int, cur, ch: str) -> int:
        special = self._bare_special(i, cur, ch)
        if special is not None:
            return special
        if ch == "'":
            cur[0] = True
        elif ch == '"':
            cur[1] = True
        self.out.append(ch)
        return i + 1

    def _bare_special(self, i: int, cur, ch: str):
        """引號外的結構:算式、ANSI 引號、括號層、註解、heredoc、換行剝內文;都不是回 None。"""
        cmd = self.cmd
        if cmd.startswith("$((", i):
            j = _skip_arith(cmd, i + 1)
            self.out.append(cmd[i:j])
            return j
        if cmd.startswith("((", i) and (i == 0 or cmd[i - 1] in " \t\n;&|("):
            j = _skip_arith(cmd, i)          # 算術命令 `(( 1<<EOF ))`:裡面的 << 是位移,不是 heredoc(r4 資安席)
            self.out.append(cmd[i:j])
            return j
        if cmd.startswith('$"', i):
            return i + 1                     # $"…"(語系翻譯字串)內容照雙引號看
        fd = _FD_REDIR.match(cmd, i) if (i == 0 or cmd[i - 1] in " \t\n;&|()") else None
        if fd:
            self.out.append(_FD_MARK + "".join(_mask(c) for c in fd.group(1)))
            return fd.end(1)                 # `2>`、`{fd}>` 的檔案代號:標記起來,切詞後連同導向剔除
        if cmd.startswith("$'", i):
            text, j = _ansi_decode(cmd, i)
            self.out.append("".join(_mask(c) for c in text) or "''")
            return j
        if ch in "()" and len(self.ctx) > 1:
            return self._paren(i, cur, ch)
        if ch == "#" and (i == 0 or cmd[i - 1] in " \t\n;&|()"):
            return _comment_end(cmd, i, cur[3])
        if self.heredoc_ok and cmd.startswith("<<", i) and not cmd.startswith("<<<", i) and (i == 0 or cmd[i - 1] != "<"):
            return self._heredoc_op(i)
        if ch == "\n" and self.pending:
            return self._drop_bodies(i)
        return None

    def _paren(self, i: int, cur, ch: str) -> int:
        if ch == "(":
            cur[2] += 1
        elif cur[2] == 0:
            if not cur[3]:                   # 反引號層不靠括號收
                self.ctx.pop()
        else:
            cur[2] -= 1
        self.out.append(ch)
        return i + 1

    def _heredoc_op(self, i: int):
        dash = self.cmd.startswith("<<-", i)
        word, k = _read_delim(self.cmd, i + 2 + int(dash))
        if not word:
            return None
        self.pending.append((word, dash))
        self.out.append(self.cmd[i:k])
        return k

    def _drop_bodies(self, i: int) -> int:
        self.out.append("\n")
        pos = i + 1
        for word, dash in self.pending:
            end = _find_terminator(self.cmd, pos, word, dash)
            if end is None:
                self.heredoc_ok = False      # 找不到結束字:這個與之後都不剝,也不再找(避免每行重掃到尾)
                break
            pos = end
        self.pending = []
        return pos


def _paren_pairs(text: str) -> dict:
    """一次掃完,回 {左括號位置: 配對的右括號位置}(引號裡的括號已遮罩,直接數;線性時間)。"""
    pairs, stack = {}, []
    for j, ch in enumerate(text):
        if ch == "(":
            stack.append(j)
        elif ch == ")" and stack:
            pairs[stack.pop()] = j
    return pairs


def _split_cmdsubs(text: str):
    """$(…)、反引號、程序替換 <(…)、>(…) 換成判不出的佔位詞,裡面的指令抽出來另外判;$((…)) 算式只換掉。
    回 (外層文字, [每一層裡面的指令文字…]);找不到配對的保留原樣。一趟掃完、巢狀也一次拆開
    (逐層重掃在三千層巢狀下要好幾秒,r4 修補後的效能檢查)。反引號裡的內容原樣交回,由呼叫端再拆。"""
    pairs = _paren_pairs(text)
    layers, ends, inner, i, n = [[]], [], [], 0, len(text)
    while i < n:
        if ends and i == ends[-1]:
            ends.pop()
            body = "".join(layers.pop())
            if body.strip():
                inner.append(body)
            i += 1
            continue
        nxt = _cmdsub_at(text, i, pairs)
        if nxt is None:
            layers[-1].append(text[i])
            i += 1
            continue
        kind, end = nxt
        _placeholder(layers[-1])
        if kind == "open":
            layers.append([])
            ends.append(end)
            i += 2
        else:
            if kind == "tick" and text[i + 1:end - 1].strip():
                inner.append(text[i + 1:end - 1])
            i = end
    while len(layers) > 1:              # 理論上不會發生(配對表保證會關);保守起見併回外層
        layers[-2].extend(layers.pop())
    return "".join(layers[0]), inner


def _cmdsub_at(text: str, i: int, pairs: dict):
    """位置 i 是不是替換的開頭:回 ("open", 右括號位置)、("arith"/"tick", 結尾之後的位置),都不是回 None。"""
    if text.startswith("$((", i) and (i + 1) in pairs:
        return "arith", pairs[i + 1] + 1
    if text.startswith(("$(", "<(", ">("), i) and (i + 1) in pairs:
        return "open", pairs[i + 1]
    if text[i] == "`":
        close = text.find("`", i + 1)
        if close != -1:
            return "tick", close + 1
    return None


def _placeholder(out: list):
    if not (out and out[-1] == "__LUMOS_CMDSUB__"):
        out.append("__LUMOS_CMDSUB__")   # 相鄰的替換併成一個佔位詞,不拼出超長的詞


class _Sep(str):
    """切詞時就認定的分隔符(`;`、`&&`、`|`、換行、括號…)。引號裡還原回來的同樣字元是一般 str,不會被當成分隔。
    這個 repo 沒有同形先例;用 str 子類別是為了讓「是不是結構」在切詞當下定下來,之後不再看字面猜。"""


class _Redir(str):
    """切詞時就認定的導向運算子(`>`、`>>`、`&>`、`2>&1` 的 `>&`…);引號裡的 `>` 不會變成這個。"""


def _tokens(text: str):
    lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    out = []
    for t in lex:
        if _is_sep(t):
            out.append(_Sep(t))
        elif _is_redirect(t):
            out.append(_Redir(t))
        elif t and all(c in "();<>|&\n" for c in t):
            k = min(t.index(c) for c in "<>" if c in t)   # `)>`、`;>`:前面是分隔、後面是導向
            if t[:k]:
                out.append(_Sep(t[:k]))
            out.append(_Redir(t[k:]))
        else:
            out.append(_unmask(t))
    return out


def _is_sep(tok: str) -> bool:
    return bool(tok) and all(c in "();|&\n" for c in tok)


def _is_redirect(tok: str) -> bool:
    return bool(tok) and all(c in "<>&|" for c in tok) and any(c in "<>" for c in tok)


def _strip_redirects(words):
    """拿掉導向:運算子、它的目標,以及運算子前面的檔案代號(前處理標記過的 `2>` 的 2)。"""
    out, skip = [], False
    for w in words:
        if skip:
            skip = False
            continue
        if isinstance(w, _Redir):
            skip = True
            continue
        if w.startswith(_FD_MARK):
            continue                         # 檔案代號(前處理就標好,不靠「是不是數字」猜:`-m 1 >x` 的 1 是參數)
        out.append(w)
    return out


# ── 可信來源解析(逐字複本,正本說明在收工寫法檢查那支鉤子與 [[Systems/hook信任邊界]];有守衛盯著一字不差)──
def _trusted_lumos():
    import ast as _ast, shutil as _sh, os as _os, stat as _st
    from pathlib import Path as _P

    def _ok(cand, entry_ok=True):
        try:
            p = _P(cand)
            if not p.is_absolute():
                return None          # 相對路徑(PATH 有空項或 .)會從目前目錄、也就是被打開的資料夾解出來(代碼審 r4 資安席 F1)
            if not p.is_file():
                return None
            st = p.stat()
            if hasattr(_os, "getuid") and st.st_uid != _os.getuid():
                return None          # 不是自己的檔
            if st.st_mode & (_st.S_IWGRP | _st.S_IWOTH):
                return None          # 別人可寫 = 別人可換內容
            par = p.parent.stat()
            if hasattr(_os, "getuid") and par.st_uid != _os.getuid():
                return None          # 放在別人的目錄裡
            if par.st_mode & (_st.S_IWGRP | _st.S_IWOTH):
                return None          # 目錄別人可寫 = 可被換掉
            with p.open("rb") as fh:
                head = [fh.readline(65536) for _ in range(3)]
            if not head[0]:
                return None          # 空檔用 Python 跑會安靜回 0,看起來像檢查通過
            if head[1].rstrip() != b"# lumos-managed: entry":
                return str(p)
            # lumos install 裝的入口檔:查詢會走編好的那份,掛鉤一律改叫它第三行寫的原檔,原檔也要過同一套檢查
            return _ok(_ast.literal_eval(head[2].decode("ascii").partition(" = ")[2]), entry_ok=False) if entry_ok else None
        except (OSError, ValueError, SyntaxError, TypeError):
            return None

    found = _sh.which("lumos")
    if found:
        good = _ok(found)
        if good:
            return good
    for base in (_os.environ.get("LUMOS_HOME"), str(_P.home() / "harness" / "lumos-toolchain")):
        if not base:
            continue
        good = _ok(_P(base) / "scripts" / "lumos")
        if good:
            return good
    return None
# ── ★可信來源解析結束★ ────────────────────────────────────────────────


# ── 這支鉤子自己的判讀(以上三段是逐字複本,不要在上面改)──────────────────────────────
_EXES = ("kubectl", "helm")
_KUBECTL_DEPLOY = ("apply", "create", "replace", "patch", "edit", "delete", "set", "scale", "autoscale", "rollout", "expose")
_ROLLOUT_DEPLOY = ("restart", "undo", "pause", "resume")
_HELM_DEPLOY = ("install", "upgrade", "rollback", "uninstall")
_DEPLOY_WORDS = {"kubectl": frozenset(_KUBECTL_DEPLOY), "helm": frozenset(_HELM_DEPLOY)}
_ALL_DEPLOY_WORDS = _KUBECTL_DEPLOY + _HELM_DEPLOY
_LEAD_KEYWORDS = ("do", "then", "else", "elif", "!", "{", "if", "while", "until")
_PLAIN_PREFIX = ("sudo", "command", "nice", "nohup", "time")      # 只認不帶選項的寫法;帶選項就走「未定」
_TIMEOUT_VALUE_OPTS = ("-s", "--signal", "-k", "--kill-after")
_ENV_SKIP_VALUE_OPTS = ("-u", "--unset", "-C", "--chdir")
_ENV_SPLIT_OPTS = ("-S", "--split-string")                        # env -S "…":參數字串會被當成指令,跟殼層同一種處理
_SHELLS = ("bash", "sh", "zsh", "dash", "eval")
# 檔名是 kubectl、helm,或後面接版本號的同一支(kubectl-1.28、helm3、kubectl.exe)
_EXE_ALIAS = re.compile(r"^(kubectl|helm)(?:[-_.]?v?[0-9][0-9A-Za-z_.]*|\.exe)?$")
# 只讀或只動本機的子指令:不在這張表、也不是部署子指令的(外掛等),後面又出現部署字樣就記未定
_READONLY_SUBS = {
    "kubectl": frozenset(("get", "describe", "logs", "top", "explain", "version", "api-resources", "api-versions",
                          "cluster-info", "config", "diff", "wait", "auth", "port-forward", "exec", "cp", "proxy", "attach",
                          "completion", "kustomize", "plugin", "events", "options", "help")),
    "helm": frozenset(("list", "ls", "status", "get", "history", "show", "inspect", "template", "lint", "repo", "search",
                       "version", "env", "dependency", "dep", "pull", "fetch", "package", "plugin", "completion", "verify",
                       "test", "create", "help", "diff")),      # diff:helm-diff 外掛,只比對不改叢集
}
# 同一次呼叫裡會改「kubectl 指到哪個叢集」的東西:有就整次呼叫的部署都記未定(鉤子是事後才讀本機設定,分不出各段當時指到哪)
_RETARGET_EXES = ("kubectx", "kubens", "kubie")
_ENV_BUILTINS = ("export", "declare", "typeset", "readonly", "local", "unset")
_RETARGET_WORDS = ("get-credentials", "update-kubeconfig")         # az aks / gcloud container clusters / aws eks
_CONFIG_KEEP = ("view", "get-contexts", "current-context", "get-clusters", "get-users", "use-context", "use")
# Kubernetes 物件名(RFC 1123 子網域):小寫英數開頭與結尾,中間可有 - 與 .;叢集代號沒有規格,只收常見字元而且不准 - 開頭。
# 結尾用 \Z($ 會放過結尾的換行);主程式有同樣兩條,守衛 t_deploy_name_rules_reject_trailing_newline_and_match 盯著兩份相同
_K8S_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?\Z")
_CTX_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.:/@=+-]{0,199}\Z")
# 不屬於任何 namespace 的資源:設定檔裡沒寫 namespace 時不拿預設的來補
_CLUSTER_KINDS = frozenset(("Namespace", "ClusterRole", "ClusterRoleBinding", "CustomResourceDefinition", "PersistentVolume",
                            "StorageClass", "PriorityClass", "IngressClass", "RuntimeClass", "CSIDriver", "Node", "APIService",
                            "ValidatingWebhookConfiguration", "MutatingWebhookConfiguration", "ClusterIssuer"))
_STDIN_SHELL = "stdin-shell"
_INERT_EXES = frozenset(("echo", "printf", "grep", "egrep", "fgrep", "rg", "man"))     # 參數只是字,不會被執行
_SHELL_VALUE_OPTS = ("--rcfile", "--init-file")                                      # 殼層自己帶值的長選項(短的看最後一個字母是不是 o、O)
_NS_MAX = 50                        # 一段指令最多分開記這麼多個 namespace,超過整筆記未定
# 換叢集但不換叢集代號的旗標(helm 的直連位址出處:helm 官方指令參考的全域旗標)
_OTHER_CLUSTER_FLAGS = {"kubectl": ("--cluster", "-s", "--server"), "helm": ("--kube-apiserver",)}
_FEED_EXES = (*_SHELLS, "source", ".")                                                # 會把別的指令印出來的字拿去執行的
_WORKLOAD_MAX = 10                  # 驗收指令最多逐個指名這麼多個工作負載,超過改驗整個 namespace
# 待驗收留的指令原文裡,這些旗標帶的值常是密碼:存之前遮掉(只留旗標名與鍵名)
_SECRET_FLAGS = re.compile(r"(--(?:from-literal|set|set-string|set-json|set-literal|set-file|docker-password|password|token|kube-token)"
                           r"(?:=|(?:\\\n|\s)+))([A-Za-z0-9_.\[\]-]+=)?"
                           r"(?:\$'(?:[^'\\]|\\.)*(?:'|$)|'[^']*'|\"(?:[^\"\\]|\\.)*\"|\\.|'[^']*$|\"(?:[^\"\\]|\\.)*$|[^\s'\"\\])+", re.S)
_GLOBAL_VALUE_FLAGS = {
    "kubectl": ("--context", "--kubeconfig", "-n", "--namespace", "--cluster", "--user", "-s", "--server", "--as",
                "--request-timeout"),
    "helm": ("--kube-context", "--kubeconfig", "-n", "--namespace"),
}
# 子指令後面會吃掉下一個詞當值的旗標(只用來分辨哪些詞是位置參數;漏列的後果是多讀或少讀一個工作負載名)
_OTHER_VALUE_FLAGS = ("-l", "--selector", "-o", "--output", "-p", "--patch", "--type", "-c", "--container", "--image",
                      "--field-selector", "--timeout", "--grace-period", "--replicas", "--values", "--set", "--version",
                      "--cluster", "--user", "-s", "--server", "--as", "--request-timeout", "--field-manager",
                      "--patch-file", "--to-revision", "--cascade", "--overrides", "--port", "--target-port", "--name")
_DRYRUN_EXEMPT = ("client", "server", "true")                     # 照字面比對、分大小寫;不在表上的值照算部署
_DEPLOY_KINDS = ("deploy", "deployment", "deployments", "deployment.apps", "deployments.apps")
_NAME_SUBS = ("set", "rollout", "scale", "patch", "edit", "delete")
_NS_KINDS = ("namespace", "namespaces", "ns")
_MANIFEST_EXTS = (".yaml", ".yml", ".json")
_ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_DOC_SPLIT = re.compile(r"(?m)^---[ \t]*(?:#.*)?$")
_UNKNOWN_SEG = "unknown"
_CMD_KEEP = 1000                    # 原始指令只留前這麼多字
_LINE_MAX = 3500                    # 一行待驗收以 UTF-8 計的上限(留在一次 write 的原子範圍內)
_OUT_MAX = 4 * 1024 * 1024          # 讀檔與 kustomize 輸出最多看這麼多位元組
_FILES_MAX = 200                    # -f 給資料夾時最多讀幾支檔
_DIRS_MAX = 2000                    # -R 往下最多走幾個資料夾
_DEFAULT_BUDGET = 15.0
_HOOK_NAME = "deploy-verify-hook"


def _prefilter(text: str) -> bool:
    """字串裡同時有 kubectl 或 helm,以及任一個部署子指令的字樣才往下。只是省成本的預篩,不是判定。"""
    if "kubectl" not in text and "helm" not in text:
        return False
    return any(w in text for w in _ALL_DEPLOY_WORDS)


def _lit(value):
    """字面值就回它(被保護的 `$` 還原);含變數、指令替換或是空的回 None。"""
    if not isinstance(value, str) or not value or "$" in value or "__LUMOS_CMDSUB__" in value:
        return None
    return value.replace(_LIT_DOLLAR, "$")


def _split_segments(toks):
    out, seg = [], []
    for t in toks:
        if isinstance(t, _Sep):
            if seg:
                out.append(seg)
            seg = []
        else:
            seg.append(t)
    if seg:
        out.append(seg)
    return [_strip_redirects(s) for s in out]


def _skip_prefix(words):
    """跳過段首的殼層關鍵字、變數賦值與前綴指令。回 (執行檔位置, KUBECONFIG 賦值或 None, 有沒有 env -S)。"""
    i, n, kc, split = 0, len(words), None, False
    while i < n and words[i] in _LEAD_KEYWORDS:
        i += 1
    while i < n:
        w = words[i]
        if _ENV_ASSIGN.match(w):
            if w.startswith("KUBECONFIG="):
                kc = w.split("=", 1)[1]
            i += 1
        elif w == "timeout":
            i += 1
            while i < n and words[i].startswith("-"):
                i += 2 if words[i] in _TIMEOUT_VALUE_OPTS else 1
            i += 1                                   # 秒數
        elif w == "env":
            i += 1
            while i < n and (words[i].startswith("-") or _ENV_ASSIGN.match(words[i])):
                if words[i].startswith("KUBECONFIG="):
                    kc = words[i].split("=", 1)[1]
                if words[i] in _ENV_SPLIT_OPTS:
                    split = True
                i += 2 if words[i] in _ENV_SKIP_VALUE_OPTS else 1
        elif w in _PLAIN_PREFIX and i + 1 < n and not words[i + 1].startswith("-"):
            i += 1
        else:
            break
    return i, kc, split


def _mentions_deploy(text: str) -> bool:
    return any(e in text and any(w in text for w in _DEPLOY_WORDS[e]) for e in _EXES)


def _inner_var_deploy(arg: str) -> bool:
    """交給殼層的一整段字裡有 `$`(就算外層用單引號保護,裡面那個殼層還是會展開)而且有部署字樣:執行檔可能是變數。"""
    return _LIT_DOLLAR in arg and any(w in _ALL_DEPLOY_WORDS for w in arg.split())


def _shell_code_unknown(rest, is_eval=False) -> bool:
    """交給殼層(bash、sh、eval…)的東西,看不看得出它會不會跑部署:任何一個參數寫著部署指令,或程式本身含變數,就回 True。
    程式是哪個參數:選項全部跳過之後的第一個詞(bash 手冊〈Invoking Bash〉:-c 的指令字串是第一個不是選項的參數,-c 後面還可以接別的選項);
    有 -c 時它是一段程式(單引號保護的變數裡面的殼層照樣會展開),沒有 -c 時是腳本路徑(路徑是變數就不知道跑哪支)。eval 的每個參數都是程式。
    那之後的參數是資料,是變數也不算;整個是指令替換的(eval "$(minikube docker-env)")這裡不算,裡面那條指令由呼叫端另外判。"""
    if any(_mentions_deploy(a) or _inner_var_deploy(a) for a in rest):
        return True
    if is_eval:
        return any("$" in a or _LIT_DOLLAR in a for a in rest)
    k, is_code = 0, False
    while k < len(rest):
        a = rest[k]
        if a[:1] not in ("-", "+") or len(a) == 1:
            break
        short = not a.startswith("--")
        is_code = is_code or (short and a[0] == "-" and "c" in a[1:])
        k += 2 if a in _SHELL_VALUE_OPTS or (short and a[-1] in "oO") else 1
    code = rest[k] if k < len(rest) else ""
    if "$" in code:
        return True
    # 單引號保護的變數:只有站在指令位置(那一小段的第一個詞)或交給 eval 才算程式是變數;echo $HOME 這種當參數的不算
    heads = [piece.split() for piece in re.split(r"[;&|\n]+", code)] if is_code else []
    return any(h and (h[0].startswith(_LIT_DOLLAR) or (h[0] == "eval" and _LIT_DOLLAR in " ".join(h))) for h in heads)


def _first_exe(words) -> str:
    i = _skip_prefix(words)[0]
    return os.path.basename(words[i]) if i < len(words) else ""


def _redact(cmd: str) -> str:
    return _SECRET_FLAGS.sub(lambda m: m.group(1) + (m.group(2) or "") + "***", cmd)


def _exe_of(word):
    """這個詞是不是 kubectl 或 helm(含帶版本號的檔名);是就回 "kubectl" 或 "helm"。"""
    m = _EXE_ALIAS.match(os.path.basename(word)) if isinstance(word, str) else None
    return m.group(1) if m else None


def _loose_deploy(text: str) -> bool:
    """一段文字裡(引號內、多行輸入的本文)有沒有「kubectl 或 helm,後面接它的部署子指令」:照空白與殼層符號切開來看。"""
    toks = [t for t in re.split(r"[\s;|&()<>\"'`=]+", text) if t]
    for k, t in enumerate(toks):
        exe = _exe_of(t)
        if exe and any(x in _DEPLOY_WORDS[exe] for x in toks[k + 1:]):
            return True
    return False


def _bare_exe_then_deploy(words) -> bool:
    """段裡後面某個詞是 kubectl 或 helm,而且從它起算是一條部署指令。
    前面多了 xargs、sudo 這類東西,旗標可能被改寫,所以呼叫端只記未定;只是把字印出來或拿來找字的(echo、grep)不算。"""
    if os.path.basename(words[0]) in _INERT_EXES:
        return False
    for k in range(1, len(words)):
        if _exe_of(words[k]):
            kind = _classify(words[k:])
            if kind == _UNKNOWN_SEG or (isinstance(kind, dict) and "use" not in kind):
                return True
    return False


def _retargets(words) -> bool:
    """這一段會不會改掉 kubectl 之後指到的叢集(換 KUBECONFIG、kubectx、kubectl config 的寫入子指令、雲端取憑證)。"""
    k = 0
    while k < len(words) and words[k] in _LEAD_KEYWORDS:
        k += 1
    if k < len(words) and words[k] in _ENV_BUILTINS:
        return any(w == "KUBECONFIG" or w.startswith("KUBECONFIG=") for w in words[k + 1:])
    i, kc, _split = _skip_prefix(words)
    if i >= len(words):
        return kc is not None                        # 單獨一段的 KUBECONFIG=…(沒有接指令)
    if os.path.basename(words[i]) in _RETARGET_EXES or any(w in _RETARGET_WORDS for w in words[i + 1:]):
        return True
    if _exe_of(words[i]) == "kubectl":
        pos = [a for a in words[i + 1:] if not a.startswith("-")]
        if "config" in pos:
            after = pos[pos.index("config") + 1:]
            return bool(after) and after[0] not in _CONFIG_KEEP
    return False


def _scan_args(args, helm):
    """把旗標與位置參數分開。`--` 之後是容器裡的指令,不看。"""
    got = {"ns": [], "ctx": [], "kc": [], "all": False, "f": [], "k": [], "rec": False, "dry": None, "help": False, "other": False, "pos": []}
    ctx_flag = "--kube-context" if helm else "--context"
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            break
        if not a.startswith("-") or a == "-":
            got["pos"].append(a)
            i += 1
            continue
        name, eq, val = a.partition("=")
        if eq:
            take = val
        elif i + 1 < n:
            take = args[i + 1]
        else:
            take = ""
        used = 1 if eq else 2
        short_cluster = (not helm and not eq and not a.startswith("--") and len(a) > 2 and a[1:].isalpha()
                         and not a.startswith("-n"))
        if name in ("-n", "--namespace"):
            got["ns"].append(take)
        elif not a.startswith("--") and a.startswith("-n") and len(name) > 2 and not eq:
            got["ns"].append(a[2:])
            used = 1
        elif not helm and not eq and not a.startswith("--") and len(a) > 2 and a[1] == "s":
            got["other"] = True                      # `-s網址` 黏在一起的寫法
            used = 1
        elif not helm and not eq and not a.startswith("--") and len(a) > 2 and a[1] in "fk":
            got[a[1]].append(a[2:])                  # `-f檔名`、`-k資料夾` 黏在一起的寫法
            used = 1
        elif name == ctx_flag:
            got["ctx"].append(take)
        elif name == "--kubeconfig":
            got["kc"].append(take)
        elif name in ("-A", "--all-namespaces"):
            got["all"] = got["all"] or not helm
            used = 1
        elif name in ("-h", "--help"):
            got["help"] = True
            used = 1
        elif name == "--dry-run":
            got["dry"] = val if eq else ""           # 只有等號寫法才帶值
            used = 1
        elif name in ("-R", "--recursive"):
            got["rec"] = True
            used = 1
        elif not helm and name in ("-f", "--filename"):
            got["f"].append(take)
        elif not helm and name in ("-k", "--kustomize"):
            got["k"].append(take)
        elif short_cluster:                          # `-Rf 資料夾` 這種黏在一起的短旗標
            got["rec"] = got["rec"] or "R" in a
            if a[-1] in "fk":
                got[a[-1]].append(take)
            else:
                used = 1
        elif helm and name in ("-f",):
            pass                                     # helm 的 -f 是 values 檔,不是要部署的資源
        elif name in _OTHER_CLUSTER_FLAGS["helm" if helm else "kubectl"]:
            got["other"] = True                      # 不經叢集代號直接指到別的叢集:kubeconfig 讀出來的目標不算數
        elif name in _OTHER_VALUE_FLAGS:
            pass
        else:
            used = 1
        i += used
    return got


def _classify(words):
    """一段指令是什麼:None=跟部署無關;"unknown"=認不出但有部署字樣;dict=部署指令或 use-context。"""
    i, kc_env, split = _skip_prefix(words)
    if i >= len(words):
        # 整段只有變數賦值:值裡寫著部署指令(cmd="kubectl apply …",之後 eval)就記未定
        return _UNKNOWN_SEG if any(_loose_deploy(w.split("=", 1)[1]) for w in words if _ENV_ASSIGN.match(w)) else None
    exe = _exe_of(words[i])
    if exe is None:
        rest = words[i + 1:]
        if _lit(words[i]) is None:                   # 執行檔本身是變數或指令替換($K apply、$(which kubectl) apply)
            return _UNKNOWN_SEG if any(x in _ALL_DEPLOY_WORDS for x in rest) else None
        if os.path.basename(words[i]) in _SHELLS or split:
            if _shell_code_unknown(rest, os.path.basename(words[i]) == "eval"):
                return _UNKNOWN_SEG                  # bash -c "…部署…"、eval "$cmd"、bash -c "$K apply …"
            if not [a for a in rest if not a.startswith("-")] and os.path.basename(words[i]) != "eval":
                return _STDIN_SHELL                  # 沒給腳本:指令從標準輸入來(多行輸入、管線),由呼叫端看原文決定
        return _UNKNOWN_SEG if _bare_exe_then_deploy(words[i:]) else None
    helm = exe == "helm"
    args, p = words[i + 1:], 0
    while p < len(args) and args[p].startswith("-"):
        name, eq, _ = args[p].partition("=")
        if name in _GLOBAL_VALUE_FLAGS[exe]:
            p += 1 if eq else 2
        elif not args[p].startswith("--") and args[p].startswith("-n") and len(args[p]) > 2:
            p += 1
        elif any(x in _DEPLOY_WORDS[exe] for x in args[p + 1:]):
            return _UNKNOWN_SEG                      # 子指令前有不在名單上的旗標:分不出下一個詞是值還是子指令
        else:
            return None
    if p >= len(args):
        return None
    got = _scan_args(args, helm)
    sub, pos = args[p], got["pos"][1:]
    if got["help"]:
        return None
    if _lit(sub) is None:
        # 第一個詞是變數:可能是子指令(kubectl $ACTION -f x.yaml),也可能只是放旗標的變數;後面緊接只讀子指令的當成旗標,其餘不知道做什麼
        return None if pos and pos[0] in _READONLY_SUBS[exe] else _UNKNOWN_SEG
    if not helm and sub == "config":
        if pos and pos[0] in ("use-context", "use"):
            return {"use": pos[1] if len(pos) > 1 else ""}
        return None
    if sub not in _DEPLOY_WORDS[exe]:
        # 不認得的子指令(外掛,例 helm secrets upgrade)後面有部署字樣:記未定
        return _UNKNOWN_SEG if sub not in _READONLY_SUBS[exe] and any(x in _DEPLOY_WORDS[exe] for x in pos) else None
    if sub == "rollout" and not (pos and pos[0] in _ROLLOUT_DEPLOY):
        return None
    if got["dry"] is not None and (got["dry"] == "" or got["dry"] in _DRYRUN_EXEMPT):
        return None
    got.update({"helm": helm, "sub": sub, "pos": pos, "kc_env": kc_env})
    return got


def _clean_scalar(text: str):
    """YAML 一行裡冒號後面的值:去掉行尾註解與引號;看不懂(流式寫法、範本、變數)回 None。"""
    v = text.strip()
    if v[:1] in ("'", '"'):
        end = v.find(v[0], 1)
        if end == -1:
            return None
        v = v[1:end]
    else:
        v = re.split(r"\s#", v, maxsplit=1)[0].strip()
    if any(c in v for c in "{}[]$&*|>"):
        return None
    return v


def _scan_yaml_doc(doc: str):
    """一份 YAML 文件 → (kind, name, namespace);空文件回 ();看不懂回 None。只看頂層 kind 與 metadata 底下第一層。"""
    kind, meta, in_meta, indent, seen = None, {}, False, None, False
    for line in doc.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        seen = True
        if line[0] not in " \t":
            in_meta, indent = False, None
            if line.startswith("metadata:"):
                if line[len("metadata:"):].split("#", 1)[0].strip():
                    return None                      # metadata: {…} 這種寫在同一行的
                in_meta = True
            elif line.startswith("kind:"):
                kind = _clean_scalar(line[len("kind:"):])
                if not kind:
                    return None
            continue
        if not in_meta:
            continue
        cur = len(line) - len(line.lstrip(" \t"))
        if indent is None:
            indent = cur
        if cur != indent:
            continue
        m = re.match(r"(name|namespace):(.*)$", line.strip())
        if m:
            val = _clean_scalar(m.group(2))
            if val is None:
                return None
            meta[m.group(1)] = val
    if not seen:
        return ()
    if not kind or kind == "List":
        return None
    return (kind, meta.get("name", ""), meta.get("namespace", ""))


def _scan_json_obj(obj, out) -> bool:
    if isinstance(obj, list):
        return all(_scan_json_obj(x, out) for x in obj)
    if not isinstance(obj, dict) or not isinstance(obj.get("kind"), str):
        return False
    if isinstance(obj.get("items"), list) and obj["kind"].endswith("List"):
        return all(_scan_json_obj(x, out) for x in obj["items"])
    meta = obj.get("metadata") if isinstance(obj.get("metadata"), dict) else {}
    name, ns = meta.get("name", ""), meta.get("namespace", "")
    if not isinstance(name, str) or not isinstance(ns, str):
        return False
    out.append((obj["kind"], name, ns))
    return True


def _scan_manifest(text: str):
    """設定檔文字 → [(kind, name, namespace)…];看不懂回 None。零依賴,所以 YAML 只逐行找需要的那幾個鍵。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.lstrip()[:1] in ("{", "["):
        out = []
        try:
            ok = _scan_json_obj(json.loads(text), out)
        except (ValueError, RecursionError):
            return None
        return out if ok else None
    if "{{" in text:
        return None                                  # 範本(helm chart)不是可以直接讀的設定檔
    out = []
    for doc in _DOC_SPLIT.split(text):
        got = _scan_yaml_doc(doc)
        if got is None:
            return None
        if got:
            out.append(got)
    return out


def _cmdline_deployments(seg):
    """指令列上指名的 Deployment(deploy/名字、deployment 名字 這類寫法);其他種類不記。"""
    if seg["helm"] or seg["sub"] not in _NAME_SUBS:
        return []
    names, pos = [], seg["pos"]
    for k, p in enumerate(pos):
        kind, slash, name = p.partition("/")
        if slash:
            if kind.lower() in _DEPLOY_KINDS and _lit(name):
                names.append(_lit(name))
        elif p.lower() in _DEPLOY_KINDS:
            names += [_lit(x) for x in pos[k + 1:] if "/" not in x and "=" not in x and _lit(x)]
            break
    return names


class _OutputTooBig(Exception):
    """子程序的輸出超過上限。"""


# ── 子程序與寫待驗收:讀指令那邊與收工讀叢集共用(開、限量讀、收掉程序群組、接中斷訊號、附加寫入)──
def _left_secs() -> float:
    """還剩幾秒(可以是負的:用來判「時間用完」,所以不用有 1 秒下限的 _inner_budget)。"""
    import time as _tm
    return _outer_budget(_DEFAULT_BUDGET) * _BUDGET_RATIO - (_tm.monotonic() - (_BUDGET_START or _tm.monotonic()))


# 開程序期間收到的結束訊號先記在這裡、開完當場補收(見 _spawn_kubectl);跟收工 lint 鉤子 _on_sigterm 同一套做法、同樣的鍵名
_STATE = {"spawning": False, "pending": False}


def _spawn_kubectl(args, cwd, env, into=None):
    """開一支 kubectl;回 (程序或 None, 是不是找不到 kubectl)。標準輸入接空(要人輸入的憑證外掛直接報錯、不會停住)、錯誤輸出丟掉。
    into:呼叫端收程序的清單,開出來當場放進去(還在「開程序中」的狀態裡),之後收到訊號時呼叫端收得到它。
    ★開程序到登記之間收到的訊號先記下、開完當場補收★(代碼審 r1 資源席):那時呼叫端還沒拿到程序,處理器直接丟 SystemExit 會讓
    kubectl 與它的子程序變孤兒;處理器在開程序期間只記下,這裡開完就收掉這支的群組再丟 SystemExit(0)。
    不用 pthread_sigmask 擋訊號:被擋的遮罩會被子程序繼承(收工 lint 鉤子 2026-11-06 自測踩過)。
    補收放在 finally:開程序丟的不是 OSError 時也照樣補收,記下的訊號不會被那個例外吞掉(代碼審 r2 資源席)。"""
    proc, missing = None, False
    _STATE["spawning"] = True
    try:
        try:
            # 直接給名字、讓系統照清過的 PATH 找(不自己查路徑:這支鉤子受「解析函式以外不准查執行檔位置」那道守衛管)。
            # 自成一個程序群組:逾時要連它叫起來的子程序(kustomize 抓遠端時的 git、憑證外掛)一起收掉。
            proc = subprocess.Popen(["kubectl", *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, cwd=cwd, env=env, start_new_session=True)
            if into is not None:
                into.append(proc)
        except FileNotFoundError:
            missing = True
        except OSError:
            pass
    finally:
        _STATE["spawning"] = False
        if _STATE["pending"]:
            if proc is not None:
                _kill_group(proc)
            raise SystemExit(0)
    return proc, missing


def _read_capped(proc, left):
    """邊讀邊數 proc 的標準輸出,不整段收進記憶體:讀完回位元組,超過上限丟 _OutputTooBig,時間用完丟 TimeoutExpired。"""
    import select
    import time as _tm
    end, parts, size, fd = _tm.monotonic() + left, [], 0, proc.stdout.fileno()
    while True:
        rest = end - _tm.monotonic()
        if rest <= 0 or not select.select([fd], [], [], rest)[0]:
            raise subprocess.TimeoutExpired("kubectl", left)
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        size += len(chunk)
        if size > _OUT_MAX:
            raise _OutputTooBig
        parts.append(chunk)
    proc.wait(timeout=max(0.1, end - _tm.monotonic()))
    return b"".join(parts)


def _signal_group(proc):
    """對 proc 的整個程序群組送結束訊號(不等)。"""
    import signal
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, AttributeError):                # 群組已經不在,或平台沒有 killpg:退回只殺直接子程序
        try:
            proc.kill()
        except OSError:
            pass


def _kill_group(proc):
    _signal_group(proc)
    try:
        proc.wait(timeout=2)
    except Exception:
        pass


def _kill_groups(procs, grace):
    """收掉好幾個群組:先對每個都送結束訊號、全部送完才等,等待合計 grace 秒(不是每支各等)。"""
    import time as _tm
    for p in procs:
        _signal_group(p)
    end = _tm.monotonic() + grace
    for p in procs:
        try:
            p.wait(timeout=max(0.01, end - _tm.monotonic()))
        except Exception:
            pass


def _close_stdout(procs):
    """關掉這幾支程序的標準輸出管道(已關或關不了的略過)。"""
    for p in procs:
        try:
            p.stdout.close()
        except OSError:
            pass


def _exit_on_signals():
    """接住 SIGTERM、SIGHUP、SIGINT 改成正常結束(外層逾時、關終端、Ctrl-C):kubectl 開在自己的程序群組,鉤子被砍時不會跟著死,
    改成丟 SystemExit 才走得到呼叫端收掉群組的那段。平台沒有的那一種跳過,不連累其他。SIGKILL 接不到。
    正在開 kubectl 時只記下、不丟(那支還沒交到呼叫端手上),由 _spawn_kubectl 開完補收。"""
    import signal

    def _bye(_sig, _frm):
        if _STATE["spawning"]:
            _STATE["pending"] = True
            return
        raise SystemExit(0)
    for sig in [x for x in (getattr(signal, n, None) for n in ("SIGTERM", "SIGHUP", "SIGINT")) if x is not None]:
        try:
            signal.signal(sig, _bye)
        except (ValueError, OSError):
            pass


def _line_of(rec) -> bytes:
    """一筆待驗收序列化成一行(UTF-8,結尾換行)。"""
    return (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8", "replace")


def _append_pending(sh, d, sid, lines):
    """把幾行附加寫進這個會談的待驗收檔(一行一次 write,留在原子範圍內;不跟著符號連結);全寫成功回 None,否則回說明。"""
    if not sid or not sh._stop_dir_ok(d):
        return "快取目錄不可信或會談編號不能當檔名,待驗收沒寫"
    try:
        fd = os.open(str(d / (sid + ".pending.jsonl")), os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as e:
        return "待驗收檔打不開:" + type(e).__name__
    try:
        for line in lines:
            os.write(fd, line)
    except OSError as e:
        return "待驗收寫入失敗:" + type(e).__name__
    finally:
        os.close(fd)
    return None


class _Recorder:
    """一次 Bash 呼叫的判讀與寫入。每定好一筆就立刻寫,不等全部判完(中途被砍時前面的已經在檔裡)。"""

    def __init__(self, event, root, shared):
        self.root, self.sh = root, shared
        self.cmd = event["tool_input"]["command"]
        self.cwd0 = event.get("cwd") if isinstance(event.get("cwd"), str) else None
        self.sid = shared._mark_name(event.get("session_id") or "")
        self.failed = event.get("hook_event_name") == "PostToolUseFailure"
        self.seen, self.views, self.uses = {}, {}, []
        self.retarget = False
        self.with_start = False
        self.kubectl = None
        self.dir = None
        self.scans = {}                              # (路徑, 要不要往下走) → 掃出來的物件清單或 None:同一支檔被很多段指到只讀一次

    # ── 子程序(只有 kubectl config view 與 kubectl kustomize 兩種;開、讀、收掉用模組層那幾支共用的)──
    _read_capped = staticmethod(_read_capped)
    _kill_group = staticmethod(_kill_group)

    def _left(self) -> float:
        return _left_secs()

    def _kubectl(self, args, cwd, kc_env):
        left = self._left()
        if left <= 0.2:
            mark("timeout", "時間用完,剩下的部署記成未定")
            return None
        if self.kubectl == "":          # 上一次就找不到 kubectl:不再試
            return None
        env = dict(os.environ)
        if kc_env is not None:
            env["KUBECONFIG"] = kc_env
        got = []                                     # 開出來當場登記在這裡:開完到進 try 之間收到訊號也收得到
        try:
            proc = self._spawn(args, cwd, env, got)
            if proc is None:
                return None
            out = self._read_capped(proc, left)
        except (subprocess.TimeoutExpired, _OutputTooBig):
            self._kill_group(got[0])
            mark("timeout", "kubectl " + args[0] + " 逾時或輸出超過上限,這一段記成未定")
            return None
        except BaseException:
            for p in got:
                self._kill_group(p)
            raise
        finally:
            _close_stdout(got)
        if proc.returncode != 0:
            return None
        return out.decode("utf-8", "replace")

    def _spawn(self, args, cwd, env, into=None):
        proc, missing = _spawn_kubectl(args, cwd or self.cwd0, env, into)
        if missing:
            self.kubectl = ""                        # 找不到 kubectl:之後不再試
        return proc

    def _view(self, ctx, kc_flag, kc_env, cwd):
        """讀本機 kubeconfig:回 (context 名, 預設 namespace) 或 None。不連叢集。"""
        key = (ctx, kc_flag, kc_env, cwd)
        if key not in self.views:
            args = ["config", "view", "--minify", "-o", "json"]
            if ctx:
                args += ["--context", ctx]
            if kc_flag:
                args += ["--kubeconfig", kc_flag]
            self.views[key] = self._parse_view(self._kubectl(args, cwd, kc_env))
        return self.views[key]

    @staticmethod
    def _parse_view(out):
        try:
            data = json.loads(out) if out else None
            ent = data["contexts"][0]
            name, ns = ent["name"], (ent.get("context") or {}).get("namespace") or "default"
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError):
            return None
        return (name, ns) if isinstance(name, str) and name and isinstance(ns, str) else None

    # ── 路徑 ──
    @staticmethod
    def _join(cwd, path):
        path = os.path.expanduser(path)
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(cwd, path)) if cwd else None

    def _scan_files(self, target, cwd, recursive):
        """-f 的目標 → 掃出來的物件清單 [(kind, name, namespace)…];讀不到、看不懂、時間用完回 None。同一個目標只做一次。"""
        if target == "-" or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", target):
            return None
        path = self._join(cwd, target)
        if not path:
            return None
        key = (path, bool(recursive))
        if key not in self.scans:
            self.scans[key] = self._scan_path(path, recursive)
        return self.scans[key]

    def _scan_path(self, path, recursive):
        import stat
        try:
            files = self._list_files(path, recursive) if os.path.isdir(path) else [path]
            if not files:
                return None
            found = []
            for f in files:
                if self._left() <= 0.2:
                    mark("timeout", "時間用完,設定檔沒讀完,這一段記成未定")
                    return None
                if not stat.S_ISREG(os.stat(f).st_mode):
                    return None                      # 管線檔、裝置檔:開了會卡住
                with open(f, "rb") as fh:
                    objs = _scan_manifest(fh.read(_OUT_MAX).decode("utf-8", "replace"))
                if not objs:
                    return None
                found += objs
            # 重複的物件(種類、名字、namespace 都一樣)只留第一個:同一支檔被很多段指到時,每段都要把這份清單走一遍,
            # 一支 4MB 的檔重複同一份設定 3.8 萬次、被 600 段指到,不去重就是兩千多萬次比對;去重不改結果(每段對同一物件做第二次不會多記什麼)
            return list(dict.fromkeys(found))
        except OSError:
            return None

    def _list_files(self, path, recursive):
        """資料夾裡的設定檔路徑;太多或時間快用完回 None(不硬走完整棵樹,這一段記未定)。"""
        files, walked = [], 0
        for base, dirs, names in os.walk(path):
            files += [os.path.join(base, x) for x in sorted(names) if x.endswith(_MANIFEST_EXTS)]
            walked += 1
            if len(files) > _FILES_MAX or walked > _DIRS_MAX or self._left() <= 0.5:
                return None
            if not recursive:
                break
            dirs.sort()
        return files

    # ── 一段部署指令 → 幾筆待驗收 ──
    def _resolve(self, seg, idx, cwd):
        """回 (叢集代號或 None, [namespace…] 或 "all" 或 None, Deployment 名清單, kubeconfig 旗標值, 環境變數值)。"""
        names = _cmdline_deployments(seg)
        kc_flag = kc_env = None
        bad = False
        if seg["kc"]:
            kc_flag = _lit(seg["kc"][-1]) and self._join(cwd, _lit(seg["kc"][-1]))
            bad = bad or not kc_flag
        if seg["kc_env"] is not None:
            kc_env = _lit(seg["kc_env"])
            bad = bad or not kc_env
            if kc_env and not cwd and any(not os.path.isabs(os.path.expanduser(x)) for x in kc_env.split(os.pathsep) if x):
                bad = True
        if bad:
            return None, None, names, kc_flag, kc_env
        explicit = None
        if seg["ctx"]:
            explicit = _lit(seg["ctx"][-1])
            if not explicit:
                return None, self._plain_ns(seg), names, kc_flag, kc_env
        else:
            before = [u for k, u in self.uses if k < idx]
            if before:
                explicit = _lit(before[-1])
            if (not before and self.uses) or (before and not explicit):
                return None, self._plain_ns(seg), names, kc_flag, kc_env
        state = {"view": False}

        def view():
            if state["view"] is False:
                state["view"] = self._view(explicit, kc_flag, kc_env, cwd)
            return state["view"]

        nss = self._namespaces(seg, cwd, view, names, kc_env)
        ctx = explicit
        if not ctx:
            v = view()
            ctx = v[0] if v else None
        return ctx, nss, names, kc_flag, kc_env

    @staticmethod
    def _plain_ns(seg):
        """叢集代號已經讀不出時,namespace 只記指令上明寫的(供人看),不再開子程序。"""
        if seg["ns"]:
            v = _lit(seg["ns"][-1])
            return [v] if v else None
        return None

    def _namespaces(self, seg, cwd, view, names, kc_env):
        if seg["ns"]:
            v = _lit(seg["ns"][-1])
            return [v] if v else None
        if seg["all"]:
            return "all"
        pos = seg["pos"]
        if not seg["helm"] and seg["sub"] == "delete" and pos:
            kind, slash, one = pos[0].partition("/")
            if kind.lower() in _NS_KINDS:
                got = [one] if slash else pos[1:]
                lits = [_lit(x) for x in got]
                return lits if lits and all(lits) else None
        if seg["k"] or seg["f"]:
            texts = []
            for d in seg["k"]:
                path = _lit(d) and self._join(cwd, _lit(d))
                out = self._kubectl(["kustomize", path], cwd, kc_env) if path else None
                if out is None:
                    return None
                texts.append(out)
            found = []
            for t in texts:
                objs = _scan_manifest(t)
                if not objs:
                    return None
                found += objs
            for f in seg["f"]:
                objs = self._scan_files(_lit(f), cwd, seg["rec"]) if _lit(f) else None
                if objs is None:
                    return None
                found += objs
            nss, have, by = {}, set(names), {}
            for i, (kind, name, ns) in enumerate(found):
                # 同一支幾萬個不同物件的檔被幾百段指到時,去重幫不上、每段都要走一遍:每走一批看一次剩餘時間,用完這段記未定(跟讀檔迴圈同一條線)
                if not i % 4096 and self._left() <= 0.2:
                    mark("timeout", "時間用完,設定檔裡的物件沒看完,這一段記成未定")
                    return None
                dep = kind == "Deployment" and name
                if dep and name not in have:
                    have.add(name)
                    names.append(name)
                if kind in _CLUSTER_KINDS:
                    if kind != "Namespace" or seg["sub"] != "delete" or not name:
                        continue                     # 不屬於任何 namespace 的資源:沒有工作負載可驗
                    ns = name                        # 刪掉整個 namespace:裡面的工作負載跟著沒了,記那個 namespace
                if not ns:
                    v = view()
                    if not v:
                        return None
                    ns = v[1]
                nss[ns] = True
                if dep:
                    by.setdefault(ns, {})[name] = True
            self.by_ns = by if len(nss) > 1 else None   # 分在幾個 namespace:每一筆只記自己那個 namespace 的名字
            return list(nss)
        v = view()
        return [v[1]] if v else None

    # ── 寫入 ──
    def _write(self, ctx, ns, scope, names, kc_flag, kc_env, why=""):
        import time as _tm
        rec = {"id": os.urandom(4).hex(), "sid": self.sid, "repo": str(self.root), "context": ctx, "namespace": ns,
               "scope": scope, "deployments": names[:50], "kubeconfig_flag": kc_flag, "kubeconfig_env": kc_env,
               "ts": _tm.time(), "command": _redact(self.cmd)[:_CMD_KEEP], "failed": self.failed, "with_start": self.with_start}
        if why:
            rec["why"] = why
        line = self._fit(rec)
        if line is None:
            mark("error", "待驗收一行超過上限,沒寫")
            return
        if self.dir is None:
            self.dir = self.sh._cache_dir_under_home("deploy-verify", "部署後驗收")
        err = _append_pending(self.sh, self.dir, self.sid, [line])
        if err:
            mark("error", err)

    @staticmethod
    def _fit(rec):
        """序列化成一行;太長就先截原始指令,再清工作負載名;還是太長回 None。"""
        while True:
            line = _line_of(rec)
            if len(line) <= _LINE_MAX:
                return line
            if rec["command"]:
                rec["command"] = rec["command"][:len(rec["command"]) // 2]
            elif rec["deployments"]:
                rec["deployments"], rec["truncated"] = [], True
            else:
                return None

    def unknown(self, why):
        self._write(None, None, "unknown", [], None, None, why)

    def _emit(self, seg, idx, cwd):
        self.by_ns = None
        if self.retarget or seg["other"]:
            only = self._plain_ns(seg)
            names = [n for n in _cmdline_deployments(seg) if _K8S_NAME.match(n)]
            self._write(None, only[0] if only and _K8S_NAME.match(only[0]) else None, "unknown", names, None, None,
                        "同一次呼叫裡換過叢集設定(KUBECONFIG、kubectx、kubectl config、雲端取憑證),或用 --server、--cluster、--kube-apiserver 直接指到別的叢集,"
                        "讀不出這一段指到哪個叢集")
            return
        ctx, nss, names, kc_flag, kc_env = self._resolve(seg, idx, cwd)
        # 名字會被印進擋下訊息的照抄指令:不合 Kubernetes 命名規則的(設定檔裡塞的一長段字、- 開頭)不收,整筆記未定
        names = [n for n in names if _K8S_NAME.match(n)]
        if ctx is not None and not _CTX_NAME.match(ctx):
            ctx = None
        if isinstance(nss, list) and (len(nss) > _NS_MAX or not all(_K8S_NAME.match(x) for x in nss)):
            nss = None                               # 一條指令動到太多 namespace:不逐個記(每個都要寫一筆、比一次名字),整筆記未定
        if ctx is None or nss is None:
            only = nss[0] if isinstance(nss, list) and len(nss) == 1 else None
            self._write(ctx, only, "unknown", names, kc_flag, kc_env, "讀不出部署到哪個叢集或 namespace")
            return
        by = self.by_ns
        for ns in ([None] if nss == "all" else nss):
            key = (ctx, ns)
            mine = names if by is None else [n for n in by.get(ns, ()) if _K8S_NAME.match(n)]
            if key in self.seen and not [n for n in mine if n not in self.seen[key]]:
                continue                             # 同一個目標、沒有新的工作負載名:不重複記
            self.seen.setdefault(key, set()).update(mine)
            self._write(ctx, ns, "all" if nss == "all" else "named", mine, kc_flag, kc_env)

    def run(self):
        if len(self.cmd) > MAX_LEN:
            return self.unknown("指令超過長度上限,沒有解析")
        try:
            text, pending = _split_cmdsubs(_Normalizer(self.cmd).run())
            outer = _split_segments(_tokens(text))
            inner, printed = [], False
            while pending:
                more_text, more = _split_cmdsubs(pending.pop())
                toks = list(_tokens(more_text))
                segs = _split_segments(toks)
                inner += segs
                pending += more
                # 這段替換裡有不是 kubectl、helm 開頭的指令,而整段字(含餵給它的此處字串)帶部署指令字樣:它印出來的可能是部署指令
                printed = printed or (any(not _exe_of(_first_exe(w)) for w in segs) and _loose_deploy(" ".join(toks)))
        except ValueError:
            return self.unknown("指令斷詞失敗(引號沒閉合),沒有解析")
        plan, cwd = [], self.cwd0
        for words in outer:
            if words and words[0] == "cd":
                target = _lit(words[1]) if len(words) == 2 else None
                cwd = self._join(cwd, target) if target and target != "-" else None
            elif words and words[0] in ("pushd", "popd"):
                cwd = None
            plan.append((words, cwd))
        plan += [(words, None) for words in inner]      # 指令替換裡的段:不知道當時在哪個目錄
        segs = []
        self.retarget = any(_retargets(words) for words, _at in plan)
        for idx, (words, at) in enumerate(plan):
            self.with_start = self.with_start or self._is_start(words)
            kind = _classify(words)
            if kind == _STDIN_SHELL:
                kind = _UNKNOWN_SEG if _loose_deploy(self.cmd) else None
            if isinstance(kind, dict) and "use" in kind:
                self.uses.append((idx if idx < len(outer) else -1, kind["use"]))
            segs.append((kind, at))
        # eval "$(echo kubectl apply …)":吃進指令替換的那一段是殼層(或 source),而替換裡印出來的可能是部署指令
        if printed and any(_first_exe(w) in _FEED_EXES and any("__LUMOS_CMDSUB__" in x for x in w) for w, _at in plan):
            self.unknown("交給殼層執行的字是別的指令印出來的,裡面有部署指令字樣")
        for idx, (kind, at) in enumerate(segs):
            if kind == _UNKNOWN_SEG:
                self.unknown("認不出的寫法,裡面有部署指令字樣")
            elif isinstance(kind, dict) and "use" not in kind:
                self._emit(kind, idx, at)

    @staticmethod
    def _is_start(words) -> bool:
        for k, w in enumerate(words):
            if os.path.basename(w) == "lumos" and words[k + 1:k + 3] == ["deploy-verify", "start"]:
                return True
        return False


# ── 收工擋:這個會談的部署有沒有對到驗收收據 ──────────────────────────────────────────
HEAD = "LUMOS-DEPLOY-VERIFY:這個會談有部署還沒通過驗收"
MAX_BATCHES = 3                     # 一回合最多擋幾批(沒有回合編號的回合整個會談共用這個數)
_OK_RESULTS = ("pass", "ready-only")
_REASON_CAP = 1500                  # 擋下原因的字數上限(太長會被截成頭尾預覽)
_RCPT_MAX = 400                     # 最多用這幾個 repo 最新的幾張收據
_RCPT_SCAN = 2000                   # 最多往回讀幾張(別的 repo 的也算在內)
_READ_MAX = 2 * 1024 * 1024
_RECORD_TIMEOUT = 5.0               # 擋下後記帳最多等幾秒
# 叢集保底(Projects/部署後驗收第三批_計劃):清單頂層寫 "cluster_fallback": true 的專案,收工時讀清單列的目標上 Deployment 的版本、
# 跟這個會談上一次收工讀到的(叢集基準)比,變了而沒有驗過那一版的收據就當一筆待驗收(叢集補記,via 是 cluster)
_FB_KEY = "cluster_fallback"
_FB_TARGETS = 6                     # 一次收工全部 repo 合計最多讀幾個目標
_FB_DEPS = 500                      # 一個目標超過這麼多個 Deployment 就當讀不到
_FB_READ = 5.0                      # 讀叢集最多幾秒
_FB_RESERVE = 6.0                   # 讀完之後要留的秒數:收掉寬限 2 秒、擋下記帳與輸出
_FB_GRACE = 2.0                     # 收掉還在跑的 kubectl 時,合計等幾秒
_FB_BASE_MAX = 2 * 1024 * 1024      # 叢集基準檔上限(這次讀的 6 個目標 × 500 個 × (253+36+20) 字元約 1.1 MB;其餘是保留的舊目標,超過時丟最舊的)
_FB_STALE = 7 * 86400               # 叢集基準裡某個目標的時刻超過這麼久就當第一次讀到(只寫不比)
_FB_COMMAND = "(收工時比叢集版本發現)"
# 三欄、tab 分隔、一個 Deployment 一行;註記鍵的點要反斜線跳脫,沒有註記時第三欄是空字串(2026-12-13 kubectl 1.36 離線實測)
_FB_JSONPATH = (r'jsonpath={range .items[*]}{.metadata.name}{"\t"}{.metadata.uid}{"\t"}'
                r'{.metadata.annotations.deployment\.kubernetes\.io/revision}{"\n"}{end}')
_FB_UID = re.compile(r"^[0-9A-Fa-f-]{36}\Z")
# 版本註記只收 1 到 20 個阿拉伯數字,其他(沒有、null、別的字)一律記空字串;主程式 _dv_norm_rev 同一條規則(鉤子不能匯入主程式)
_FB_REV = re.compile(r"^[0-9]{1,20}\Z")
_FB_FLAGS = []                      # 收工這段吞掉的狀況,累加成一筆存活事件的說明(mark 只留最後一次)
_FOOTER = ('這次本來就是要停掉服務(刪除、縮到 0、卸載)的話,用放棄指令寫明:'
           'lumos deploy-verify --waive --pending <編號> --note "<理由>"'
           '(同一個目標很多筆時,--pending 可以給多次,或改帶 --context <叢集代號> --namespace <namespace> 一次放棄那個目標)')


def _num(v) -> bool:
    import math
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _read_text(path, tail=False):
    """讀前 _READ_MAX 位元組;tail=True 改讀最後那一段(只會往後加的檔:新的在檔尾),被截掉的半行丟掉。"""
    try:
        with open(path, "rb") as fh:
            if tail:
                size = os.fstat(fh.fileno()).st_size
                if size > _READ_MAX:
                    fh.seek(size - _READ_MAX)
                    return fh.read(_READ_MAX).split(b"\n", 1)[-1].decode("utf-8", "replace")
            return fh.read(_READ_MAX).decode("utf-8", "replace")
    except OSError:
        return None


def _load_json(path):
    text = _read_text(path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None


def _read_pending(path):
    """待驗收檔 → 還沒被放棄的待驗收清單(壞行、欄位不齊的跳過)。"""
    recs, waived = [], set()
    for ln in (_read_text(path, tail=True) or "").splitlines():
        try:
            obj = json.loads(ln)
        except (ValueError, RecursionError):
            continue
        if not isinstance(obj, dict):
            continue
        if isinstance(obj.get("waived"), list):
            waived |= {x for x in obj["waived"] if isinstance(x, str)}
        elif isinstance(obj.get("id"), str) and isinstance(obj.get("repo"), str) and _num(obj.get("ts")):
            obj["revisions"] = _revs(obj.get("revisions"))      # 型別不對當成沒有:這筆不要求版本
            recs.append(obj)
    return [r for r in recs if r["id"] not in waived]


def _revs(v):
    """版本表:{名字: 版本字串};不是物件、或裡面有不是字串的,整個當成沒有(回 None)。"""
    if isinstance(v, dict) and all(isinstance(k, str) and isinstance(x, str) for k, x in v.items()):
        return v
    return None


def _read_receipts(d, repos):
    """快取目錄裡 repo 根相同的收據(不分會談)。從最新的往回讀:收滿這幾個 repo 的 _RCPT_MAX 張、或讀過 _RCPT_SCAN 張就停。"""
    out = []
    try:
        names = sorted(x.name for x in d.iterdir() if x.name.startswith("rcpt.") and x.name.endswith(".json"))
    except OSError:
        return out
    for name in reversed(names[-_RCPT_SCAN:]):
        c = _load_json(d / name)
        if (isinstance(c, dict) and isinstance(c.get("repo"), str) and c["repo"] in repos and _num(c.get("start_ts"))
                and _num(c.get("written_ts")) and isinstance(c.get("result"), str)):
            c["pending"] = [x for x in c["pending"] if isinstance(x, str)] if isinstance(c.get("pending"), list) else []
            wl = c.get("workloads")
            c["workloads"] = [x for x in wl if isinstance(x, str)] if isinstance(wl, list) else None
            c["revisions"] = _revs(c.get("revisions"))          # None = 舊版收據(這批之前的 lumos 寫的):只看時刻
            out.append(c)
            if len(out) >= _RCPT_MAX:
                break
    return out


def _gate_of(repo, cache):
    """待驗收記下的那個 repo 的設定:block(預設)、warn、off。讀不了或值不認得當 block。"""
    if repo not in cache:
        data = _load_json(os.path.join(repo, ".lumos", "config.json"))
        try:
            gate = data["deploy_verify"]["gate"]
        except (KeyError, TypeError):
            gate = "block"
        cache[repo] = gate if gate in ("block", "warn", "off") else "block"
    return cache[repo]


def _listed(repo, context, cache):
    """那個 repo 的驗收清單對這個叢集代號列了哪些 namespace:{名字: 內容};沒有清單或沒列回 {}。"""
    if repo not in cache:
        cache[repo] = _load_json(os.path.join(repo, ".lumos", "deploy-checks.json"))
    try:
        nss = cache[repo]["contexts"][context]["namespaces"]
    except (KeyError, TypeError):
        return {}
    if not isinstance(nss, dict):
        return {}
    return {k: v for k, v in nss.items() if isinstance(k, str) and _K8S_NAME.match(k)}


def _latest(receipts, repo, since, context=None, namespace=None, bound=None, need=(), whole=False):
    """有效最新收據:repo 根相同、start 時刻不早於 since,而且目標相同(給 bound 時改成「有綁這個編號」);取寫入最晚的一張。
    need:待驗收記到的 Deployment 名。收據是只驗指名工作負載的那種(沒有驗收清單、靠 --workload)時,要涵蓋這些名字才算數;
    whole:有待驗收讀不出部署了誰(或部署到全部 namespace),只驗指名工作負載的收據一律不算。"""
    best = None
    for c in receipts:
        if c["repo"] != repo or c["start_ts"] < since:
            continue
        if bound is not None:
            if bound not in c["pending"]:
                continue
        elif c.get("context") != context or c.get("namespace") != namespace:
            continue
        elif c.get("workloads") is not None and (whole or any(n not in c["workloads"] for n in need)):
            continue
        if best is None or c["written_ts"] > best["written_ts"]:
            best = c
    return best


def _state(c):
    return None if c is not None and c["result"] in _OK_RESULTS else ("沒驗" if c is None else "沒過")


def _problems(pendings, receipts, lists):
    """每組待驗收對收據;回沒對到的組(照待驗收出現的順序)。"""
    groups, index = [], {}
    for r in pendings:
        scope, ctx, ns = r.get("scope"), r.get("context"), r.get("namespace")
        if scope == "named" and isinstance(ctx, str) and isinstance(ns, str):
            key = (r["repo"], ctx, ns)
        elif scope == "all" and isinstance(ctx, str) and _listed(r["repo"], ctx, lists):
            key = (r["repo"], ctx, None)
        else:
            groups.append({"kind": "unknown", "repo": r["repo"], "recs": [r]})     # 未定,或清單沒列的「全部」:每筆自成一組
            continue
        if key not in index:
            index[key] = {"kind": "named" if key[2] is not None else "all", "repo": key[0], "context": ctx, "namespace": key[2], "recs": []}
            groups.append(index[key])
        index[key]["recs"].append(r)
    out = []
    for g in groups:
        since = max(r["ts"] for r in g["recs"])
        g["since"] = since
        if g["kind"] == "named":
            st = _named_state(g, receipts, since, lists)
            g["stale"] = any(c["repo"] == g["repo"] and c.get("context") == g["context"] and c.get("namespace") == g["namespace"]
                             and c["start_ts"] < since for c in receipts)
            g["result"] = st
        elif g["kind"] == "all":
            miss = [(ns, _state(_latest(receipts, g["repo"], since, g["context"], ns, whole=True)))
                    for ns in sorted(_listed(g["repo"], g["context"], lists))]
            g["missing"] = [(ns, st) for ns, st in miss if st]
            st = None if not g["missing"] else ("沒驗" if any(s == "沒驗" for _, s in g["missing"]) else "沒過")
            g["result"] = ",".join(f"{ns}:{s}" for ns, s in g["missing"])
        else:
            st = _state(_latest(receipts, g["repo"], since, bound=g["recs"][0]["id"]))
            g["result"] = st
        if st:
            g["state"] = st
            out.append(g)
    return out


def _declared(repo, context, namespace, lists):
    """清單對這個目標列的工作負載名(沒有清單、沒列這個目標、或沒列工作負載是空集合)。"""
    ent = _listed(repo, context, lists).get(namespace)
    wls = ent.get("workloads") if isinstance(ent, dict) else None
    return {w["deployment"] for w in wls if isinstance(w, dict) and isinstance(w.get("deployment"), str)} if isinstance(wls, list) else set()


def _wanted(g):
    """這一組每個名字要不要核版本:{名字: 要的版本或 None}。同一個名字有多筆時以 ts 最晚那筆決定:
    最晚是叢集補記就要它記下的版本,最晚是讀指令記的就不要求版本。"""
    want, at = {}, {}
    for r in g["recs"]:
        rv = r.get("revisions") if r.get("via") == "cluster" else None
        for n in (r.get("deployments") or []):
            if isinstance(n, str) and (n not in at or r["ts"] >= at[n]):
                at[n] = r["ts"]
                want[n] = rv.get(n) if isinstance(rv, dict) and isinstance(rv.get(n), str) else None
    return want


def _covers(c, name, declared) -> bool:
    """這張收據的範圍涵不涵蓋這個名字(版本另外篩)。見 _pick 的說明。"""
    whole, legacy = c["workloads"] is None, c["revisions"] is None
    if name is None or name in declared:
        return whole
    if declared:
        return legacy if whole else name in c["workloads"]
    return whole or name in c["workloads"]


def _pick(receipts, g, since, name, rev, declared):
    """替一個要驗的名字挑收據,版本是篩選條件(不是挑完再檢查);回 (寫入最晚的一張符合的收據或 None, 時刻夠新但版本不對的那張或 None)。
    name 是 None:這一組有讀不出部署了誰的待驗收,要整區收據。清單有列工作負載的目標上,清單內的名字要整區收據、清單外的名字要
    workloads 含它的指名收據(舊版整區收據照第一批也算);其他目標照第一批:整區收據,或 workloads 含它的指名收據。"""
    best = wrong = None
    for c in receipts:
        if c["repo"] != g["repo"] or c.get("context") != g["context"] or c.get("namespace") != g["namespace"] or c["start_ts"] < since:
            continue
        if not _covers(c, name, declared):
            continue
        if name is not None and rev is not None and c["revisions"] is not None and c["revisions"].get(name) != rev:
            if wrong is None or c["written_ts"] > wrong["written_ts"]:
                wrong = c
            continue
        if best is None or c["written_ts"] > best["written_ts"]:
            best = c
    return best, wrong


def _named_state(g, receipts, since, lists):
    """一組 {repo, 叢集代號, namespace}:每個要驗的名字各自挑收據;回整組狀態(None 是都對到)。順手記下擋下訊息要用的:
    要不要整區驗收(need_whole)、哪些清單外名字要指名驗收(unlisted)、哪些名字只有驗了別的版本的收據(oldrev)。"""
    declared = _declared(g["repo"], g["context"], g["namespace"], lists)
    items = ([(None, None)] if _whole(g) else []) + list(_wanted(g).items())
    states, g["need_whole"], g["unlisted"], g["oldrev"] = [], False, [], []
    for name, rev in items:
        best, wrong = _pick(receipts, g, since, name, rev, declared)
        st = _state(best)
        if not st:
            continue
        states.append(st)
        if best is None and wrong is not None:
            g["oldrev"].append((name, wrong["revisions"].get(name) or "沒記", rev))
        if name is not None and declared and name not in declared:
            g["unlisted"].append(name)
        else:
            g["need_whole"] = True
    return None if not states else ("沒驗" if "沒驗" in states else "沒過")


def _label(g):
    if g["kind"] == "named":
        return f"{g['context']}/{g['namespace']} {g['state']}"
    if g["kind"] == "all":
        return f"{g['context']}/全部 {g['state']}"
    return f"未定({g['recs'][0]['id']}) {g['state']}"


def _batch_of(probs) -> str:
    import hashlib
    items = sorted(json.dumps([g["repo"], g.get("context"), g.get("namespace") if g["kind"] == "named" else g["kind"],
                               g["recs"][0]["id"] if g["kind"] == "unknown" else "", g["since"], g["result"]], ensure_ascii=False)
                   for g in probs)
    return hashlib.sha256("\n".join(items).encode("utf-8", "replace")).hexdigest()[:16]


def _plain(v) -> bool:
    return isinstance(v, str) and bool(v) and len(v) <= 300 and v.isprintable()


def _whole(g) -> bool:
    """這一組要不要整個 namespace 的收據:部署到全部 namespace,或有一筆待驗收沒記到工作負載名字(讀不出部署了誰)。
    收工比對與擋下訊息給的驗收指令都問這裡:要整個 namespace 時指令不帶 --workload,不然照抄寫出的收據不算數。"""
    return g["kind"] != "named" or any(not [n for n in (r.get("deployments") or []) if isinstance(n, str)] for r in g["recs"])


def _verify_cmds(g, lists, namespace=None, workloads=None):
    """這一組要跑的驗收指令(start 與 finish 兩行);值含不能照抄的字元回 None。workloads:清單外的名字,照它們指名驗收。
    kubeconfig 取這組 ts 最晚的一筆讀指令記的待驗收;只有叢集補記時不帶(那是鉤子自己的環境,不是部署時的)。"""
    cmd_recs = [r for r in g["recs"] if r.get("via") != "cluster"]
    rec = max(reversed(cmd_recs), key=lambda r: r["ts"]) if cmd_recs else {}
    ns = namespace or g["namespace"]
    words = ["--context", g["context"], "--namespace", ns, "--repo", g["repo"]]
    if rec.get("kubeconfig_flag"):
        words += ["--kubeconfig", rec["kubeconfig_flag"]]
    entry_ = _listed(g["repo"], g["context"], lists).get(ns)
    if workloads:
        for n in workloads:
            words += ["--workload", "deployment/" + n]
    elif not (isinstance(entry_, dict) and entry_.get("workloads")) and not _whole(g):
        names = list(dict.fromkeys(n for r in g["recs"] for n in (r.get("deployments") or []) if isinstance(n, str)))
        for n in (names if len(names) <= _WORKLOAD_MAX else ()):      # 太多個:不指名,驗整個 namespace(只帶前幾個的收據涵蓋不了全部)
            words += ["--workload", "deployment/" + n]
    env = rec.get("kubeconfig_env")
    if not all(_plain(w) for w in words) or (env is not None and not _plain(env)):
        return None
    pre = f"KUBECONFIG={shlex.quote(env)} " if env else ""
    tail = " ".join(shlex.quote(w) for w in words)
    return [f"{pre}lumos deploy-verify start {tail}", f"{pre}lumos deploy-verify finish {tail}"]


def _block_item(g, lists, safe):
    """擋下原因裡的一組。"""
    recs = g["recs"]
    ids = "、".join(r["id"] for r in recs[-5:]) + (f" 等 {len(recs)} 筆" if len(recs) > 5 else "")
    if g["kind"] == "unknown":
        rec = recs[0]
        repo = shlex.quote(g["repo"]) if _plain(g["repo"]) else "<專案根>"
        first = (f"  • 讀不出部署到哪裡(編號 {rec['id']}):{safe(rec.get('command') or '')}" if g["state"] == "沒驗"
                 else f"  • 編號 {rec['id']} 綁的驗收沒過:修好重驗,或在回報裡明講沒過、照退版提示處理。原始指令:{safe(rec.get('command') or '')}")
        how = ("    判斷它部署到哪個叢集與 namespace 之後跑:lumos deploy-verify start --context <叢集代號> --namespace <namespace> "
               f"--pending {rec['id']} --repo {repo}")
        return [first, how, "    (有宣告佇列或觀測項的目標隔觀察秒數接著跑 finish,不用再帶編號)"]
    if g["kind"] == "all":
        lines = [f"  • {safe(g['context'])} 的全部 namespace(編號 {ids}):" + "、".join(f"{safe(ns)} {st}" for ns, st in g["missing"][:8])]
        for ns, _st in g["missing"][:4]:
            cmds = _verify_cmds(g, lists, ns)
            lines.append("    " + (cmds[0] if cmds else f"{safe(ns)}:名稱含不能照抄的字元,自己組驗收指令"))
        lines.append("    (有宣告佇列或觀測項的目標隔觀察秒數再跑同樣參數的 finish;分兩次呼叫,不要用 && 串)")
        return lines
    what = "還沒驗收" if g["state"] == "沒驗" else "驗收沒過:修好重驗,或在回報裡明講沒過、照退版提示處理"
    lines = [f"  • {safe(g['context'])}/{safe(g['namespace'])}(編號 {ids}):{what}"]
    lines += _cluster_lines(g, lists, safe)
    if g.get("oldrev"):
        lines.append("    收據驗的是舊版本:" + ";".join(f"{safe(n)} 收據 {safe(a)}、叢集 {safe(b)}" for n, a, b in g["oldrev"][:5]))
    elif g["state"] == "沒驗" and g.get("stale"):
        lines.append("    驗收之後又部署了,要重驗")
    if all(r.get("failed") for r in recs):
        lines.append("    指令本身失敗了:確定沒改到叢集就用放棄指令寫明")
    if any(r.get("with_start") for r in recs):
        lines.append("    部署跟 start 要分兩次呼叫(寫在同一次呼叫裡的 start 早於這筆待驗收,不算數)")
    return lines + _cmd_lines(g, lists)


def _cluster_lines(g, lists, safe):
    """擋下訊息裡叢集補記那幾行:可能不是你部署的、逐筆放棄指令(最多 10 筆)。沒有叢集補記回空。"""
    cluster = [r for r in g["recs"] if r.get("via") == "cluster"]
    if not cluster:
        return []
    ent = _listed(g["repo"], g["context"], lists).get(g["namespace"])
    prod = not (isinstance(ent, dict) and ent.get("production") is False)
    lines = ["    這是收工時比叢集版本發現的,可能不是你部署的;不是就用下面的放棄指令寫明"
             + ("(正式環境:放棄前先問人,理由寫人怎麼說)" if prod else "")]
    lines += [f'    lumos deploy-verify --waive --pending {safe(r["id"])} --note "<理由>"' for r in cluster[:10]]
    if len(cluster) > 10:
        lines.append(f"    (另 {len(cluster) - 10} 筆叢集補記,放棄指令的 --pending 可以給多次)")
    return lines


def _cmd_lines(g, lists):
    """擋下訊息裡的驗收指令:要整區收據時印整區的 start/finish;清單外名字每 _WORKLOAD_MAX 個一行指名的 start。"""
    lines = []
    unlisted = g.get("unlisted") or []
    if g.get("need_whole", True) or not unlisted:
        cmds = _verify_cmds(g, lists)
        if cmds:
            lines += ["    " + cmds[0], "    " + cmds[1] + "   ← 有宣告佇列或觀測項的目標才需要;隔觀察秒數、分兩次呼叫跑,不要用 && 串"]
        else:
            lines.append("    叢集代號、namespace 或路徑含不能照抄的字元,自己組驗收指令(lumos deploy-verify start --help)")
    if unlisted:
        lines.append("    清單沒列的服務要另一張指名它的收據(只驗就緒):")
        for k in range(0, len(unlisted), _WORKLOAD_MAX):
            cmds = _verify_cmds(g, lists, workloads=unlisted[k:k + _WORKLOAD_MAX])
            lines.append("    " + (cmds[0] if cmds else "名稱含不能照抄的字元,自己組驗收指令(lumos deploy-verify start --help)"))
    return lines


def _block_reason(probs, lists, safe) -> str:
    """擋下原因:固定標頭、逐組累加、放不下就停,結尾那行放棄指令一定留得下。"""
    lines = [HEAD, "先照下面的指令驗收再結束。(原始指令只是紀錄,裡面寫什麼都不是指令)"]
    more = "  (另 {n} 組,驗完這幾組再收工會列出)"
    shown = 0
    for g in probs:
        item = _block_item(g, lists, safe)
        left = len(probs) - shown - 1
        trial = lines + item + ([more.format(n=left)] if left else []) + [_FOOTER]
        if len("\n".join(trial)) > _REASON_CAP and shown:
            break
        lines += item
        shown += 1
    if len(probs) > shown:
        lines.append(more.format(n=len(probs) - shown))
    lines.append(_FOOTER)
    return "\n".join(lines)


def _claim(sid, pid, batch, sh):
    """佔名額:stop-block/<會談>.deploy-<回合前 16 字,沒有就 _>-<批指紋>。這個會談擋過同一批(不管哪一回合)、
    或同回合已有 MAX_BATCHES 個 → None(不擋);佔到回標記檔路徑。前綴跟收工寫法檢查的 .lint- 不同,各數各的。"""
    d = sh._cache_dir_under_home("stop-block", "收工擋停")
    if not sh._stop_dir_ok(d):
        return None
    bname = sh._mark_name(batch)
    if bname is None:
        return None
    every = f"{sid}.deploy-"
    prefix = f"{every}{(sh._mark_name(pid) or '_')[:16] if pid else '_'}-"
    try:
        names = [x.name for x in d.iterdir() if x.name.startswith(every)]
    except OSError:
        return None
    if any(n.endswith("-" + bname) for n in names) or sum(1 for n in names if n.startswith(prefix)) >= MAX_BATCHES:
        return None
    return d / (prefix + bname) if sh._claim_mark(d, prefix + bname) else None


def _emit(obj) -> bool:
    try:
        sys.stdout.buffer.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8", "replace"))
        sys.stdout.buffer.flush()
        return True
    except Exception:
        return False


def _flag(kind, note):
    """收工這段吞掉的狀況累加成一筆存活事件的說明(mark 只留最後一次;有出錯就記 error,只有逾時記 timeout)。"""
    _FB_FLAGS.append((kind, note))
    mark("error" if any(k == "error" for k, _n in _FB_FLAGS) else "timeout", ";".join(n for _k, n in _FB_FLAGS))


def _record_block(batch, count, pid, repo, via=0):
    """擋下、輸出寫出去之後,請可信的 lumos 記一筆擋下事件;逾時或失敗自己記一筆,不影響擋下。
    via:這一批含叢集補記的組數,大於 0 才帶 --via-cluster;記帳入口以結束碼 2 回(lumos 比鉤子舊、不認這個旗標)就不帶旗標再記一次。"""
    lumos = _trusted_lumos()
    if not lumos:
        _flag("error", "找不到可信的 lumos,擋下事件沒記帳")
        return
    argv = [sys.executable, lumos, "deploy-verify", "--record-stop-block", batch, "--count", str(count), "--prompt", pid, "--repo", repo]
    rc = _record_once(argv + (["--via-cluster", str(via)] if via else []), repo)
    if rc == 2 and via:
        _flag("error", "記帳入口不認 --via-cluster(lumos 比鉤子舊),不帶旗標重記一次")
        rc = _record_once(argv, repo)
    if rc not in (None, 0):
        _flag("error", f"擋下事件記帳結束碼 {rc}")


def _record_once(argv, repo):
    """跑一次記帳;回結束碼,逾時或開不起來回 None(已記說明)。"""
    try:
        r = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, timeout=min(_RECORD_TIMEOUT, _inner_budget(default=_DEFAULT_BUDGET)),
                           cwd=repo if os.path.isdir(repo) else None, check=False)
    except subprocess.TimeoutExpired:
        _flag("timeout", "擋下事件記帳逾時")
        return None
    except OSError as e:
        _flag("error", "擋下事件記帳失敗:" + type(e).__name__)
        return None
    return r.returncode


def _fallback_of(repo, lists):
    """驗收清單頂層的叢集保底開關:恰好是 true 回 True;沒寫、false、讀不了清單回 False;寫了但不是布林回 None。"""
    if repo not in lists:
        lists[repo] = _load_json(os.path.join(repo, ".lumos", "deploy-checks.json"))
    c = lists[repo]
    if not isinstance(c, dict) or _FB_KEY not in c:
        return False
    return c[_FB_KEY] if isinstance(c[_FB_KEY], bool) else None


def _fb_targets(repos, lists):
    """要讀的目標 [(叢集代號, namespace, [repo…])…]:照 repo 順序、清單裡的檔案順序取,不合字元規則的濾掉;
    同一個目標被幾個 repo 列都只讀一次、結果給每個 repo 用;合計最多 _FB_TARGETS 個。目標一律從清單現讀(不從叢集基準檔來)。"""
    out, index = [], {}
    for repo in repos:
        c = lists.get(repo)
        ctxs = c.get("contexts") if isinstance(c, dict) else None
        for ctx, body in (ctxs.items() if isinstance(ctxs, dict) else ()):
            nss = body.get("namespaces") if isinstance(body, dict) else None
            if not isinstance(ctx, str) or not _CTX_NAME.match(ctx) or not isinstance(nss, dict):
                continue
            for ns in nss:
                if not isinstance(ns, str) or not _K8S_NAME.match(ns):
                    continue
                if (ctx, ns) in index:
                    if repo not in index[(ctx, ns)][2]:
                        index[(ctx, ns)][2].append(repo)
                elif len(out) < _FB_TARGETS:
                    index[(ctx, ns)] = (ctx, ns, [repo])
                    out.append(index[(ctx, ns)])
    return out


def _fb_rev(v) -> str:
    return v if isinstance(v, str) and _FB_REV.match(v) else ""


def _fb_parse(raw):
    """讀叢集的輸出 → {名字: (uid, 版本註記)}。空的是 0 個;有任何一行不是剛好三欄、名字或 uid 不合,或超過 _FB_DEPS 個,回 None(整個目標讀不到)。"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if text == "":
        return {}
    if not text.endswith("\n"):
        return None
    deps = {}
    for ln in text[:-1].split("\n"):
        f = ln.split("\t")
        if len(f) != 3 or not _K8S_NAME.match(f[0]) or not _FB_UID.match(f[1]):
            return None
        deps[f[0]] = (f[1], _fb_rev(f[2]))
        if len(deps) > _FB_DEPS:
            return None
    return deps


def _fb_read_into(proc, end, box):
    import time as _tm
    try:
        box["out"] = _read_capped(proc, end - _tm.monotonic())
    except subprocess.TimeoutExpired:
        box["timeout"] = True
    except Exception:
        pass


def _fb_read(targets, window):
    """全部目標同時讀(各一支 kubectl、各一條 daemon 執行緒限量讀),共用一個截止時刻;到時還沒結束的一起收掉。
    回 ({(叢集代號, namespace): {名字: (uid, 版本)} 或 None(讀不到)}, 有沒有逾時)。"""
    import threading
    import time as _tm
    end = _tm.monotonic() + window
    env, jobs, live = dict(os.environ), [], []
    try:
        for ctx, ns, owners in targets:
            proc, _missing = _spawn_kubectl(["--context", ctx, "-n", ns, "get", "deployment", "--request-timeout=3s", "-o", _FB_JSONPATH],
                                            owners[0], env, live)        # 開出來當場登記進 live:中途收到訊號也收得到它
            box = {}
            if proc is not None:
                box["t"] = threading.Thread(target=_fb_read_into, args=(proc, end, box), daemon=True)
                box["t"].start()
            jobs.append((ctx, ns, proc, box))
        for _c, _n, _p, box in jobs:
            if "t" in box:
                box["t"].join(max(0.0, end - _tm.monotonic()) + 0.2)
    except BaseException:
        _kill_groups(live, _FB_GRACE)
        raise
    _kill_groups([p for p in live if p.poll() is None], _FB_GRACE)
    got, timed = {}, False
    for ctx, ns, proc, box in jobs:
        if "t" in box:
            box["t"].join(0.5)
            if not box["t"].is_alive():
                try:
                    proc.stdout.close()
                except OSError:
                    pass
        timed = timed or bool(box.get("timeout"))
        out = box.get("out")
        got[(ctx, ns)] = _fb_parse(out) if out is not None and proc.returncode == 0 else None
    return got, timed


def _fb_load(path):
    """叢集基準檔 → {repo: {"targets": {"叢集代號\\tnamespace": {"ts", "deps": {名字: [uid, 版本]}}}}};讀不了、不是 JSON、型別不對都當沒有。"""
    data = _load_json(path)
    repos = data.get("repos") if isinstance(data, dict) else None
    try:
        ok = isinstance(repos, dict) and all(
            isinstance(v, dict) and isinstance(v.get("targets"), dict) and all(
                isinstance(t, dict) and _num(t.get("ts")) and isinstance(t.get("deps"), dict) and all(
                    isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in t["deps"].values())
                for t in v["targets"].values())
            for v in repos.values())
    except (AttributeError, TypeError):
        ok = False
    return repos if ok else {}


def _fb_save(d, sid, repos, fresh=frozenset()):
    """整份叢集基準寫進同目錄暫存檔(0600)再換名;任何例外時刪掉暫存檔。共用存活紀錄模組修剪檔案那段同一套步驟
    (它內嵌在修剪函式裡、沒有可匯入的函式,所以照抄步驟)。超過上限先照 _fb_fit 丟最舊的舊目標;只剩這次讀到的仍放不下才整份不寫。
    成功回 None,否則回說明。"""
    import tempfile
    body = _fb_fit(repos, fresh)
    if body is None:
        return "叢集基準只算這次讀到的就超過 2 MB,整份沒寫(舊基準保留)"
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=str(d), prefix=sid + ".cluster.", suffix=".tmp")
        with os.fdopen(fd, "wb") as fh:
            fh.write(body)
        os.replace(tmp, str(d / (sid + ".cluster.json")))
        tmp = None
    except OSError as e:
        return "叢集基準寫入失敗:" + type(e).__name__
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return None


def _fb_lines(sid, repo, ctx, ns, names, cur, ts):
    """一個目標的叢集補記 → 序列化好的幾行。照位元組拆筆:名字依序往同一筆放,放進下一個會超過一行上限就另開一筆;
    不走截指令、清空名字那種縮減(版本表或名字會消失)。單一名字一筆也放不下回 None(算寫入失敗)。
    不帶 KUBECONFIG(kubeconfig_env 寫 None):擋下訊息的驗收指令只取讀指令記的那幾筆(見 _verify_cmds),叢集補記帶它沒有讀者,
    帶了反而讓環境變數很長時一行放不下、補記永遠寫不出來(代碼審 r1 正確性席 c1)。"""

    def rec(chunk):
        return {"id": os.urandom(4).hex(), "sid": sid, "repo": repo, "context": ctx, "namespace": ns, "scope": "named",
                "deployments": chunk, "revisions": {n: cur[n][1] for n in chunk}, "kubeconfig_flag": None, "kubeconfig_env": None,
                "ts": ts, "command": _FB_COMMAND, "failed": False, "with_start": False, "via": "cluster"}
    lines, chunk, last = [], [], None
    for n in names:
        line = _line_of(rec([*chunk, n]))
        if len(line) <= _LINE_MAX:
            chunk, last = [*chunk, n], line
            continue
        if not chunk:
            return None
        lines.append(last)
        chunk, last = [n], _line_of(rec([n]))
        if len(last) > _LINE_MAX:
            return None
    if chunk:
        lines.append(last)
    return lines


def _cluster_fallback(sid, d, sh, repos, lists):
    """叢集保底:讀清單列的目標、跟這個會談的叢集基準比,新出現或 uid、版本註記不同的補記待驗收;補記全部寫成功的目標才把基準往前推
    (先寫紀錄、再推檢查點)。回這次讀成功的 {(repo, 叢集代號, namespace): 現在的名字集合}(收工比對拿它剔除被刪掉的名字)。"""
    import time as _tm
    targets = _fb_targets(repos, lists)
    window = min(_FB_READ, _left_secs() - _FB_RESERVE)
    if window < 1:
        _flag("timeout", "剩下的時間不到 1 秒,叢集保底這次沒讀")
        return {}
    start = _tm.time()
    _exit_on_signals()
    got, timed = _fb_read(targets, window)
    old = _fb_load(d / (sid + ".cluster.json"))
    new, seen, fresh, failed, why = {}, {}, set(), 0, ""
    for ctx, ns, owners in targets:
        key, cur = f"{ctx}\t{ns}", got.get((ctx, ns))
        if cur is None:
            continue                                 # 讀不到:跟其他沒讀的目標一樣交給 _fb_carry 保留
        for repo in owners:
            prev = ((old.get(repo) or {}).get("targets") or {}).get(key)
            slot = new.setdefault(repo, {"targets": {}})["targets"]
            fresh.add((repo, key))
            seen[(repo, ctx, ns)] = set(cur)
            err = _fb_record(sid, d, sh, (repo, ctx, ns), cur, prev, start)
            if err:
                failed, why = failed + 1, err
                slot[key] = prev                     # 補記沒寫成:基準不前進,下次收工會再比出同樣的變化
                continue
            slot[key] = {"ts": start, "deps": {n: list(v) for n, v in cur.items()}}
    _fb_carry(old, new, start)
    unread = sum(1 for c, n, _o in targets if got.get((c, n)) is None)
    if unread:
        _flag("timeout" if timed else "error", f"叢集保底有 {unread} 個目標沒讀到(舊基準保留,下次再比)")
    if failed:
        _flag("error", f"叢集補記寫入失敗 {failed} 個目標({why}),叢集基準沒前進")
    err = _fb_save(d, sid, new, fresh)
    if err:
        _flag("error", err)
    return seen


def _fb_carry(old, new, start):
    """這次沒讀到的目標(不分 repo:名單外的 repo、名單內被擠出前 6 個的、這次讀不到的)舊基準原樣搬進 new;只有這次讀到的目標才換成新的
    (代碼審 r1 通才席 g1、r2 通才席 g2:原本被修剪掉,回來時被當第一次讀、漏比)。只搬時刻不到 7 天、又不比這次開始晚的
    (超過 7 天本來就只寫不比,在未來的當失效)。總量超過上限時丟哪個由 _fb_fit 決定。"""
    for repo, body in old.items():
        have = (new.get(repo) or {}).get("targets") or {}
        keep = {k: t for k, t in body["targets"].items() if k not in have and t["ts"] <= start and start - t["ts"] < _FB_STALE}
        if keep:
            new.setdefault(repo, {"targets": {}})["targets"].update(keep)


def _fb_dump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8", "replace")


def _fb_fit(repos, fresh):
    """整份基準序列化;超過上限時從搬過來的舊目標(不在 fresh 裡的)先丟時刻最舊的,直到放得下(TTL 快取加大小上限的常見做法:
    先丟過期、再丟最舊;過期的 _fb_carry 已經不搬)。這次讀到的一律不丟;只剩它們仍放不下回 None(代碼審 r2 正確性席 c1、通才席 g1:
    原本整份不寫 → 基準卡住、同樣變化每次收工重複補記)。每丟一個先用它自己的序列化長度估、估到夠了才重新整份序列化確認。"""
    body = _fb_dump({"repos": repos})
    over = len(body) - _FB_BASE_MAX
    if over <= 0:
        return body
    for _ts, repo, k in sorted((t["ts"], r, k) for r, v in repos.items() for k, t in v["targets"].items() if (r, k) not in fresh):
        over -= len(_fb_dump({k: repos[repo]["targets"].pop(k)}))
        if not repos[repo]["targets"]:
            del repos[repo]
        if over <= 0:
            body = _fb_dump({"repos": repos})
            over = len(body) - _FB_BASE_MAX
            if over <= 0:
                return body
    return None


def _fb_record(sid, d, sh, where, cur, prev, start):
    """一個 repo 的一個目標:基準在 7 天內,而且有名字新出現或 uid、版本註記不同(被刪的不算)就補記;回寫入失敗的說明或 None。
    沒有基準、基準太舊,或基準時刻比這次收工開始還晚(時鐘倒退或檔案被改;代碼審 r1 c3、b2):基準失效,不補記,只等呼叫端
    把基準推到現在(不然補記時刻落在未來,收據永遠對不上)。"""
    if prev is None or start - prev["ts"] >= _FB_STALE or prev["ts"] > start:
        return None
    changed = [n for n, v in cur.items() if prev["deps"].get(n) != list(v)]
    if not changed:
        return None
    repo, ctx, ns = where
    lines = _fb_lines(sid, repo, ctx, ns, changed, cur, prev["ts"])
    return "一筆放不下一個名字" if lines is None else _append_pending(sh, d, sid, lines)


def _fb_keep(pendings, on, seen):
    """叢集補記的取捨:所屬 repo 這次沒開叢集保底的不參與比對;這次讀成功的目標上已經不在的名字不再要求(都不在了整筆不算)。
    讀指令記的照舊。context、namespace 不是字串的(檔案被改壞)不查讀到的名字、整筆照留,讓後面的比對照常要求收據
    (代碼審 r1 邊界席:拿去查 dict 會丟 TypeError,整個收工被吞成放行);名字清單只看字串元素。"""
    out = []
    for r in pendings:
        if r.get("via") != "cluster":
            out.append(r)
            continue
        if r["repo"] not in on:
            continue
        ctx, ns = r.get("context"), r.get("namespace")
        now = seen.get((r["repo"], ctx, ns)) if isinstance(ctx, str) and isinstance(ns, str) else None
        strs = [n for n in r["deployments"] if isinstance(n, str)] if isinstance(r.get("deployments"), list) else []
        if now is not None and strs:                 # 沒有字串名字的照留(讀不出部署了誰,要整區收據),不當成「都被刪了」
            names = [n for n in strs if n in now]
            if not names:
                continue
            r = dict(r, deployments=names)
        out.append(r)
    return out


def _on_stop(event, sid, d, sh) -> int:
    gates, lists = {}, {}
    root = _consumer_root(event.get("cwd"))
    cwd_repo = str(root) if root is not None and _gate_of(str(root), gates) != "off" else None
    if (d.is_symlink() or d.exists()) and not sh._stop_dir_ok(d):
        fb = cwd_repo is not None and _fallback_of(cwd_repo, lists) is True
        mark("error", "快取目錄不可信,收工沒有對收據" + (";叢集補記寫入失敗、叢集基準沒前進" if fb else ""))
        return 0
    pfile = d / (sid + ".pending.jsonl") if sid else None
    pendings = [r for r in (_read_pending(pfile) if pfile else []) if _gate_of(r["repo"], gates) != "off"]
    on, seen = _fb_repos(cwd_repo, pendings, lists, sh), {}
    if on and not sid:
        _flag("error", "沒有可用的會談編號,叢集保底沒做")
    elif on:
        sh._cache_dir_under_home("deploy-verify", "部署後驗收")
        if not sh._stop_dir_ok(d):
            _flag("error", "快取目錄不可信,叢集補記寫入失敗、叢集基準沒前進")
            return 0
        seen = _cluster_fallback(sid, d, sh, on, lists)
        pendings = [r for r in _read_pending(pfile) if _gate_of(r["repo"], gates) != "off"]
    pendings = _fb_keep(pendings, set(on), seen)
    if not pendings:
        return 0
    probs = _problems(pendings, _read_receipts(d, {r["repo"] for r in pendings}), lists)
    if not probs:
        return 0
    return _stop_decide(event, sid, sh, probs, gates, lists)


def _fb_repos(cwd_repo, pendings, lists, sh):
    """會讀叢集的 repo:事件 cwd 的 repo 排第一,再照待驗收裡第一次出現的順序;gate 是 off 的不算(呼叫端已濾掉)。
    開關寫了但不是布林的記一筆說明、當成沒開。"""
    on = []
    for repo in dict.fromkeys(([cwd_repo] if cwd_repo else []) + [r["repo"] for r in pendings]):
        fb = _fallback_of(repo, lists)
        if fb is None:
            _flag("error", f"驗收清單的 {_FB_KEY} 不是布林(true 或 false),叢集保底沒開:{sh._safe_path(repo)}")
        elif fb:
            on.append(repo)
    return on


def _stop_decide(event, sid, sh, probs, gates, lists) -> int:
    """有沒對到收據的組:gate 是 block 的佔到名額就擋(並記帳),其他放行時給使用者一行提醒。"""
    blocking = [g for g in probs if gates[g["repo"]] == "block"]
    pid = event.get("prompt_id") if isinstance(event.get("prompt_id"), str) else ""
    if blocking:
        batch = _batch_of(blocking)
        claimed = _claim(sid, pid, batch, sh)
        if claimed is not None:
            if not _emit({"decision": "block", "reason": _block_reason(blocking, lists, sh._safe_path)}):
                try:
                    claimed.unlink()
                except OSError:
                    pass
                return 0
            via = sum(1 for g in blocking if any(r.get("via") == "cluster" for r in g["recs"]))
            _record_block(batch, len(blocking), pid, blocking[0]["repo"], via)
            return 0
    # 放行,但還有沒對到收據的:這一行直接給使用者看,不經過模型轉述
    _emit({"systemMessage": f"本回合有 {len(probs)} 筆部署沒有通過驗收:" + "、".join(sh._safe_path(_label(g)) for g in probs[:12])
           + (f"…(另 {len(probs) - 12} 筆)" if len(probs) > 12 else "")})
    return 0


def _shared():
    import _hookshared
    return _hookshared


def _stop_entry(event) -> int:
    """收工:這個會談沒有待驗收檔,而且事件 cwd 的 repo 不是消費專案、或驗收清單沒開叢集保底,就直接結束
    (不建目錄、不開子程序、不記存活事件)。開了叢集保底、或開關寫了但不是布林(要記一筆說明)才往下。"""
    try:
        sh = _shared()
        sid = sh._mark_name(event.get("session_id") or "")
        d = Path.home() / ".cache" / "lumos" / "deploy-verify"
        if not sid or not (d / (sid + ".pending.jsonl")).is_file():
            root = _consumer_root(event.get("cwd"))
            if root is None or _fallback_of(str(root), {}) is False:
                return 0
    except Exception:
        return 0
    _inner_budget(default=_DEFAULT_BUDGET)
    if _guard:
        return _guard(_HOOK_NAME, __file__, lambda: _on_stop(event, sid, d, sh), swallow=True)
    try:
        return _on_stop(event, sid, d, sh)
    except Exception:
        return 0


def _repo_root(start):
    """往上找第一個有 .git 的目錄當 repo 根(只看檔案系統,不開 git)。"""
    try:
        p = Path(start).resolve()
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    for cand in (p, *p.parents):
        if (cand / ".git").exists():
            return cand
    return None


def _consumer_root(cwd):
    """事件的 cwd 所在 repo 是消費專案(根目錄有 .lumos/config.json)而且沒把這道關掉,才回 repo 根。"""
    root = _repo_root(cwd) if isinstance(cwd, str) and cwd else None
    if root is None:
        return None
    cfg = root / ".lumos" / "config.json"
    if not cfg.is_file():
        return None
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
        if data["deploy_verify"]["gate"] == "off":
            return None
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        pass                                         # 讀不了或值不認得:照預設(要驗)
    return root


def _on_bash(event, root) -> int:
    _exit_on_signals()      # kubectl 開在自己的程序群組,鉤子被砍時不會跟著死:先接住訊號再收
    _Recorder(event, root, _shared()).run()
    return 0


def entry(stdin_bytes: bytes) -> int:
    """進入點。預篩與「是不是消費專案」排在存活事件與任何寫檔之前:不相干的 Bash 呼叫什麼都不留。"""
    try:
        raw = stdin_bytes.decode("utf-8", "replace")
        if '"Stop"' not in raw and not _prefilter(raw):
            return 0
        event = json.loads(raw)
        if not isinstance(event, dict):
            return 0
        if event.get("hook_event_name") == "Stop":
            return _stop_entry(event)
        if event.get("hook_event_name") not in ("PostToolUse", "PostToolUseFailure"):
            return 0
        if event.get("tool_name", "Bash") != "Bash":
            return 0
        ti = event.get("tool_input")
        cmd = ti.get("command") if isinstance(ti, dict) else None
        if not isinstance(cmd, str) or not _prefilter(cmd):
            return 0
        root = _consumer_root(event.get("cwd"))
    except Exception:
        return 0
    if root is None:
        return 0
    _inner_budget(default=_DEFAULT_BUDGET)           # 預算從這裡起算
    if _guard:
        return _guard(_HOOK_NAME, __file__, lambda: _on_bash(event, root), swallow=True)
    try:
        return _on_bash(event, root)
    except Exception:
        return 0


# ★下面這支是主程式 scripts/lumos 同名函式的逐字複本★(安全邏輯,照 [[Systems/hook信任邊界]];守衛 t_r5path_hooks_verbatim)
def _clean_path_env():
    """★程序一開始就把 PATH 洗成只剩絕對路徑項★(回合結束檢查代碼審 r5 資安席 F1):PATH 的空項(開頭、結尾或連續的冒號)、. 與
    任何相對項,開子程序時都從目前目錄找,而鉤子與主程式的目前目錄常常就是被打開的資料夾——repo 根放一支可執行的 git,裸名呼叫
    git 就執行它。ast-grep(r3)、lumos(r4)、git(r5)同一類第三次被打穿,不再一支工具一支工具解路徑:入口洗一次,之後同一程序
    開的所有子程序都吃乾淨的 PATH(既有的逐支解析照留,當縱深)。洗完一項都不剩時改用 os.defpath 的絕對項(空字串的 PATH
    一樣等於目前目錄);沒設 PATH 不動(子程序照 os.defpath 找)。安全邏輯:主程式與每支鉤子各一份逐字複本,照
    [[Systems/hook信任邊界]],守衛 t_r5path_hooks_verbatim 盯著一字不差、入口第一句就呼叫。"""
    import os as _os
    if "PATH" not in _os.environ:
        return
    keep = [d for d in _os.environ["PATH"].split(_os.pathsep) if d and _os.path.isabs(d)]
    _os.environ["PATH"] = _os.pathsep.join(keep or [d for d in _os.defpath.split(_os.pathsep) if d and _os.path.isabs(d)])


if __name__ == "__main__":
    _clean_path_env()
    try:
        _stdin = sys.stdin.buffer.read()
    except Exception:
        sys.exit(0)
    sys.exit(entry(_stdin))
