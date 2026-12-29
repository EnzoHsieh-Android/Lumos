#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""審過的內容:代碼審的材料由這裡產生(第一行寫著它是哪個提交的內容),記通過時由這裡算「看過之後又多出來、沒人看過的檔」。

做法(Projects/記通過認看過的內容_計劃;家:Systems/審過的內容):拿最後一次看完整的那一版,把現在的分岔點逐個合進去,得到
「看過之後只接主線」該有的樣子,再跟現在這版整棵樹比。不同的檔就是沒人看過。
這支不匯入主程式:跑 git、讀卷證、認簿記檔、認程式檔、查主線都用主程式傳進來的 host。算不出來一律講原因,不當成看過。"""
import hashlib
import itertools
import json
import re
import time

HEADER = b"# lumos-freeze v1 "
_HEADER_RE = re.compile(rb"# lumos-freeze v1 base=(-|[0-9a-f]{40,64}(?:,[0-9a-f]{40,64})*) from=(-|[0-9a-f]{40,64}) head=([0-9a-f]{40,64})"
                        rb"(?: part=([0-9]{1,6})/([0-9]{1,6}) lines=([0-9]{1,9}))?")
_DIFF_TOP = re.compile(rb"(?m)^(?:diff --git |--- .*\n\+\+\+ .*\n@@ )")      # 差異檔的開頭;有的手打材料沒有 diff --git 那行
BLOB_MAX = 1 << 20              # git 當成二進位的檔,超過這個大小就只列檔名;程式檔例外,見 _opaque
BATCH_BYTES = 32 << 20          # 判是不是文字時,一批最多讀進記憶體的量;比它還大的程式檔也不讀
SPLIT_MIN, SPLIT_SAY = 200, 1800
BUDGET = 180                    # 一次判定或一次凍結最多幾秒
GIT_NEED = (2, 38)              # merge-tree --write-tree 從這一版開始有
REVIEW, SECURITY = "review", "security"     # 席位分類:算進人數的席、另外單獨算一次的席(高風險的資安)
WHOLE = 1_000_000               # 自動合併算不出內容的檔,差異前後要印幾行:大到等於整份
_STAMP = {"GIT_AUTHOR_DATE": "@1 +0000", "GIT_COMMITTER_DATE": "@1 +0000"}
_BOMS = ((b"\xff\xfe\0\0", "UTF-32"), (b"\0\0\xfe\xff", "UTF-32"), (b"\xff\xfe", "UTF-16"), (b"\xfe\xff", "UTF-16"))      # UTF-32 的開頭包含 UTF-16 的,要先比


class Stop(Exception):
    """判不出,而且補看也解不了(git 太舊、逾時、認不出主線…)。code 對到 STOP_SAY。"""

    def __init__(self, code, detail=""):
        super().__init__(code, detail)
        self.code, self.detail = code, detail


class Refuse(Exception):
    """凍結指令的輸入不對。訊息直接給人看。"""


def parse(material):
    """材料第一行 → (分岔點們, 看過的版本或 None, 這一版, (第幾包, 共幾包, 每包行數) 或 None);不是工具產的回 None。"""
    m = _HEADER_RE.fullmatch(material[:4096].split(b"\n", 1)[0])
    if not m:
        return None
    base, frm, head = (x.decode() for x in m.group(1, 2, 3))
    part = tuple(int(x) for x in m.group(4, 5, 6)) if m.group(4) else None
    return ([] if base == "-" else base.split(",")), (None if frm == "-" else frm), head, part


def hand_made(path, raw):
    """認得出是手打的材料:一份差異檔(前面可以有說明),或 .md 文件。空的、夾空字元、像工具寫的卻讀不懂、認不出是什麼的都不算,不知道當時看的是什麼。
    只給過渡用,過渡拿掉就一起拿掉。"""
    if b"\0" in raw or re.search(rb"(?m)^# lumos-f", raw):
        return False
    diff = _DIFF_TOP.search(raw)
    top = raw[:diff.start()] if diff else raw
    first = top.lstrip(b"\xef\xbb\xbf \t\r\n").split(b"\n", 1)[0].rstrip()
    if first and HEADER.startswith(first):
        return False
    if diff:
        return not re.search(rb"lumos-f|base=|from=|head=", top)
    return path.endswith(".md") and first.startswith((b"#", b"---"))


def split(material, lines):
    """把整份材料切成每包約 lines 行。每包第一行抄材料的第一行再加「第幾包」;從一支檔中間切開時重複檔頭與 @@ 那一行。"""
    top, *body = material.removesuffix(b"\n").split(b"\n")
    packs, cur, head, hunk = [], [], [], None
    for x in body:
        new_file = x.startswith(b"diff --git ")
        if new_file:
            head, hunk = [], None
        elif x.startswith(b"@@"):
            hunk = x
        if len(cur) >= lines:
            packs.append(cur)
            cur = [] if new_file else head + ([hunk] if hunk is not None and not x.startswith(b"@@") else [])
        if hunk is None:
            head.append(x)
        cur.append(x)
    packs.append(cur)
    return [b"%s part=%d/%d lines=%d\n" % (top, i, len(packs), lines) + b"\n".join(p) + b"\n" for i, p in enumerate(packs, 1)]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Tree:
    """一個 repo 的 git 查詢:同一次指令裡問過的不重問,全部共用一個截止時間。"""

    def __init__(self, host, budget=BUDGET):
        self.host, self.deadline = host, time.monotonic() + budget
        self._anc, self._raw, self._exp, self._size, self._real = {}, {}, {}, {}, {}

    def git(self, *args, ok=(0,), data=None, env=None):
        r = self.host.git(*args, deadline=self.deadline, data=data, env=env)
        if r is None:
            raise Stop("timeout", "git " + args[0])
        if ok is not None and r.returncode not in ok:
            raise Stop("git", f"git {args[0]}:" + r.stderr.decode("utf-8", "replace").strip()[:300])
        return r

    def commit(self, rev):
        """→ 完整提交編號,沒有這個提交回 None。只有這一支認得分支名,其他一律用編號問。"""
        r = self.host.commit(rev, self.deadline)
        if r is None:
            raise Stop("timeout", "git rev-parse")
        return r.stdout.decode("ascii", "replace").strip() if r.returncode == 0 else None

    def ancestor(self, a, b):
        if (a, b) not in self._anc:
            self._anc[a, b] = a == b or self.git("merge-base", "--is-ancestor", a, b, ok=(0, 1)).returncode == 0
        return self._anc[a, b]

    def bases(self, head, mains):
        """這一版跟各條主線的分岔點(照編號排)。空清單:沒有主線、跟主線沒有共同祖先,或這一版已經在主線上。"""
        if not mains:
            return []
        got = self.git("merge-base", "--all", head, *mains, ok=(0, 1)).stdout.decode().split()
        return [] if head in got else sorted(got)

    def recorded(self, rev):
        """rev 往前(含自己)最近一個記過通過或略過的提交;沒有回 None。"""
        got = self.host.recorded()
        if got is None:
            raise Stop("gov")
        return next((c for c in self.git("rev-list", rev).stdout.decode().split() if c in got), None) if got else None

    def vouched(self, base, head):
        """人給的起點之前審過沒有:起點到現在之間有哪一版記過通過或略過;或最近一筆紀錄到起點之間只多了紀錄檔與筆記。"""
        got = self.host.recorded()
        if got and not got.isdisjoint([base, *self.git("rev-list", "--ancestry-path", f"{base}..{head}").stdout.decode().split()]):
            return True
        near = self.recorded(base)
        if near is None:
            return False
        changes = self.raw(near, base)
        return not set(changes) - self.skipped(near, base, changes)

    def raw(self, left, right):
        """兩版之間變了的檔 → {路徑: (舊模式, 新模式, 舊內容編號, 新內容編號)};不偵測改名,子模組指標也算。
        回來時這些檔的內容一定都在:少了內容,git 認改名會靜靜當成不像,合併的結果跟著變。"""
        if (left, right) not in self._raw:
            ask = ("diff", "--no-ext-diff", "--no-textconv", "--raw", "-z", "--no-renames", "--no-abbrev", left, right)
            r = self.git(*ask, ok=None)
            if r.returncode:      # 多半是缺資料夾清單。合出來的那一版原專案沒有,拿合之前的真提交去補:它的清單不是新做的,就是合之前哪一邊的
                say = self.host.fetch(self.deadline, trees=[self._real.get(x, x) for x in (left, right)])
                if say:
                    raise Stop("lost", "資料夾清單;" + say)
                r = self.git(*ask)
            got = self.host.raw_changes(r.stdout)
            if got is None:
                raise Stop("git", "git diff --raw 的輸出讀不懂")
            self._have({v[i] for v in got.values() for i in (2, 3) if v[i - 2] not in ("000000", "160000")})
            self._raw[left, right] = got
        return self._raw[left, right]

    def _have(self, oids):
        """這些內容都要讀得到:缺的先補抓一次,還是缺就判不出。"""
        ask = sorted(oids - set(self._size))
        self._size.update((o, n) for o, n in zip(ask, self._ask_sizes(ask)) if n is not None)
        lost = [o for o in ask if o not in self._size]
        if lost:
            say = self.host.fetch(self.deadline, oids=lost)
            self._size.update((o, n) for o, n in zip(lost, self._ask_sizes(lost)) if n is not None)
            lost = [o for o in lost if o not in self._size]
        if lost:
            raise Stop("lost", f"檔案 {len(lost)} 份,例如 {lost[0][:12]}" + (f";{say}" if say else ""))

    def _ask_sizes(self, oids):
        got = self.host.sizes(oids, self.deadline) if oids else []
        if got is None:
            raise Stop("timeout", "git cat-file")
        return got

    def skipped(self, left, right, files, notes=True):
        """files 裡不用看的(簿記檔、筆記;簿記資料夾裡的程式檔不算)。"""
        got = self.host.skipped(left, right, files, notes)
        if got is None:
            raise Stop("git", "讀不到簿記資料夾裡的檔,分不出是不是程式")
        return got

    def expected(self, bases, seen):
        """把還沒進到 seen 的分岔點逐個合進去 → (合出來的樹或提交, 撞到的檔)。"""
        key = (tuple(bases), seen)
        if key in self._exp:
            return self._exp[key]
        cur, clash = seen, set()
        for b in bases:
            if self.ancestor(b, seen):
                continue
            ver = self.host.git_version()
            if ver and ver < GIT_NEED:
                raise Stop("git-old", ".".join(str(x) for x in ver))
            self._merge_inputs(b, cur)
            out = self.git("merge-tree", "--write-tree", "--name-only", "-z", b, cur, ok=(0, 1)).stdout.split(b"\0")
            clash.update(self.host.path(x) for x in out[1:out.index(b"", 1)])
            was, cur = cur, self.git("commit-tree", out[0].decode(), "-p", b, "-p", cur, "-m", "x",
                                     env={**self.host.identity, **_STAMP}).stdout.decode().strip()
            self._real[cur] = self._real.get(was, was)
        self._exp[key] = cur, clash
        return self._exp[key]

    def _merge_inputs(self, a, b):
        """自動合併會用到的內容先備齊(raw 會查):共同祖先到兩邊各改了什麼;共同祖先不只一個時 git 會先把它們互相合起來。"""
        todo, done = [(a, b)], set()
        while todo:
            pair = todo.pop()
            if pair in done:
                continue
            done.add(pair)
            olds = sorted(self.git("merge-base", "--all", *pair, ok=(0, 1)).stdout.decode().split())
            for x in olds:
                for side in pair:
                    if x != side:
                        self.raw(x, side)
            todo += itertools.combinations(olds, 2)

    def clash_sides(self, bases, frm, head, exp, clash):
        """撞到的檔跟哪幾版不同 → {檔: [左邊…]}:合出來的那一版、看過的版本、各個分岔點,內容相同的左邊只留一個;跟每一版都一樣的不列。
        第一個左邊是合出來的那一版:檔案跟資料夾同名時,git 改過的名字「原名~提交」只有那一版有。"""
        out = {}
        for f in sorted(clash):
            olds = {}
            for left in (exp, frm, *bases):
                v = self.raw(left, head).get(f)
                if v:
                    olds.setdefault((v[0], v[2]), left)
            if olds:
                out[f] = list(olds.values())
        return out

    def _merged(self, bases, exp, head, files):
        """files(撞到的)裡,自動合併有把兩邊內容放在一起、跟現在這版不同的:印「合出來的那一版到現在」就看得到兩邊各丟掉什麼。
        證據是 git 寫進去的衝突記號,帶著分岔點的編號;沒有記號就是合不出內容(二進位、子模組、捷徑、刪除對修改、改名撞名)。"""
        changes = self.raw(exp, head)
        oids = {f: changes[f][2] for f in files if f in changes and changes[f][0] in ("100644", "100755")}
        marks = [b"<<<<<<< " + b.encode() for b in bases]
        hit = {o for o, raw in self._read(list(dict.fromkeys(oids.values())), {}, BATCH_BYTES)
               if raw is not None and any(raw.startswith(m) or b"\n" + m in raw for m in marks)}
        return {f for f, o in oids.items() if o in hit}

    def _read(self, asked, limits, limit):
        """逐一給 (內容編號, 內容);太大不讀的內容是 None,讀不到的不給。limits:個別的大小上限,沒列的用 limit。分批讀,一批合計有上限。"""
        self._have(set(asked))
        size = self._size
        batches, total = [[]], 0
        for o in asked:
            n = size[o]
            if n > limits.get(o, limit):
                yield o, None
                continue
            if batches[-1] and total + n > BATCH_BYTES:
                batches.append([])
                total = 0
            batches[-1].append(o)
            total += n
        for batch in filter(None, batches):
            got = self.host.blobs(batch, [size[o] for o in batch], self.deadline)
            if got is None:
                raise Stop("timeout", "git cat-file")
            yield from ((o, raw) for o, raw in zip(batch, got) if raw is not None)

    # ── 產生材料 ──

    def material(self, bases, frm, head):
        """→ (材料位元組, 只看得到「有變」的檔, 要轉檔才好讀的 [(檔, 這一版的編碼;刪掉了是空字串)])。同樣三個輸入一定產出同樣的位元組。
        整份(frm 是 None)而分岔點不只一個時,先把它們合起來當左邊:只跟其中一個比,把另一邊的內容改回去會看不到。
        工具自己寫的帳本與判定檔不印:判定本來就略過它們,補看的小改動會被它們淹掉;檔名像紀錄、判定卻說要看的(捷徑、可執行檔)照印。"""
        near = frm or bases[0]
        left, clash = self.expected(bases, near)
        parts, opaque, wide = [], [], []
        changes = self.raw(left, head)
        in_box = {f: v for f, v in changes.items() if self._boxed(f)}
        sides = self.clash_sides(bases, near, head, left, clash)
        # 分岔點不只一個時一個一個合,後一次合不出內容不會留記號,前一次的記號會騙過 _merged:撞到的全部跟每一邊比
        merged = self._merged(bases, left, head, sides) if len(bases) == 1 else set()
        alone = {f: v for f, v in sides.items() if f not in merged}
        box = sorted(set(in_box) - self.skipped(left, head, in_box) - set(alone))
        main = [f for f in changes if f not in in_box and f not in alone]
        self._print(parts, opaque, wide, left, head, main, renames=True)
        self._print(parts, opaque, wide, left, head, box)
        by_left, told = {}, set()
        for f, lefts in alone.items():
            for x in lefts:
                by_left.setdefault(x, []).append(f)
        for x, files in by_left.items():       # 同一個左邊的檔一起印:一支一支印,幾百支就要好幾分鐘
            changes = self.raw(x, head)
            drop = self.skipped(x, head, {f: changes[f] for f in files if self._boxed(f)})
            files = [f for f in files if f not in drop]
            parts += [f"# 接主線時撞到,光看自動合併的結果分不出兩邊各改了什麼:{_quoted(f)} 跟接之前的每一邊各比一次,前後文全部印\n".encode() for f in files if f not in told]
            told.update(files)
            self._print(parts, opaque, wide, x, head, files, extra=(f"-U{WHOLE}",))
        text = b"".join(parts).decode("utf-8", "backslashreplace").encode("utf-8").replace(b"\0", b"\\x00")
        top = f"# lumos-freeze v1 base={','.join(bases) or '-'} from={frm or '-'} head={head}\n".encode()
        return top + text, sorted(set(opaque)), sorted(set(wide))

    def _boxed(self, f):
        """卷證資料夾裡的檔、檔名像工具紀錄的檔:要不要印得先問過 skipped,不跟著整棵樹一起印。"""
        return f.startswith(self.host.evidence_dir) or self.host.is_record(f)

    def _print(self, parts, opaque, wide, left, head, files, renames=False, extra=()):
        """印 files 的差異:先組出兩棵只有這些檔的樹再比,不把檔名放進 git 的指令。點名會連同名資料夾底下的檔一起印、排除會連它們一起扣,
        檔多時指令還會長到系統不收。只有一邊看得懂的檔印「有變」加看得懂的那一邊。renames:要不要認改名;extra:多給 git diff 的旗標。"""
        if not files:
            return
        shown, hidden, only_new, only_old, utf16 = self._opaque(left, head, files)
        some = sorted({*hidden, *only_new, *only_old})
        opaque += some
        wide += utf16
        changes = self.raw(left, head)
        for names, more, sides in ((shown, ("--text",) if renames else ("--text", "--no-renames"), (0, 1)), (some, ("--no-renames",), (0, 1)),
                                   (only_new, ("--text", "--no-renames"), (1,)), (only_old, ("--text", "--no-renames"), (0,))):
            if names:
                parts.append(self.git("diff", "--no-ext-diff", "--no-textconv", *self.host.diff_args, *more, *extra, *self._pair(changes, names, sides)).stdout)
        # 沒印全就一定寫一行,只在這裡判斷,不分檔案種類:哪一種檔不用講,就會有內容扮成那一種
        for f in some:
            new, old = (f not in kept and bool(changes[f][i].strip("0")) for i, kept in ((3, only_new), (2, only_old)))
            if new or old:
                what = "這一版和舊版" if new and old else "這一版" if new else "舊版"
                parts.append(f"# 沒有印全:{_quoted(f)} 的{what}解不開或太大,內容不在這裡。直接打開看,看過才算數\n".encode())

    def _pair(self, changes, names, sides=(0, 1)):
        """只有 names 這些檔的兩棵樹 (舊, 新);不在 sides 裡的那一邊是空樹。組完核對每一支的模式與內容編號:有一處不一樣就停,不可以默默印少。"""
        a, b = (self._only(changes, names if side in sides else (), side) for side in (0, 1))
        got = self.raw(a, b)
        for f in {*names, *got}:
            want = [changes[f][i] if i % 2 in sides else "0" for i in range(4)] if f in names else ["0"] * 4
            if [x.strip("0") and x for x in got.get(f, ("0",) * 4)[:4]] != [x.strip("0") and x for x in want]:
                raise Stop("git", f"組不出只有要看的檔的樹,git 不收這個檔名或模式:{_quoted(f)}")
        return a, b

    def _only(self, changes, names, side):
        """只有 names 這些檔的樹(side:0 舊版、1 新版;那一版沒有的檔就不放)。用另外命名的索引檔組:
        git 在預設的索引裡看到 .gitattributes 與 .gitmodules 會照著做,專案提交的設定就漏進材料(子模組設成忽略變動就不印)。"""
        rows = [f"{changes[f][side]} {changes[f][2 + side]}\t".encode() + self.host.raw_path(f) + b"\0" for f in names if changes[f][2 + side].strip("0")]
        if not rows:
            return self.host.empty_tree()
        env = {"GIT_INDEX_FILE": "picked.index"}
        self.git("read-tree", "--empty", env=env)
        self.git("update-index", "-z", "--index-info", data=b"".join(rows), env=env)
        return self.git("write-tree", "--missing-ok", env=env).stdout.decode().strip()

    def _opaque(self, left, head, files):
        """→ (整支照印, 只列檔名, 只印新版, 只印舊版, [(UTF-16 或 UTF-32 的檔, 這一版的編碼)])。git 當成二進位的才看內容,新舊兩版各看各的:
        有寬字元記號、去掉空字元就是 UTF-8 的看得懂;程式檔就算解不開也算,多大都一樣:審查員看不到的內容會被當成看過。
        看不懂的只有:不是程式又解不開、認得出是影片的(.ts 與 .mts 也是影片的副檔名)、大到不讀的。舊版看得懂的檔,新版解不開也照印:
        不然加一個空字元,新加的內容就不見,只剩舊的被刪掉。開頭像圖檔或壓縮檔的除外(文字指標換回真的圖檔會倒進幾萬行),由 _print 寫一行。
        不看屬性檔怎麼標:標一行就能把文字檔藏起來。"""
        marked = self._marked(left, head, files)
        shown, hidden, only_new, only_old, wide = sorted(set(files) - set(marked)), [], [], [], []
        changes = self.raw(left, head)
        oids = {f: [o for o in changes[f][2:4] if o.strip("0")] for f in marked}
        code = {f for f in marked if self.host.is_code(f)}
        links = {changes[f][i + 2] for f in marked for i in (0, 1) if changes[f][i] == "160000"}      # 別的專案的提交編號,這裡本來就沒有,不去查
        ask = [o for o in dict.fromkeys(o for f in marked for o in oids[f]) if o not in links]
        kind = dict.fromkeys(links, "bin") | self._kinds(ask, {o for f in code for o in oids[f]})
        for f in marked:
            kinds = [kind[o] for o in oids[f]]
            if any(k.startswith("UTF-") for k in kinds):
                now = kinds[-1] if changes[f][3].strip("0") else ""
                wide.append((f, now if now.startswith("UTF-") else ""))
            film = f.lower().endswith((".ts", ".mts"))      # 程式檔裡只有這兩種副檔名也是影片的
            clear = [k == "text" or k.startswith("UTF-") or (f in code and (k in ("bin", "media") or (k == "video" and not film))) for k in kinds]
            if clear[0] and kinds[-1] == "bin":
                clear[-1] = True
            (shown if all(clear) else hidden if not any(clear) else only_new if clear[-1] else only_old).append(f)
        return sorted(shown), hidden, only_new, only_old, wide

    def _marked(self, left, head, files):
        """files 裡 git 當成二進位的。"""
        changes = self.raw(left, head)
        out = self.git("diff", "--no-ext-diff", "--no-textconv", "--numstat", "-z", "--no-renames", *self._pair(changes, files)).stdout
        return [self.host.path(x[4:]) for x in out.split(b"\0") if x.startswith(b"-\t-\t")]

    def _kinds(self, asked, code):
        """內容編號 → "UTF-16"/"UTF-32"/"text"/"media"(圖檔、壓縮檔)/"video"/"bin"/"unread"(太大不讀)。code(程式檔的內容)讀到一批的上限為止。"""
        out = dict.fromkeys(asked, "bin")
        out.update((o, "unread" if raw is None else _kind(raw)) for o, raw in self._read(asked, dict.fromkeys(code, BATCH_BYTES), BLOB_MAX))
        return out


_VIDEO = ((0, 188), (4, 192), (0, 204))      # MPEG 傳輸串流的影片:(第一個同步位元組在哪, 每包幾位元組),同步位元組固定是 G;192 的是攝影機存的,每包前面多 4 位元組時間;204 的是廣播用的,後面多 16 位元組糾錯碼


_MEDIA = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"RIFF", b"%PDF-", b"PK\x03\x04", b"\x1f\x8b")      # 圖檔、文件、壓縮檔的開頭


def _quoted(f):
    """檔名寫進材料的一行裡:換行與看不見的字元跳脫掉,檔名不能自成一行。"""
    return json.dumps(f, ensure_ascii=not f.isprintable())


def _is_video(raw):
    """只認大的:小檔照印也看得完,不必冒看錯的險。"""
    return len(raw) > BLOB_MAX and any(not raw[at::step].strip(b"G") for at, step in _VIDEO)


def _kind(raw):
    enc = next((name for mark, name in _BOMS if raw.startswith(mark)), None)
    if enc:
        return enc
    if raw.lstrip(b"\xef\xbb\xbf \t\r\f\v").startswith(b"#!"):
        return "text"
    try:
        raw.replace(b"\0", b"").decode("utf-8")
    except UnicodeDecodeError:
        return "media" if raw.startswith(_MEDIA) else "video" if _is_video(raw) else "bin"
    return "text"


# ── 凍結 ──

def freeze(tree, frm=None, base=None):
    """凍現在這一版 → (材料, 只列檔名的檔, 要轉檔的檔)。輸入不對丟 Refuse,git 那邊的問題丟 Stop。"""
    if frm and base:
        raise Refuse("--from 與 --base 只能給一個:補看用 --from,整份用 --base")
    head = tree.commit("HEAD")
    if not head:
        raise Refuse("這個 repo 還沒有提交")
    mains = tree.host.mainlines(tree.deadline)
    now = tree.bases(head, mains)
    if frm:
        seen = _seen(tree, frm, head)
        out = tree.material([b for b in now if not tree.ancestor(b, seen)], seen, head)
    else:
        out = tree.material(_start(tree, base, head, mains, now), None, head)
    if b"\n" not in out[0].rstrip(b"\n"):
        raise Refuse("沒有任何改動要看,不用凍")
    return out


def _seen(tree, frm, head):
    """--from → 看過的那個提交。"""
    seen = tree.commit(frm)
    if not seen:
        raise Refuse(f"--from 的提交 {frm} 不在這個 repo 裡(可能被 git 清掉了):改凍整份,不帶 --from")
    if seen == head:
        raise Refuse("--from 就是現在這一版,看過之後沒有新的提交,不用再凍")
    return seen


def _start(tree, base, head, mains, now):
    """整份材料的起點(清單):有分岔點就是全部的分岔點,沒有才用人給的 --base。"""
    if now:
        if base:
            _check_base(tree, base, head, now)
        return now
    if base == "root":
        return [tree.host.empty_tree()]
    if base:
        start = _check_base(tree, base, head, now)
        if not tree.vouched(start, head):
            raise Refuse(f"--base 之前還有提交沒記過通過或略過,從這裡凍的話那些改動沒有人看:改給 --base {tree.recorded(start) or 'root'}")
        return [start]
    why = "這一版已經在主線上,算不出起點" if any(tree.ancestor(head, m) for m in mains) else "算不出這條分支從哪裡開始"
    raise Refuse(why + ":自己給 --base <這次工作開始前的提交>,從第一個提交開始就給 --base root")


def _check_base(tree, base, head, now):
    """--base → 那個提交;不在、不是祖先、有分岔點可比而它不是分岔點都拒絕。"""
    early = "這條分支算得出分岔點,拿掉 --base 就好:從更早的地方比,刪掉或改回主線的內容會看不出來"
    if base == "root":
        raise Refuse(early)
    start = tree.commit(base)
    if not start:
        raise Refuse(f"--base 的提交 {base} 不在這個 repo 裡")
    if start == head or not tree.ancestor(start, head):
        raise Refuse("--base 要是現在這一版之前的提交")
    if now and start not in now:
        raise Refuse("(比分岔點早)" + early if any(tree.ancestor(start, b) for b in now) else "--base 比這條分支的分岔點晚,只凍得到後半段。" + SPLIT_STEP)
    return start


SPLIT_STEP = f"大改動不能一段一輪分開審:改用同一輪切包 --split {SPLIT_SAY},每包派給不同席"


# ── 判定 ──

class Result:
    """state:seen 都看過/unseen 有沒人看過的檔/redo 判不出、重凍整份補看一輪解得了/stop 判不出、補看解不了。還沒提交由呼叫端先擋。"""

    def __init__(self, state, files=None, code="", detail="", seen=None, given=False, root=None):
        self.state, self.files, self.code, self.detail = state, files or {}, code, detail
        self.seen, self.given, self.root = seen, given, root
        self.now, self.landed, self.opaque, self.after_accept = [], False, (), False
        self.start = self.short = None      # 整份重凍時要給的 --base(算得出分岔點就不用);少派了哪幾包 (輪次, [第幾包…], 共幾包)
        self.cmd = ""                       # 補看要用的凍結指令,主程式填


class Judge:
    """rounds:照帳上順序的 [{"id", "why"(帳本身就不對的原因碼或 None), "path", "sha", "seats": [(分類, 快照路徑, 快照指紋)…]}]。"""

    def __init__(self, tree, rounds):
        self.tree, self.rounds = tree, rounds
        self._mat, self._regen, self.regenerated, self.opaque = {}, {}, 0, set()
        self.head, self.mains, self.now, self.landed = None, [], [], False
        self.short = {}      # (第幾輪, 席位分類) → ([少的包…], 共幾包)

    def locate(self):
        """查這一版、各條主線與分岔點。另外一步:過渡只看材料有沒有第一行,不必先查主線。"""
        tree = self.tree
        self.head = tree.commit("HEAD")
        self.mains = tree.host.mainlines(tree.deadline)
        self.now = tree.bases(self.head, self.mains)
        self.landed = bool(self.mains) and any(tree.ancestor(self.head, m) for m in self.mains)

    def no_header(self):
        """確認沒有一輪用過新材料,才給過渡。要有正面證據:帳上記的每一份材料都讀得到、內容沒變、認得出是手打的;或那一筆根本沒記材料。"""
        def by_hand(path, sha):
            state, raw = self.tree.host.read(path, sha)
            return state == "ok" and hand_made(path, raw)
        return all(r["why"] != "mixed" and all(by_hand(*m) for m in r["mats"]) for r in self.rounds)

    def load(self, i):
        """第 i 輪的材料 → (位元組, 解讀好的第一行) 或 (None, 原因碼)。"""
        if i not in self._mat:
            r = self.rounds[i]
            if r["why"]:
                self._mat[i] = None, r["why"]
            else:
                state, raw = self.tree.host.read(r["path"], r["sha"])
                head = parse(raw) if state == "ok" else None
                self._mat[i] = ((None, "changed" if state == "mismatch" else "missing") if state != "ok"
                                else (raw, head) if head and not head[3] else (None, "part" if head else "no-header" if hand_made(r["path"], raw) else "odd"))
        return self._mat[i]

    def complete(self, i, raw, role):
        """這一輪這種席合起來有沒有拿到整份:有一席拿整份,或拿齊用同一個行數切出來的每一包。"""
        r = self.rounds[i]
        seats = [(p, s) for tag, p, s in r["seats"] if tag == role]
        got = {s for _p, s in seats}
        if r["sha"] in got:
            return True
        sizes = set()
        for path, sha in {s: (p, s) for p, s in seats}.values():
            state, pack = self.tree.host.read(path, sha)
            head = parse(pack) if state == "ok" else None
            if head is None or not head[3]:
                got.discard(sha)
            elif head[3][2] >= SPLIT_MIN:
                sizes.add(head[3][2])
        for n in sizes:
            packs = [sha256(p) for p in split(raw, n)]
            miss = [k for k, s in enumerate(packs, 1) if s not in got]
            if not miss:
                return True
            if len(miss) < len(self.short.get((i, role), (packs,))[0]):
                self.short[i, role] = miss, len(packs)
        return False

    def stands(self, i, role, memo):
        """第 i 輪對這種席算不算數 → (算不算, 原因碼, 起點沒核對過嗎, 追到最前面那份整份材料的起點)。"""
        if i not in memo:
            memo[i] = self._stands(i, role, memo)
        return memo[i]

    def _stands(self, i, role, memo):
        raw, head = self.load(i)
        if raw is None:
            return False, head, False, None
        if not self.complete(i, raw, role):
            return False, "partial", False, None
        bases, frm, seen, _part = head
        tree, empty = self.tree, self.tree.host.empty_tree()
        if any(x != empty and not tree.commit(x) for x in (*bases, *([frm] if frm else ()), seen)):
            return False, "gone", False, None
        out = self._chained(i, role, memo, bases, frm) if frm else self._based(bases, empty)
        if not out[0]:
            return out
        if i not in self._regen:
            self.regenerated += 1
            again, hidden, _wide = tree.material(bases, frm, seen)
            self._regen[i] = again == raw
            self.opaque.update(hidden)
        return out if self._regen[i] else (False, "regen", False, None)

    def _chained(self, i, role, memo, bases, frm):
        """增量:合進來的都是主線,而且往前接得到一輪算數的。"""
        if not all(any(self.tree.ancestor(b, m) for m in self.mains) for b in bases):
            return False, "not-mainline", False, None
        for j in range(i - 1, -1, -1):
            h = self.load(j)
            if h[0] is not None and h[1][2] == frm:
                prev = self.stands(j, role, memo)
                if prev[0]:
                    return prev
        return False, "gap", False, None

    def _based(self, bases, empty):
        """整份:起點不能比現在的分岔點晚,也不能是第一個提交(比不出刪掉了主線的什麼);沒有分岔點可比時,起點之前要有通過或略過的紀錄。
        比現在的分岔點早不擋:凍的當時還沒接新主線,或疊在上面的那條分支後來先合進去了。"""
        if bases == [empty]:
            return (False, "root-base", False, None) if self.now else (True, "", False, empty)
        if not self.now:
            return (True, "", True, bases[0]) if self.tree.vouched(bases[0], self.head) else (False, "unvouched", False, None)
        ok = all(any(self.tree.ancestor(b, n) for n in self.now) for b in bases)
        return (True, "", False, bases[0]) if ok else (False, "late-base", False, None)

    def since(self, seen):
        """看過 seen 之後,沒人看過的檔 → {路徑: "changed" 又改了/"clash" 接主線時撞到}。"""
        tree = self.tree
        exp, clash = tree.expected(self.now, seen)
        changes = tree.raw(exp, self.head)
        out = {f: "changed" for f in set(changes) - clash - tree.skipped(exp, self.head, changes)}
        for f, lefts in tree.clash_sides(self.now, seen, self.head, exp, clash).items():
            if any(f not in tree.skipped(x, self.head, {f: tree.raw(x, self.head)[f]}) for x in lefts):
                out[f] = "clash"
        return out

    def run(self, roles):
        """roles:要各算一次的席位分類。"""
        if self.head is None:
            self.locate()
        res = Result("seen", seen={})
        res.now, res.landed = self.now, self.landed
        for role in roles:
            memo, why = {}, "none"
            for i in range(len(self.rounds) - 1, -1, -1):
                ok, code, given, root = self.stands(i, role, memo)
                if ok:
                    break
                why = code if i == len(self.rounds) - 1 else why
            else:
                res.state, res.code, res.detail = "redo", why, role
                return self._whole(res)
            seen = self.load(i)[1][2]
            res.seen[role] = i, seen
            res.given, res.root = res.given or given, res.root or root
            for f, w in self.since(seen).items():
                res.files.setdefault(f, w)
        if not self.now and res.root:      # 算不出分岔點:重凍整份要自己給起點
            res.start = "root" if res.root == self.tree.host.empty_tree() else res.root
        res.state, res.opaque = "unseen" if res.files else "seen", sorted(self.opaque)
        return res

    def _whole(self, res):
        """沒有一輪算數:整條分支改到的檔都當成沒人看過;少派了哪幾包也講。"""
        tree, last = self.tree, len(self.rounds) - 1
        if self.now:
            files = self.since(self.now[0])
        else:
            near = tree.recorded(self.head + "^") if tree.commit(self.head + "^") else None
            res.start, start = near or "root", near or tree.host.empty_tree()
            changes = tree.raw(start, self.head)
            files = set(changes) - tree.skipped(start, self.head, changes)
        res.files = dict.fromkeys(files, "none")
        if res.code == "partial" and (last, res.detail) in self.short:
            res.short = (self.rounds[last]["id"], *self.short[last, res.detail])
        return res


def oldest_seen(res):
    """補看要從哪一版接:兩種席各自看過的版本裡較早的那個。"""
    return min(res.seen.values())[1] if res.seen else None


def content(tree, base, head):
    """「審過的內容」的指紋:base 到 head 每支非簿記檔一段「舊模式 新模式 舊內容編號 新內容編號 路徑」加一個空字元,照路徑位元組排序,sha256。"""
    changes = tree.raw(base, head)
    drop = tree.skipped(base, head, changes, notes=False)
    rows = sorted((tree.host.raw_path(f), v) for f, v in changes.items() if f not in drop)
    return sha256(b"".join(" ".join(v[:4]).encode() + b" " + p + b"\0" for p, v in rows))


# ── 要不要再看一次 ──

def decide(fr, res, accept, light_full=False):
    """原本的結論 fr 加上判定結果 → 新的結論(計劃〈誰決定要不要再看〉那張表,由上往下第一個成立的算)。
    accept:最新人裁 → None 沒有/("extra-round", None)/("accept-risk", 人裁之後又變的檔或 None=比不了)。light_full:輕量迴圈已經記滿兩筆。"""
    v = fr["verdict"]
    fr = dict(fr, cover=res)
    if v in ("undecidable", "needs-decision"):
        return fr
    if res.state == "stop":
        return dict(fr, verdict="undecidable", why="cover-stop")
    if res.state != "seen" and accept and accept[0] == "accept-risk":
        if accept[1] == {}:
            return dict(fr, verdict="accepted", why="cover")
        res.after_accept = True
        return dict(fr, verdict="needs-decision", why="cover")
    if v == "accepted" or v == "recheck" or res.state == "seen":
        return fr
    over = light_full if fr.get("light") else fr["cap"] is not None and fr["rounds"] > fr["cap"]
    if over and not (accept and accept[0] == "extra-round"):
        return dict(fr, verdict="needs-decision", why="cover")
    return dict(fr, verdict="recheck", why="cover")


# ── 給人看的句子 ──

STOP_SAY = {      # 判不出、補看也解不了:(哪裡出事, 怎麼修)
    "git-old": ("這條分支接過新的主線,git {detail} 太舊,算不出接完該長怎樣", f"把 git 升到 {GIT_NEED[0]}.{GIT_NEED[1]} 以上再跑一次"),
    "timeout": ("git 跑太久或跑不起來({detail})", "電腦比較閒的時候再跑一次;再逾時就用整份重新凍結審一輪(不帶 --from),判定只需要算那一輪"),
    "no-mainline": ("有遠端分支,但認不出哪一條是主線", "跑 git remote set-head origin -a(遠端不叫 origin 就換成它的名字)再跑一次"),
    "shallow": ("這份 repo 只抓了最近的歷史,往前查不到", "跑 git fetch --unshallow 抓回完整歷史再跑一次"),
    "lost": ("這份 repo 少了一部分內容,補抓不到({detail})", "連得上遠端時再跑一次;還是缺就重新 clone 完整的一份(不帶 --filter)"),
    "git": ("git 做不下去({detail})", "照 git 的訊息修好(權限、磁碟空間、壞掉的物件)再跑一次"),
    "gov": ("治理帳讀不到,看不出起點之前有沒有審過", "修好治理帳(docs/.governance-log.jsonl 與 docs/.ledger/governance/;有版控就對照上一版)再跑一次"),
    "not-code": ("迴圈編號不是 code- 開頭,不是代碼審迴圈,看不出審的是哪一版程式", "換一個 code- 開頭的新編號開代碼審"),
}
REDO_SAY = {      # 判不出,重凍整份補看一輪就解得了
    "none": "還沒有任何一輪審查",
    "no-header": "材料不是用 lumos code-loop freeze 凍的,看不出審的是哪一版",
    "odd": "材料看不懂:是空的、夾了空字元,或認不出是差異檔、文件還是工具凍的,不知道當時給審查員看的是什麼",
    "missing": "審查紀錄沒帶材料,或材料檔已經讀不到",
    "changed": "材料檔的內容跟記帳時不一樣了",
    "mixed": "同一輪的席位記了不同的材料",
    "part": "審查紀錄的 --spec 填的是其中一包,不是整份材料",
    "partial": "有一部分材料沒有派給算人數的席(少派一包、手切的包,或只派了別種席)",
    "gone": "審過的那個提交已經不在這個 repo 裡",
    "late-base": "材料只凍了分支的後半段",
    "root-base": "材料是從第一個提交算起的,看不出刪掉或改回了主線的哪些內容",
    "unvouched": "材料的起點是人給的,起點之前還有提交沒記過通過或略過",
    "not-mainline": "材料裡合進來的不是主線",
    "gap": "往前接不到前一輪:中間有一段沒有人看完整",
    "regen": "照材料第一行重新產生,內容跟記帳的材料不一樣(材料改過,或 git 換了版本)",
}
_SEGMENT = ("partial", "late-base")      # 看起來像「一段一輪」的兩種,都要講改用同一輪切包
_ROLE_SAY = {REVIEW: "一般審查席", SECURITY: "資安席"}
_FILE_SAY = {"changed": "看過之後又改了", "clash": "接主線時撞到"}
LIST_MAX = 10
ACCEPT_SAY = "補看只找到小問題時,可以附理由接受、不改程式就結束;改了就要再看一次"


def stop_say(code, detail=""):
    why, fix = STOP_SAY.get(code, STOP_SAY["git"])
    return why.format(detail=detail or "沒有訊息"), fix


def unseen_say(res, clean):
    """判定結果 → 「哪些檔沒人看過」的幾行(第一行是總結)。clean:檔名印出來之前的消毒。"""
    if res.state != "unseen":
        roles = _ROLE_SAY.get(res.detail, "")
        out = ["比不出最後這一版有沒有人看過:" + (roles + ",最後一輪" if roles else "") + REDO_SAY.get(res.code, "材料讀不懂")]
        out += [SPLIT_STEP] if res.code in _SEGMENT else []
        if res.short:
            rid, miss, total = res.short
            which = "、".join(str(k) for k in miss[:LIST_MAX]) + ("…" if len(miss) > LIST_MAX else "")
            out.append(f"材料切成 {total} 包,第 {which} 包沒有派給算人數的席" + (
                "" if rid.startswith("__") else f":各補派一席,用同一個輪次號 {rid}、同一份 --spec 補記,就不用整份重凍"))
        out += [f"這條分支改到的 {len(res.files)} 支檔都先當成沒人看過"] if res.files else []
    else:
        out = [f"有 {len(res.files)} 支檔最後的樣子沒有審查員看過"]
    names = sorted(res.files)
    out += [f"  - {clean(f)}" + (f"({_FILE_SAY[res.files[f]]})" if res.files[f] in _FILE_SAY else "") for f in names[:LIST_MAX]]
    return out + ([f"  …只列前 {LIST_MAX} 支,共 {len(names)} 支"] if len(names) > LIST_MAX else [])


def freeze_from(tree, res):
    """補看要從哪一版接;要重凍整份、或看過之後沒有印得出來的改動(沒有新提交、只多了紀錄或主線)就回 None:照抄會被「沒有改動要看」擋。"""
    seen = oldest_seen(res) if res is not None and res.state in ("seen", "unseen") else None
    if seen and res.state == "seen":
        try:
            freeze(tree, seen)
        except Refuse:
            return None
        except Stop:      # 只是要印的指令算不出來,不影響判定
            pass
    return seen


def freeze_cmd(res, frm, out, repo):
    """補看要用的凍結指令(在哪個資料夾照抄都走得通)。frm:freeze_from 的結果;out、repo 是已經加過引號的;res 是 None 代表判定跑不起來。"""
    start = "" if res is None or frm else res.start
    return f"lumos code-loop freeze --out {out} --repo {repo}" + (f" --from {frm}" if frm else f" --base {start}" if start else "")


# ── 過渡 ──

def grace(since, now, starts, days):
    """生效日前開始、而且還在過渡期內(還要確認沒有一輪用過新材料,見 Judge.no_header)。時間都是秒;starts 裡有 None(讀不動)就當新的。"""
    return bool(starts) and None not in starts and min(starts) < since <= now < since + days * 86400


# ── 補看的統計 ──

def tally(loops):
    """loops:[(這個迴圈的輪次清單 [{"major", "tokens": [每席 int 或 None], "counts"}], 有沒有記過人裁)]。第二輪起每輪都算:
    前一輪有重大的叫複看,其餘叫補看。counts=False 的(生效日前的輪)不算,只拿來當「前一輪」。→ {"補看": …, "複看": …}"""
    out = {k: {"rounds": 0, "major": 0, "tokens": [], "unfilled": 0, "human": 0} for k in ("補看", "複看")}
    for rounds, human in loops:
        kinds = set()
        for prev, cur in itertools.pairwise(rounds):
            if not cur["counts"]:
                continue
            kind = "複看" if prev["major"] else "補看"
            o = out[kind]
            o["rounds"] += 1
            o["major"] += cur["major"]
            if cur["tokens"] and None not in cur["tokens"]:
                o["tokens"].append(sum(cur["tokens"]))
            else:
                o["unfilled"] += 1
            kinds.add(kind)
        for kind in kinds if human else ():
            out[kind]["human"] += 1
    return out
