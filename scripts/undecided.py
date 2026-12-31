# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""計劃〈預期值表〉的每一列:決定了沒、主人確認過沒(Projects/待問沒回答不能簽核_計劃)。

出處報告、規格閘、條款追溯、簽核、選擇點都問這一支,不各寫一套。這支不讀檔、不跑 git、不匯入主程式:
列與回答由主程式讀好傳進來。
只問三件判得準的:來源開頭是不是「待問:」、看不看得出誰定的、主人確認過的跟現在是不是一字不差。不比兩段字像不像。
主人說不是照這樣之後有沒有照做,這支不查,只把那幾筆回答印出來。只防疏忽,不防刻意造假:種類是登記的人寫的,工具不解讀句子。"""
import collections
import re

AS_IS, CHANGE, HAND, REJECT = "照這樣", "改成別的", "你先弄", "不要這樣"
MEANS = (CHANGE, HAND, REJECT)          # 不是照這樣的三種;沒寫的一律當 REJECT
HUMAN, AI, NOBODY = "本人在終端", "AI 代記", "手寫,沒有紀錄"
OWN = "主人主動說的"                     # --not-wanted 登記的
TOOL_ASK = "待問:主人另有說法(見 {})"      # 工具改的來源格
_TOOL_ASK_RE = re.compile(r"待問:主人另有說法\(見 (Q[1-9]\d{0,5})\)")
_TAIL_RE = re.compile(r"  \((?=這一筆是:|記的人:)(?:這一筆是:(照這樣|改成別的|你先弄|不要這樣)(?:,之後要換改([^;,()]{1,10}))?(;主人主動說的)?;)?記的人:(本人在終端|AI 代記)\)")
_ASK_HEAD = ("待問:", "待問\uff1a")      # 來源開頭正好是這幾個字才擋(半形或全形冒號);夾在句子裡的只提醒

# 一列或一條的狀態,由弱到強;一條條款取它最弱的那一列
UNDECIDED, OLD, BY_AI, HANDED, BEFORE, SAID, OWNER = "undecided", "old", "ai", "handed", "before", "said", "owner"
WEAKEST = (UNDECIDED, OLD, BY_AI, HANDED, BEFORE, SAID, OWNER)
ZH = {UNDECIDED: "還沒決定", OLD: "舊寫法,誰定的沒查", BY_AI: "AI 定", HANDED: "主人說你先弄", BEFORE: "原本就這樣", SAID: "引得到話(決不決定得了沒查)", OWNER: "主人確認過"}

# asked(條款, 輸入, 預期) → 「當時問的是什麼」到預期為止的那一段;asked_max:那一行最多幾個字
Tools = collections.namedtuple("Tools", "asked asked_max")


def tail(means=None, by=AI, undo=None, own=False):
    """登記一筆回答時接在最後面的那一行;means 不給(不是回答某一列)只寫記的人。"""
    kind = f"這一筆是:{means}" + (f",之後要換改{undo}" if undo else "") + (f";{OWN}" if own else "") + ";" if means else ""
    return f"  ({kind}記的人:{by})"


def read_tail(line):
    """那一行 → {means, undo, own, by} 或 None(被改壞的、別的字)。"""
    m = _TAIL_RE.fullmatch(line.rstrip())
    return m and {"means": m[1], "undo": m[2], "own": bool(m[3]), "by": m[4]}


def tool_ask(source):
    """這一格是不是工具改成的待問 → 那一筆的編號或 None。"""
    m = _TOOL_ASK_RE.fullmatch(source)
    return m and m[1]


def is_ask(row):
    """這一列是不是寫了待問(寫得太短、格式不對的也算):沒有「這樣」可以照。"""
    return row["kind"] == "ask" or row["source"].startswith(_ASK_HEAD)


def set_source(line, source):
    """表格一行的最後一格換掉 → 新的一行;直線的算法同預期值表(反斜線跳脫的不算)。"""
    bars, i = [], 0
    while i < len(line):
        if line[i] == "\\":
            i += 1
        elif line[i] == "|":
            bars.append(i)
        i += 1
    closed = bool(bars) and not line[bars[-1] + 1:].strip()
    a, b = (bars[-2], bars[-1]) if closed else (bars[-1], len(line))
    return f"{line[:a + 1]} {source.replace('|', chr(92) + '|')} {line[b:]}".rstrip()


class View:
    """rows:[{id, lines, clause, input, body, source, kind, bad, qids}](bad:來源欄寫法不對的原因,沒有就空;qids:來源欄帶引句引到的原話編號);
    answers:照先後的 [{q, item, line, as_is, means, undo, own, asked, text, who, day, by}],讀不懂的那幾筆 broken 是 True;
    unread:那一節裡沒讀進去的行,每行一句(新計劃才擋);skipped:有直線卻沒當成列的行號,只講不擋;new:是不是新計劃;ruled:有對得上的人裁寫回的條款;
    said_old:條款行或來源欄寫了「使用者 日期」加原話的條款,只有舊計劃給。"""

    def __init__(self, rows, answers, tools, unread=(), skipped=(), new=False, ruled=(), said_old=()):
        self.tools, self.new, self.ruled, self.said_old = tools, new, set(ruled), set(said_old)
        self.answers = answers
        self.by_q = {a["q"]: a for a in answers if a["q"] and not a.get("broken")}
        self.unread, self.skipped = list(unread) if new else [], list(skipped)
        self.rows = [dict(r) for r in rows]
        self.clauses = {}
        for r in self.rows:
            r["asked"] = tools.asked(r["clause"], r["input"], r["body"])
            r["long"] = len(r["asked"]) >= tools.asked_max
            r["answer"] = max((a for a in answers if a["item"] == r["id"] or (not r["long"] and (a.get("asked") or "").startswith(r["asked"]))), key=lambda a: a["line"], default=None)
            r["state"], r["why"] = self._row(r)
            self.clauses.setdefault(r["clause"], []).append(r)

    def _means(self, a):
        return AS_IS if a["as_is"] else a["means"] if a["means"] in MEANS else REJECT

    def confirmed(self, r):
        """這一列主人最後一筆回答是照這樣。太長的列不算:印給主人看的字在預期之前就截斷了。題號不分空白多寡,所以另外比當時問的那幾格一字不差。"""
        a = r["answer"]
        return bool(a and not a.get("broken") and a["as_is"] and not r["long"] and (a.get("asked") or "").startswith(r["asked"]))

    def _row(self, r):
        a = r["answer"]
        if is_ask(r):
            done = tool_ask(r["source"]) or (a and not a.get("broken") and a["q"])
            return UNDECIDED, f"有人回了({done}),表還沒改:照那句話改好,來源寫成 {done}「引句」" if done else "寫了待問、還沒決定:" + ";".join(r["bad"]) if r["bad"] else "還沒人回答"
        if self.new and r["bad"]:
            return UNDECIDED, "看不出是誰定的:" + ";".join(r["bad"])
        if self.confirmed(r):
            return OWNER, ""
        return self._by_source(r), ""

    def _by_source(self, r):
        """只看來源欄,不看主人有沒有回照這樣。"""
        if any(self._means(self.by_q[q]) == HAND for q in r["qids"] if q in self.by_q):
            return HANDED
        return {"ai": BY_AI, "before": BEFORE, "unread": BEFORE}.get(r["kind"], OLD if r["bad"] else SAID)

    def loose_asks(self):
        """來源提到待問、又不是那種寫法的列(只有舊計劃會簽得過):提醒看一眼,不擋。"""
        return [r for r in self.rows if r["state"] != UNDECIDED and r["bad"] and "待問" in r["source"]]

    def other_answers(self):
        """主人說的不是照這樣的回答,照先後;有沒有照做這支不查,簽核時全部印出來。"""
        return [a for a in self.answers if not a["as_is"] and not a.get("broken")]

    def blocked(self):
        """不能簽的原因,每件一句;空的就是可以簽。"""
        return [*(f"第 {'、'.join(map(str, r['lines']))} 行 {r['clause']}:{r['why']}(題號 {r['id']})" for r in self.rows if r["state"] == UNDECIDED),
                *self.unread]

    def said(self, a, most=300):
        """一筆回答印成一行:種類、哪一筆、誰記的排在原話前面,原話再長也蓋不掉;截斷的講明全文在哪。"""
        if a.get("broken"):
            return f"第 {a['line']} 行提到題號 {a['item']},看不出主人怎麼說:是回答就照登記的寫法改好;不是、或後面已經重寫過,就拿掉題號"
        text = " ".join(a["text"].split())
        more = f"…(共 {len(text)} 字,全文看〈需求原話〉{a['q']})" if most and len(text) > most else ""
        return f"【{self._means(a)}】({a['q']};{a.get('by') or NOBODY}){a['who']} {a['day']}「{text[:most] if more else text}」{more}"

    def clause(self, cid):
        """一條條款的狀態。沒有列的看人裁寫回;都沒有回 None(表裡沒有這一條)。"""
        rows = self.clauses.get(cid, [])
        worst = min((r["state"] for r in rows), key=WEAKEST.index, default=None)
        if worst == UNDECIDED:
            return UNDECIDED
        if cid in self.ruled or cid in self.said_old:
            return OWNER
        if worst == OWNER and (self.skipped or self.unread):      # 有行沒讀進去,說不定是這一條的另一列:不說主人確認過,照來源欄講
            return min((self._by_source(r) for r in rows), key=WEAKEST.index)
        return worst

    def clause_zh(self, cid):
        s = self.clause(cid)
        return ZH[s] if s else "表裡沒有這一條"

    def undecided_clauses(self):
        return [c for c in self.clauses if self.clause(c) == UNDECIDED]

    def counts(self):
        c = collections.Counter(r["state"] for r in self.rows)
        return {"ai_open": c[BY_AI], "handed": c[HANDED], "confirmed": c[OWNER], "total": len(self.rows)}

    def blocked_counts(self):
        gone = [r for r in self.rows if r["state"] == UNDECIDED]
        ask = sum(is_ask(r) for r in gone)
        return {"ask": ask, "no_owner": len(gone) - ask, "ai_open": self.counts()["ai_open"], "unread": len(self.unread)}

    def plain(self):
        """這份計劃有沒有東西可講:舊計劃的來源全是舊寫法、沒人回答過,就照以前、什麼都不多印。"""
        return not self.new and not self.answers and all((r["state"] != UNDECIDED and r["bad"]) or r["kind"] in ("human", "agreed", "before", "unread") for r in self.rows)

    def listed(self, cid):
        """主人說不要的那一條,當初有沒有列過(不算 --not-wanted 自己登記的,與工具自己改的待問)→ 'answered'、'listed'、'unknown'。"""
        if any(not a.get("own") and a.get("asked", "").startswith(f"{cid}:「") for a in self.answers):
            return "answered"
        mine = self.clauses.get(cid, [])
        if any(r["kind"] in ("ai", "ask") and not self._by_own(r) for r in mine):
            return "listed"
        return "unknown"

    def _by_own(self, r):
        q = tool_ask(r["source"])
        return bool(q and self.by_q.get(q, {}).get("own") and not _was_listed(self.by_q[q]))


def _was_listed(a):
    """--not-wanted 登記的那一筆,當時那一列的來源是不是 AI 定或待問(那就真的在清單上)。"""
    source = (a.get("asked") or "").partition("」→「")[2].partition("」;")[2]      # 格子裡的「」登記時換成『』,只有一種切法
    return source.startswith(("AI 定", "AI定", "待問")) and not _TOOL_ASK_RE.match(source)


LISTED_ZH = {"answered": "問過、回過", "listed": "在清單上、查不到回答", "unknown": "查不到列過"}

# 主人的話換算得出來的那一種窄句型:整筆原話就是「N 甲單位 折 M 乙單位」
_RATE_RE = re.compile(r"(?:每 ?)?(\d{1,12}) ?([^\d\s]{1,12}?) ?(?:可以|可)?(?:折|抵|送|換|等於) ?(\d{1,12}) ?([^\d\s]{1,12})")
_NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def derived(quote, given, body):
    """原話整筆是一句比例,而且輸入照它整除算得出預期 → (算出的值, 算式) 或 None。百分比不能照比例放大,不收;算不算同一件事工具看不出,所以要逐筆印。"""
    m = _RATE_RE.fullmatch(quote.strip().rstrip("。.").strip())
    if m is None or "%" in quote or "\uff05" in quote:
        return None
    n, unit_in, k, unit_out = int(m[1]), m[2], int(m[3]), m[4]
    got = [_one(given, unit_in), _one(body, unit_out)]
    if None in got or not n or got[0] <= 0 or got[0] % n or got[0] // n * k != got[1]:
        return None
    return str(got[1]), f"{got[0]}÷{n}×{k}={got[1]}"


def _one(text, unit):
    """文字裡剛好一個整數、後面緊接那個單位、單位後面不再接字(分不是分鐘)→ 那個數,不然 None。"""
    nums = list(_NUM_RE.finditer(text))
    if len(nums) != 1 or not nums[0][0].isdigit() or len(nums[0][0]) > 15:
        return None
    rest = text[nums[0].end():].lstrip(" ")
    return int(nums[0][0]) if rest.startswith(unit) and not rest[len(unit):len(unit) + 1].isalnum() else None
