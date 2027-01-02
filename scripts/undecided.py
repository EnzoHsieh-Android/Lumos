# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""計劃〈預期值表〉的每一列:決定了沒、主人確認過沒(Projects/待問沒回答不能簽核_計劃)。

出處報告、規格閘、條款追溯、簽核、選擇點都問這一支,不各寫一套。這支不讀檔、不跑 git、不匯入主程式:
列與回答由主程式讀好傳進來。
每一列有工具蓋的固定編號(n-),主人的回答記在編號上、連同當時的內容指紋(Projects/預期值表每一列固定編號_計劃)。判一列只問兩件事:
這一題主人最後怎麼說、現在這個內容主人最後怎麼說。同意只對當時的內容有效,否決一直有效到他改口。不比兩段字像不像。
主人說改成別的,這支只看內容動過沒有;有沒有照他講的改看不出來,列給人看。只防疏忽,不防刻意造假:種類是登記的人寫的,工具不解讀句子。"""
import collections
import hashlib
import json
import re

AS_IS, CHANGE, HAND, REJECT = "照這樣", "改成別的", "你先弄", "不要這樣"
MEANS = (CHANGE, HAND, REJECT)          # 不是照這樣的三種;沒寫的一律當 REJECT
HUMAN, AI, NOBODY = "本人在終端", "AI 代記", "手寫,沒有紀錄"
OWN = "主人主動說的"                     # --not-wanted 登記的
TOOL_ASK = "待問:主人另有說法(見 {})"      # 工具改的來源格
_TOOL_ASK_RE = re.compile(r"待問:主人另有說法\(見 (Q[1-9]\d{0,5})\)")
_TAIL_RE = re.compile(r"  \((?=這一筆是:|記的人:)(?:這一筆是:(照這樣|改成別的|你先弄|不要這樣)(?:,之後要換改([^;,()]{1,10}))?(;主人主動說的)?;)?記的人:(本人在終端|AI 代記)(?:;編號:(n-[0-9a-f]{8});指紋:(1-[0-9a-f]{16}-[0-9a-f]{16}))?\)")
_ASK_HEAD = ("待問:", "待問\uff1a")      # 來源開頭正好是這幾個字才擋(半形或全形冒號);夾在句子裡的只提醒

# 一列或一條的狀態,由弱到強;一條條款取它最弱的那一列
UNDECIDED, OLD, BY_AI, HANDED, BEFORE, SAID, OWNER = "undecided", "old", "ai", "handed", "before", "said", "owner"
WEAKEST = (UNDECIDED, OLD, BY_AI, HANDED, BEFORE, SAID, OWNER)
ZH = {UNDECIDED: "還沒決定", OLD: "舊寫法,誰定的沒查", BY_AI: "AI 定", HANDED: "主人說你先弄", BEFORE: "原本就這樣", SAID: "引得到話(決不決定得了沒查)", OWNER: "主人確認過"}

# asked(條款, 輸入, 預期) → 「當時問的是什麼」到預期為止的那一段;asked_max:那一行最多幾個字;visible:拿掉看不見的字(空白不動)
Tools = collections.namedtuple("Tools", "asked asked_max visible", defaults=(str,))

# 治理帳裡跟編號有關的紀錄。stamps:蓋號 [{n, fp, plan, clause, input, body, source, at}];answers:登記回答 [{n, fp, plan, q, item, means, who, day, text, by, sha, at}];
# error:帳讀不到的原因;holders(編號們) → {編號: [現在也有它的別份計劃]},alive(計劃) → 那份還在不在:不給就不查。plan:現在這一份。
# seen:工具記過的每一版內容(蓋號時的、之後改過補記的)[{n, fp, item, at, loose, sent, input, body, source}]:講改了哪裡、他否決的那一版是不是只差空白。
Book = collections.namedtuple("Book", "plan stamps answers error holders alive seen", defaults=(None, None, ()))


def _sha(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode()).hexdigest()[:16]


def fingerprint(sent, given, body):
    """一列的兩個指紋 → 「1-條款句指紋-內容指紋」;1 是算法版本:進主線之後再改算法就要加號、舊的照舊版算。sent:條款原句,編號、綁的測試、範圍那些標記先拿掉;內容是輸入與預期。
    給的字要先過主程式的 _ud_content(題號也是它算的),這裡照給的算、不再整理。"""
    return f"1-{_sha(sent)}-{_sha(given, body)}"


def loose(r, visible=str):
    """一列去掉所有空白與看不見的字之後的短碼 → [條款句的, 輸入與預期的, 來源的]。★只准用在兩處:講「只有空白不同」、把他否決過的內容認出來(只會多擋)★;確認過沒有一律看指紋。"""
    sent, given, body, source = ("".join(visible(r[k]).split()) for k in ("sent", "input", "body", "source"))
    return [_sha(sent), _sha(given, body), _sha(source)]


def kept(r, num, **more):
    """蓋號或補記時記進治理帳的那一格:編號、指紋、題號、各欄當時的字(長的截斷)與去掉空白的短碼。"""
    return {"n": num, "fp": r["fp"], "item": r["id"], "loose": r["loose"], **{k: cut(r[k]) for k in ("clause", "sent", "input", "body", "source")}, **more}


def _sent_of(fp):
    return fp.split("-")[1]


def _body_of(fp):
    return fp.split("-")[2]


def tail(means=None, by=AI, undo=None, own=False, num=None, fp=None):
    """登記一筆回答時接在最後面的那一行;means 不給(不是回答某一列)只寫記的人。num、fp:那一列的編號與當時的指紋。"""
    kind = f"這一筆是:{means}" + (f",之後要換改{undo}" if undo else "") + (f";{OWN}" if own else "") + ";" if means else ""
    return f"  ({kind}記的人:{by}" + (f";編號:{num};指紋:{fp})" if num else ")")


def read_tail(line):
    """那一行 → {means, undo, own, by, n, fp} 或 None(被改壞的、別的字)。"""
    m = _TAIL_RE.fullmatch(line.rstrip())
    return m and {"means": m[1], "undo": m[2], "own": bool(m[3]), "by": m[4], "n": m[5], "fp": m[6]}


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
    closed = not line[bars[-1] + 1:].strip()
    a, b = (bars[-2], bars[-1]) if closed else (bars[-1], len(line))
    return f"{line[:a + 1]} {source.replace('|', chr(92) + '|')} {line[b:]}".rstrip()


def means_of(a):
    """一筆回答是哪一種;沒寫的當不要這樣。"""
    return AS_IS if a["as_is"] else a["means"] if a["means"] in MEANS else REJECT


def is_bare(a):
    """沒有編號的不要或要改:對不到是哪一列。"""
    return not a.get("broken") and not a["n"] and means_of(a) in (REJECT, CHANGE)


def _same_answer(a):
    """帳上與計劃裡是不是同一筆:sha 算的是題號、誰、日期、原話。"""
    return a["q"], a["n"], a["fp"], means_of(a), a["sha"]


def merge_answers(mine, book, want):
    """這一份的回答加上只在治理帳的(別份計劃登記的、或這一份登記過又刪掉的)→ 照先後的一串;只收有編號的,帳上的只收 want 裡的編號。
    時間一律用帳上的:計劃裡只有日期。排不出先後時否決排後面。"""
    out = [a for a in mine if a["n"] and not a.get("broken")]
    have = {_same_answer(a): a for a in out}
    extra = []
    for a in (a for a in (book.answers if book else ()) if a["n"] in want):
        twin = have.get(_same_answer(a))
        if twin:
            twin["at"] = a["at"]
        else:
            extra.append(a)
    for a in sorted(extra, key=lambda a: a["at"]):
        after = max((k + 1 for k, x in enumerate(out) if x["at"] and x["at"] < a["at"]), default=0)
        before = next((k for k, x in enumerate(out) if k >= after and x["at"] > a["at"]), len(out))
        out.insert(before if means_of(a) in (REJECT, CHANGE) else after, a)
    return out


# 題號連來源與條款句都算,問他之後動過任何一個字(空白也算)就換一個:登記在現在的題號上,會把新內容記成他說的
ASK_AGAIN = "請拿現在這一版重問主人,用新的題號登記"
BACK = "要記他對舊那一版怎麼說,就把那一列(連來源)與那一條條款的句子改回問他時的樣子,用 --answer {} 登記,登記完再改"
ONLY_GAPS = "只有空白不同(看不見的字也算;\u2423 是半形空白、\u25a1 是全形空白)"
_FIELDS = (("clause", "條款編號"), ("sent", "條款句"), ("input", "輸入"), ("body", "預期"), ("source", "來源"))


def _gaps(s, visible):
    """空白與看不見的字換成看得見的記號,其他照舊。"""
    return "".join({" ": "\u2423", "\u3000": "\u25a1"}.get(c, f"<U+{ord(c):04X}>") if c.isspace() or not visible(c) else c for c in s)


def compare(old, new, visible=None):
    """舊的與新的並排 → [「舊:…」, 「新:…」];只印不一樣的那幾格,舊的沒有紀錄的格不印。visible:只差空白或看不見的字時給,把它們印成看得見的記號。"""
    show = (lambda s: _gaps(s, visible)) if visible else str
    have = [(k, zh) for k, zh in _FIELDS if k in old]
    diff = [(k, zh) for k, zh in have if old[k] != cut(new[k])] or [(k, zh) for k, zh in have if len(new[k]) > CUT]      # 差在截斷的後面:印得出來的都一樣,講截斷的那幾格
    return [f"{name}:" + ";".join(f"{zh}「{show(cut(x[k]))}」" for k, zh in diff) for name, x in (("舊", old), ("新", new))]


class View:
    """rows:[{id, lines, clause, sent, input, body, source, kind, bad, qids, nums, fp}](bad:來源欄寫法不對的原因,沒有就空;qids:來源欄帶引句引到的原話編號;
    nums:每一行的固定編號(沒蓋過是 None);fp:指紋);
    answers:照先後的 [{q, item, line, as_is, means, undo, own, asked, text, who, day, by, n, fp, sha}],讀不懂的那幾筆 broken 是 True;
    unread:那一節裡不能放過的行,每行一句;prose:舊計劃的說明文字,只講不擋的行號;odd:編號的註解位置或寫法不對的行號;
    new:是不是新計劃;ruled:有對得上的人裁寫回的條款;said_old:條款行或來源欄寫了「使用者 日期」加原話的條款,只有舊計劃給;book:治理帳(不給就不驗編號)。"""

    def __init__(self, rows, answers, tools, unread=(), prose=(), new=False, ruled=(), said_old=(), odd=(), book=None):
        self.tools, self.new, self.ruled, self.said_old = tools, new, set(ruled), set(said_old)
        self.answers, self.book = [{"n": None, "fp": None, "sha": None, "plan": None, "at": "", **a} for a in answers], book
        self.by_q = {a["q"]: a for a in self.answers if not a.get("broken")}
        self.unread, self.prose, self.clauses = list(unread), list(prose), {}
        self.halted = bool(self.bare())      # 有一筆否決對不到是哪一列:整張表簽不了,哪一條都不說主人確認過,五站才會同一個答案
        self.rows = [{"nums": [None], "fp": "", "sent": "", **r} for r in rows]
        for r in self.rows:
            r["row"], r["loose"] = next(filter(None, r["nums"]), None), loose({"source": "", **r}, tools.visible)
        self.versions = {(x["n"], x["fp"]): x for x in (book.seen if book else ())}
        want = {n for r in self.rows for n in r["nums"]} | {a["n"] for a in self.answers} | {x["n"] for x in (book.stamps if book else ()) if x["plan"] == book.plan}
        self.said_rows = merge_answers(self.answers, book, want)
        self.last = {a["n"]: k for k, a in enumerate(self.said_rows)}      # {編號: 最後一筆排第幾}
        self.problems, self.unknown, mixed = self._check_numbers(odd)
        for r in self.rows:
            r["asked"] = tools.asked(r["clause"], r["input"], r["body"])
            r["long"] = len(r["asked"]) >= tools.asked_max
            r["mixed"] = r["row"] in mixed
            r["refused"] = self._refused(r)
            r["answer"] = self._answer(r)
            r["state"], r["why"] = self._row(r)
            self.clauses.setdefault(r["clause"], []).append(r)
        self.gone = self._gone()

    # ── 驗編號 ──

    def _known(self):
        """{編號: 它出現過的指紋};蓋號與每次回答時的都算。"""
        known = collections.defaultdict(set)
        for x in [*self.book.stamps, *self.said_rows]:
            known[x["n"]].add(x["fp"])
        return known

    def _check_numbers(self, odd):
        """→ ([每件一句], {工具沒蓋過的編號}, {分不出回答是誰的編號})。"""
        rows = [r for r in self.rows if r["row"]]
        out = [f"第 {no} 行有編號的註解,但位置或寫法不對 → 照原樣貼回條款編號後面;找不回來就拿掉,再跑 --number" for no in odd]
        if self.book is None or not (rows or self.said_rows):
            return out, set(), set()
        if self.book.error:
            return [*out, f"這份計劃有編號,可是治理帳讀不到,編號對不了({self.book.error})"], set(), {r["row"] for r in rows}
        known, mixed, at = self._known(), set(), collections.defaultdict(list)
        for r in rows:
            at[r["row"]].append(r)
            if len(set(r["nums"]) - {None}) > 1:
                mixed.add(r["row"])
                out.append(f"{_lines(r)} 內容一樣、編號卻不同 → 只留一行")
        for n, mine in at.items():
            if len(mine) > 1:
                mixed.add(n)
                out.append(f"{'、'.join(map(_lines, mine))} 是同一個編號 {n} → 留原本那一列,另一列拿掉編號再跑 --number")
        unknown = {n for n in at if n not in known}
        out += [f"{_lines(at[n][0])} 的編號 {n} 查不到是工具蓋的 → 再跑 --number,工具換一個新的" for n in at if n in unknown]
        copied = {n: f"{_lines(at[n][0])} 的編號 {n} 在別份計劃也有({'、'.join(held[:3])})→ 這一份是抄的就拿掉再跑 --number;別份才是抄的就去那一份拿掉" for n, held in self.elsewhere(n for n in at if n not in unknown).items()}
        mixed |= set(copied)
        out += copied.values()
        for n, m in self._swapped(at, known):
            mixed |= {n, m}
            out.append(f"{_lines(at[n][0])} 與 {_lines(at[m][0])} 的編號貼反了({n}、{m})→ 換回來")
        return out, unknown, mixed | unknown

    def elsewhere(self, nums):
        """抄來的編號:不是在這一份蓋的,而別份計劃現在也有它 → {編號: [那幾份]}。登記在它上面會改到那一份。"""
        here = {x["n"] for x in self.book.stamps if x["plan"] == self.book.plan}
        ask = [n for n in nums if n not in here]
        held = self.book.holders(set(ask)) if self.book.holders and ask else {}
        return {n: held[n] for n in ask if held.get(n)}

    def _swapped(self, at, known):
        """兩列的編號互相貼反:各自的內容從來不是自己編號的、卻是對方編號的。"""
        one = {n: mine[0]["fp"] for n, mine in at.items() if len(mine) == 1}
        lost = {n: fp for n, fp in one.items() if fp not in known[n]}
        by_fp = collections.defaultdict(list)
        for m in lost:
            for fp in known[m]:
                by_fp[fp].append(m)
        return [(n, m) for n, fp in lost.items() for m in by_fp[fp] if n < m and lost[m] in known[n]]

    # ── 一列的狀態 ──

    def _about(self, a, r):
        """回答 a 講的是不是現在這個內容。照這樣要一字不差;不要與要改的,只差空白或看不見的字也算同一個內容(他看到的是一樣的字)。"""
        if _body_of(a["fp"]) == _body_of(r["fp"]):
            return True
        was = self.versions.get((a["n"], a["fp"])) if means_of(a) != AS_IS else None
        return was is not None and was["loose"][1] == r["loose"][1]

    def _refused(self, r):
        """主人的否決還沒解開 → (再問一次 AGAIN 或 內容是他否決過的 STILL, 那一筆) 或 None。"""
        said, n = self.said_rows, r["row"]
        own = self.last.get(n, -1)
        if own >= 0 and means_of(said[own]) == REJECT:
            return AGAIN, said[own]
        cites = [self.by_q[q] for q in r["qids"] if q in self.by_q and self.by_q[q]["n"]]
        for a in cites:
            end = self.last[a["n"]]
            if means_of(a) == REJECT == means_of(said[end]) and own < end:
                return AGAIN, said[end]
        about = [(k, a) for k, a in enumerate(said) if r["fp"] and means_of(a) != HAND and self._about(a, r)]      # 你先弄不是表態:他沒有收回不要這個內容
        mine = max((k for k, a in about if a["n"] == n or (not a["plan"] and (_cid(a) == r["clause"] or _sent_of(a["fp"]) == _sent_of(r["fp"])))), default=-1)
        if mine >= 0 and means_of(said[mine]) != AS_IS:
            return STILL, said[mine]
        for a in cites:      # 引到的話只能多擋,不能幫忙解開:別題的照這樣不算這一題的
            end = max((k for k, x in about if x["n"] == a["n"]), default=-1)
            if end > mine and means_of(said[end]) != AS_IS:
                return STILL, said[end]
        return None

    def _answer(self, r):
        """這一列最後那一筆回答:記在它編號上的;沒有就是擋下它的那一筆;再沒有就看題號(還沒蓋號的)。"""
        if r["row"] in self.last:
            return self.said_rows[self.last[r["row"]]]
        return r["refused"][1] if r["refused"] else next((a for a in reversed(self.answers) if a["item"] == r["id"] and not a.get("broken")), None)

    def confirmed(self, r):
        """這個編號最後一筆是照這樣,兩個指紋都跟現在一樣,後面沒有讀不懂的行提到這一題。太長的列不算:印給主人看的字在預期之前就截斷了。編號有問題、帳讀不到的也不算。"""
        if r["row"] not in self.last or r["long"] or r["mixed"]:
            return False
        a = self.said_rows[self.last[r["row"]]]
        names = {r["id"], r["row"], *(x["item"] for x in self.said_rows if x["n"] == r["row"])}
        return a["as_is"] and r["fp"] == a["fp"] and not any(b.get("broken") and b["item"] in names and b["line"] > (0 if a["plan"] else a["line"]) for b in self.answers)

    def _row(self, r):
        a = r["answer"]
        if is_ask(r):
            done = tool_ask(r["source"]) or (a and a["q"])
            return UNDECIDED, f"有人回了({done}),表還沒改:照那句話改好,來源寫成 {done}「引句」" + (";他說的是不要這樣,改好還要再問他一次" if a and means_of(a) == REJECT else "") if done else "寫了待問、還沒決定:" + ";".join(r["bad"]) if r["bad"] else "還沒人回答"
        if r["refused"]:
            return UNDECIDED, self._refused_zh(r, *r["refused"])
        if self.new and r["bad"]:
            return UNDECIDED, "看不出是誰定的:" + ";".join(r["bad"])
        if self.confirmed(r) and not self.unread and not self.halted:      # 有行沒讀進去,說不定是這一條的另一列:不說主人確認過,照來源欄講
            return OWNER, ""
        return self._by_source(r), ""

    def _refused_zh(self, r, kind, a):
        where = f"{a['q']}" + (f",在 {a['plan']} 登記的" if a["plan"] else "")
        if kind == AGAIN:
            return f"主人說不要這樣({where}),改好也要再問主人一次,他說好就對這一列登記 --as-is"
        near = "" if _body_of(a["fp"]) == _body_of(r["fp"]) else ";跟他說的那一版只有空白或看不見的字不同,不算改過。他要的就是改空白的話,拿現在這一版再問他一次、登記 --as-is"
        if means_of(a) == REJECT:
            return f"現在寫的是主人否決過的內容({where}):改掉,或要再問主人一次{near}"
        return f"主人講了別的答案({where}),內容還沒改:照那句話改好;他後來講過要現在這個內容的話,把同一句原話對這一列登記 --as-is{near}"

    def _by_source(self, r):
        """只看來源欄,不看主人有沒有回照這樣。"""
        if any(means_of(self.by_q[q]) == HAND for q in r["qids"] if q in self.by_q):
            return HANDED
        return {"ai": BY_AI, "before": BEFORE, "unread": BEFORE}.get(r["kind"], OLD if r["bad"] else SAID)

    def loose_asks(self):
        """來源提到待問、又不是那種寫法的列(只有舊計劃會簽得過):提醒看一眼,不擋。"""
        return [r for r in self.rows if r["state"] != UNDECIDED and r["bad"] and "待問" in r["source"]]

    def other_answers(self):
        """主人說的不是照這樣的回答,照先後;簽核時印出來。"""
        return [a for a in self.answers if not a["as_is"] and not a.get("broken")]

    def blocked(self):
        """不能簽的原因,每件一句;空的就是可以簽。"""
        return [*(f"{_lines(r)} {r['clause']}:{r['why']}(題號 {r['id']})" for r in self.rows if r["state"] == UNDECIDED),
                *(f"第 {a['line']} 行主人的回答沒有編號,對不到是哪一列,整張表簽不了 → {self._bare_zh(a['item'])}{self.unlock(a['item'], a['q'])}" for a in self.bare()),
                *self.problems, *self.unread]

    def unlock(self, item, q):
        """沒有編號的否決怎麼解開 → 照順序的兩步。順序不能反。"""
        last = f"②登記好,才把 {q} 標頭的「答 …」拿掉,原話留著。"
        if any(r["id"] == item for r in self.rows):
            return f"照順序做:①這一列沒改過,用 --answer {item} 把這句話再登記一次(要帶他當時那一種 --means;他回的是選項代號,就用 --asked 連題目一起登記,題目檔先拿掉題號是舊的那幾題、代號也跟著拿掉);{last}沒有登記過就不要拿掉"
        return f"照順序做:①照現在這一版重問主人,用現在的題號登記;{last}★沒有重問過就不要拿掉★(那一列連條款整個拿掉、表上沒有東西可問的才直接做②)"

    def _bare_zh(self, item):
        """沒有編號的否決,題號已經不在表上的:講問他之後改了什麼、要記他對舊那一版怎麼說時怎麼做。"""
        return "" if any(r["id"] == item for r in self.rows) else f"{';'.join(self.moved(item))};{BACK.format(item)}。"

    def version(self, item):
        """題號是哪一個編號的哪一版 → 帳上記過的那一格(seen);帳上沒有就從登記過的回答拼(沒有條款句),都沒有回 None。"""
        old = next((x for x in reversed(self.book.seen if self.book else ()) if x["item"] == item), None)
        a = None if old else next((a for a in reversed(self.said_rows) if a["item"] == item), None)
        return old or (a and {"n": a["n"], "fp": a["fp"], "item": item, "at": a["at"], "loose": ["", "", ""], **(_asked_cells(a["asked"]) if a.get("asked") else {"clause": ""})})

    def became(self, item):
        """題號當時那一列,現在是表上哪幾列:同一個編號的;沒有就找去掉空白後一樣的;再沒有就找同一條裡、那一版之後才有的(刪掉重打的,分不出就都算)。查不到當時那一版、整列拿掉了都回空的。"""
        old = self.version(item)
        if old is None:
            return []
        first = {}
        for x in self.book.seen if self.book else ():
            first.setdefault(x["n"], x["at"])
        return ([r for r in self.rows if old["n"] in r["nums"]] or [r for r in self.rows if r["loose"] == old["loose"]]
                or [r for r in self.rows if r["clause"] == old["clause"] and (not first.get(r["row"]) or first[r["row"]] > old["at"])])      # 沒有時間的:這次才蓋、還沒進帳

    def moved(self, item):
        """題號不在現在的表上:問他之後改了什麼 → 幾句話,第一句講是哪一種,後面是舊的新的。當時那一版沒有紀錄就照實講。"""
        old, now = self.version(item), next(iter(self.became(item)), None)
        if old is None:
            return [f"題號 {item} 不在現在的表上,也沒登記過那一版的內容、查不到當時寫什麼:打錯了,或問他之後內容改過了(問之前先跑一次 --number,下次就講得出改了哪裡)"]
        if now is None:
            return [f"題號 {item} 的那一列已經不在這張表上了:把原話寫成〈需求原話〉一般的一筆就好(標頭不帶「答」)", f"舊:輸入「{old.get('input', '')}」;預期「{old.get('body', '')}」"]
        only = now["loose"] == old["loose"] and now["clause"] == old["clause"]
        if old["n"] not in now["nums"] and now["loose"] != old["loose"]:
            return [f"題號 {item} 的那一列已經不在這張表上了,同一條後來另外寫了{_lines(now)},分不出是不是同一列:當成內容改過", *compare(old, now)]
        return [f"題號 {item} 問過之後內容改過了" + (f",{ONLY_GAPS}" if only else ""), *compare(old, now, self.tools.visible if only else None)]

    def unrecorded(self):
        """已經有編號、而現在這一版沒記過的列 → 要補記的那幾格(again:不算新蓋的)。編號有毛病或帳讀不到的列不記(那時都算 mixed)。"""
        seen = {(x["n"], x["fp"], x["item"]) for x in self.book.seen} if self.book else None
        return [kept(r, r["row"], again=1) for r in self.rows if seen is not None and all(r["nums"]) and not r["mixed"] and (r["row"], r["fp"], r["id"]) not in seen]

    def gap_lines(self, r, a):
        """回答 a 之後那一列只動過空白 → 講這件事的幾句;動的不只空白、或當時那一版沒有紀錄,回空的。"""
        old = self.versions.get((a["n"], a["fp"]))
        if old is None or r["fp"] == a["fp"] or r["loose"][:2] != old["loose"][:2]:
            return []
        return [ONLY_GAPS, *compare({k: old[k] for k in ("sent", "input", "body")}, r, self.tools.visible)]

    def bare(self):
        """沒有編號的否決(手寫的、舊版工具登記的;沒寫種類也算):對不到是哪一列,整張表不簽。"""
        return [a for a in self.answers if is_bare(a)]

    def review(self):
        """要再給主人看的 → [(哪一種, 那一列, 那一筆回答)…]:因為否決而簽不了的、改成別的而內容動過的、確認過之後又改的、拿掉的。"""
        out = [(BLOCKED, r, r["refused"][1]) for r in self.rows if r["refused"] and not is_ask(r)]
        for r in self.rows:
            a = self.said_rows[self.last[r["row"]]] if r["row"] in self.last else None
            if a and r["state"] != UNDECIDED and a["fp"] != r["fp"] and means_of(a) in (CHANGE, AS_IS):
                out.append((CHANGED if means_of(a) == CHANGE else AFTER, r, a))
        return [*out, *((GONE, g, g["answer"]) for g in self.gone)]

    def review_counts(self):
        """簽核紀錄記的:拿掉幾列、改過而還沒再確認幾列,連同編號(最多 60 個,件數照實)。"""
        moved = [r["row"] for k, r, _a in self.review() if k in (CHANGED, AFTER)]
        gone = [g["row"] for g in self.gone]
        return {"gone_n": len(gone), "gone_rows": gone[:60], "changed_n": len(moved), "changed_rows": moved[:60]}

    def _stamps_here(self):
        """算這一份蓋過的紀錄。計劃改過檔名:原檔名已經不在,而現在有編號是在那個檔名下蓋的、這一份自己又沒有在那之前蓋過號 → 那個檔名的也算。"""
        first, mine = {}, {r["row"] for r in self.rows} | {a["n"] for a in self.said_rows}
        for x in self.book.stamps:
            first.setdefault(x["plan"], x["at"])
        begin = first.get(self.book.plan)
        olds = {x["plan"] for x in self.book.stamps if x["n"] in mine} if self.book.alive else ()
        olds = {p for p in olds if (begin is None or begin > first[p]) and not self.book.alive(p)}
        return [x for x in self.book.stamps if x["plan"] == self.book.plan or x["plan"] in olds]

    def _gone(self):
        """拿掉的列 → [{row, id, clause, input, body, source, fp, answer}]:這一份蓋過、或回答裡寫著的編號,現在表上沒有。只是換了編號(兩個指紋都一樣)的不算。"""
        if self.book is None or self.book.error:
            return []
        here, sames = {n for r in self.rows for n in r["nums"]}, {r["fp"] for r in self.rows}
        was = {x["n"]: {"row": x["n"], "id": x["item"], **{k: x[k] for k in ("clause", "input", "body", "source", "fp")}} for x in self._stamps_here()}
        for a in self.said_rows:
            if a.get("asked"):
                was[a["n"]] = {"row": a["n"], "id": a["item"], "fp": a["fp"], **_asked_cells(a["asked"])}
        return [{**x, "answer": self.said_rows[self.last[n]] if n in self.last else None, "state": GONE} for n, x in was.items() if n not in here and x["fp"] not in sames]

    def said(self, a, most=300):
        """一筆回答印成一行:種類、哪一筆、誰記的排在原話前面,原話再長也蓋不掉;截斷的講明全文在哪。"""
        if a.get("broken"):
            return f"第 {a['line']} 行提到{'編號' if a['item'].startswith('n-') else '題號'} {a['item']},看不出主人怎麼說:是回答就用 --answer 登記;不是、或後面已經登記過,就拿掉那一串"
        text = " ".join(a["text"].split())
        more = f"…(共 {len(text)} 字,全文看〈需求原話〉{a['q']})" if most and len(text) > most else ""
        return f"【{means_of(a)}】({a['q']}" + (f",在 {a['plan']} 登記的" if a.get("plan") else "") + f";{a.get('by') or NOBODY}){a['who']} {a['day']}「{text[:most] if more else text}」{more}"

    def clause(self, cid):
        """一條條款的狀態。沒有列的看人裁寫回;都沒有回 None(表裡沒有這一條)。"""
        rows = self.clauses.get(cid, [])
        worst = min((r["state"] for r in rows), key=WEAKEST.index, default=None)
        if worst == UNDECIDED:
            return UNDECIDED
        if cid in self.ruled or cid in self.said_old:
            return (worst or UNDECIDED) if self.halted else OWNER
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
        stuck = [r for r in self.rows if r["state"] == UNDECIDED]
        ask = sum(is_ask(r) for r in stuck)
        kinds = collections.Counter(r["refused"][0] for r in stuck if r["refused"] and not is_ask(r))
        return {"ask": ask, "no_owner": len(stuck) - ask - sum(kinds.values()), "ai_open": self.counts()["ai_open"], "unread": len(self.unread),
                "again": kinds[AGAIN] + len(self.bare()), "rejected": kinds[STILL], "numbers": len(self.problems)}

    def plain(self):
        """這份計劃有沒有東西可講:舊計劃的來源全是舊寫法、沒人回答過、編號也沒毛病,就照以前、什麼都不多印。"""
        return not (self.new or self.answers or self.unread or self.problems or any(r["refused"] for r in self.rows)) and all((r["state"] != UNDECIDED and r["bad"]) or r["kind"] in ("human", "agreed", "before", "unread") for r in self.rows)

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
        return bool(self.by_q.get(q, {}).get("own") and not _was_listed(self.by_q[q]))


def _lines(r):
    return f"第 {'、'.join(map(str, r['lines']))} 行"


def _cid(a):
    """一筆回答問的是哪一條:看當時問的那一行。"""
    return (a.get("asked") or "").partition(":「")[0]


CUT = 150


def cut(s, most=CUT):
    """記錄裡的一格最多留幾個字;截斷的講明。"""
    return s if len(s) <= most else s[:most - 6] + "…(截斷)"


def _asked_cells(asked):
    """「當時問的是什麼」那一行 → 四格,每格最多 150 字。格子裡的「」登記時換成『』,所以只有一種切法。"""
    cid, _a, rest = asked.partition(":「")
    given, _b, rest = rest.partition("」→「")
    body, _c, source = rest.partition("」;")
    return {k: cut(v) for k, v in (("clause", cid), ("input", given), ("body", body), ("source", source))}


def _was_listed(a):
    """--not-wanted 登記的那一筆,當時那一列的來源是不是 AI 定或待問(那就真的在清單上)。"""
    source = (a.get("asked") or "").partition("」→「")[2].partition("」;")[2]      # 格子裡的「」登記時換成『』,只有一種切法
    return source.startswith(("AI 定", "AI定", "待問")) and not _TOOL_ASK_RE.match(source)


AGAIN, STILL = "again", "still"                                                 # 否決還沒解開的兩種:要再問、內容是他否決過的
BLOCKED, CHANGED, AFTER, GONE = "blocked", "changed", "after", "gone"          # 要再給主人看的四種
REVIEW_ZH = {BLOCKED: "他否決過,還簽不了", CHANGED: "他說改成別的,內容動過了", AFTER: "他確認過之後又改了", GONE: "問過或蓋過號之後拿掉了"}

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
