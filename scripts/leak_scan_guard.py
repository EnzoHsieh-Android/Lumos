#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""秘密掃描的把關:窄規則(不把 lumos 自己的事件編號當金鑰)、探針(證明工具這次真的有在抓)、
打開壓縮檔、重做合併、一次性倉庫與分批。

這支在敏感路徑清單裡:改它就判高風險。放寬放行面、拿掉探針都得動到這裡(Projects/Lumos自己打開秘密掃描_計劃)。
不匯入主程式,也不自己開程序(要叫 git 時用主程式給的那支);主程式核對內容指紋後才載入。"""
import collections
import contextlib
import errno
import io
import os

# 放行的編號前綴。要跟主程式產生編號的那張表(_EVENT_ID_PREFIXES)完全相同,有測試比對;加一個前綴就是把掃描調鬆
ID_PREFIXES = ("CANARY", "SPEC", "ESC", "EXP", "FR", "DACK", "FCHK", "CHOICE")
NAME_MAX = 5000         # 一次最多問幾個檔名會不會被工具略過(2026-12-26 實測 5,000 個 0.8 秒)
PROBE_RULE = "github-pat"
ID_RULE = "generic-api-key"
# 探針的假金鑰。固定值、拆開寫:隨機的值工具會漏抓約三成,會把正常推送說成工具壞了;合在一起寫這支檔自己就會被掃到。
# 每個值都用真的 gitleaks 8.30.1 驗過(t_secret_scan_probe_values_real_tool)
_FAKE = ("gh", "p_", "R7kQ2mZx9LbT4vNc8WdY", "6sHj3PfG5aUe1KqB")
_NEAR = ("62a2e973a", "55043ac92", "d2c794e63", "0ce4f8c1a", "8908d02ce")      # 前綴對、多一個字:一定要照報
_OWN = "53d9c263"                                                              # 正常編號:沒有窄規則時會報,有就不報
_MAGIC = ((0, b"\x1f\x8b", "gz"), (0, b"PK\x03\x04", "zip"), (0, b"PK\x05\x06", "zip"), (0, b"\xfd7zXZ\x00", "xz"), (257, b"ustar", "tar"))
HEAD_LEN = 262          # 認得出上面每一種要讀的開頭長度
# 打開一支壓縮檔的上限,每一支各自算,巢狀的中間層也算進最外面那一支(所以 tar.gz 裡的內容實際上約能到一半)
ARC_BYTES = 64 << 20
ARC_LINES = 8_000_000
ARC_ITEMS = 10_000
ARC_DEPTH = 3           # 最多連開幾次;tar.gz 算兩次
_TAR_MAX = 2 * ARC_BYTES        # tar 本身比這大就一定超過上限,不必開
# 標準庫把標頭整份讀進記憶體、自己不設限,而且一個位元組會變成好幾十個。所以數「讀一次標頭總共拿走多少」,不逐種寫法各訂一條:
# 大標頭、一長串小標頭、稀疏檔的對照表都從這裡過(Go 的標準庫把延伸標頭與稀疏檔對照表都限在 1 MiB)
_TAR_HEAD = 1 << 20     # tar 每個項目;整包共用的欄位會留到最後一個項目,加起來也用這個上限
# 讀完還會留著的(zip 的目錄、每個檔在回報裡的名字),一支壓縮檔連同裡面各層合計:一萬個項目、每個約 800 位元組。
# 每個項目、每一層各給一份額度的話,64 KB 的檔就能累積出好幾百 MB
_KEPT_MAX = 8 << 20
_TAR_CHAIN = 10         # tar 一個項目前面最多幾個延伸標頭:標準庫每一個都把共用欄位整份複製一次
_TAR_KEYS = 1000        # tar 整包共用的延伸欄位最多幾個:標準庫替每個檔各複製一份
NAME_SHOW = 1000        # 壓縮檔裡的檔名最長印幾個字(它不受檔案系統限制,可以有幾萬字)
# 第二次掃描每一批的上限:工具有記憶體上限,撞到會判沒掃、又沒有放行的出路(2026-12-26 實測一批到這個量約 460 到 680 MB)
BATCH_BYTES = 64 << 20
BATCH_LINES = 8_000_000
BATCH_COMMITS = 500
FILE_COST = 1024        # 分批時每個檔另外算幾個位元組:小檔很多時,留著對照用的資料比內容還大
PATH_MAX = 800          # 寫進一次性倉庫的路徑最長幾個位元組
_PIECE = 16 * 1024      # 一次餵給 gz 解壓器的量:最壞放大約一千倍,一塊最多 16 MiB


class ProbeFailed(Exception):
    """探針證明不了工具有在抓。old_tool=工具認不得窄規則(太舊)。"""

    def __init__(self, why, old_tool=False):
        super().__init__(why)
        self.old_tool = old_tool


class Unscannable(Exception):
    """這支壓縮檔證明不了整支看完。訊息是給人看的原因,不含檔案內容。"""


class OutOfTime(Exception):
    """時間到了。刻意不用 TimeoutError:它是 OSError 的一種,會被解壓函式當成「檔壞了」吞掉。"""


class GitTooOld(Exception):
    """這台的 git 不會重做合併(要 2.38 以上)。"""


class Unmatched(Exception):
    """工具報的檔名不是這一批裡的任何一個。"""


class BoxWriteFailed(Exception):
    """git 沒把內容收進一次性倉庫。"""


class MissingObjects(Exception):
    """重做合併要的物件本機沒有(只抓部分物件的倉庫)。參數:缺的其中一個物件編號,看不出來是空字串。"""


# 解開後的一個檔:name=「壓縮檔!裡面的檔」;rel=它在最裡面那一層的路徑(只留後面 PATH_MAX 個字,之後也只用得到這些);內容在暫存檔的 off 起 size 個位元組;
# blind:工具看不懂的編碼("utf16"、"nul" 或空字串)
Item = collections.namedtuple("Item", "name rel off size lines blind")


def rules_text():
    """交給工具的規則檔:沿用內建規則,只替通用金鑰那一條疊加一個放行條件。比的是工具「整段比對到的字」,不是整行、不看路徑。"""
    ids = "|".join(ID_PREFIXES)
    return ('title = "lumos"\n[extend]\nuseDefault = true\n[[rules]]\nid = "' + ID_RULE + '"\n[[rules.allowlists]]\n'
            'description = "lumos event ids"\ncondition = "AND"\nregexTarget = "match"\n'
            "regexes = ['''^token\"[ \\t]*:[ \\t]*\"(?:" + ids + ")-[0-9a-f]{8}\"$''']\n")


def is_archive(head):
    """開頭是 gz、zip、xz 還是 tar(不看副檔名)→ 種類的名字;都不是回 None。要不要打開、怎麼打開都問這一支。"""
    return next((kind for at, m, kind in _MAGIC if head[at:at + len(m)] == m), None)


class _Source:
    """正在打開的那支壓縮檔。交給標準庫讀標頭之前先給額度(head),用完就是掃不了;讀內容時不限(內容由 _Opener._count 數)。"""

    def __init__(self, fh, opener):
        self.seek, self.tell, self.seekable, self._fh, self._opener = fh.seek, fh.tell, fh.seekable, fh, opener
        self.head(None)

    def head(self, most):
        self.left, self.chain = most, 0

    def read(self, n=-1):
        if self.left is not None and not 0 <= n <= self.left:
            n = self.left + 1
        try:
            got = self._fh.read(n)
        except OSError as e:
            self._opener.host = e
            raise
        if self.left is not None:
            self.left -= len(got)
            self.chain += len(got) == 512 and got[156:157] in (b"x", b"g", b"X")
            if self.left < 0 or self.chain > _TAR_CHAIN:
                raise Unscannable("標頭太大或太多(延伸標頭、目錄或稀疏檔的對照表)")
        return got


class _Opener:
    """打開一支壓縮檔(含裡面的壓縮檔),內容依序接在 spool 後面。三種上限在寫進去之前就算,到了就停。"""

    def __init__(self, spool, late, xz):
        self.spool, self.late, self.xz = spool, late, xz
        self.size = self.lines = self.entries = self.kept = 0
        self.items, self.host = [], None       # host:讀來源、寫暫存時系統丟的例外(xz 那支會把它吞掉,所以記下來)

    def _count(self, size, lines):
        self.size += size
        self.lines += lines
        if self.size > ARC_BYTES:
            raise Unscannable(f"解開後超過 {ARC_BYTES / (1 << 20):g} MiB")
        if self.lines > ARC_LINES:
            raise Unscannable(f"解開後超過 {ARC_LINES:,} 行")

    def _keep(self, n):
        self.kept += n
        if self.kept > _KEPT_MAX:
            raise Unscannable(f"目錄與檔名加起來超過 {_KEPT_MAX >> 20} MiB")

    def _entry(self):
        self.entries += 1
        if self.entries > ARC_ITEMS:
            raise Unscannable(f"裡面超過 {ARC_ITEMS:,} 個項目")
        if self.late():
            raise OutOfTime

    def _store(self, name, label, rel, depth, feed, text=False):
        """feed(sink) 把一個項目的內容逐塊交出來。內容又是壓縮檔 → 用 label 接著打開,不留中間那一份;不是 → 記成 name。
        text:lumos 自己把標頭或註解合成的文字,一律不當壓縮檔(路徑剛好在第 257 個字寫 ustar 就會被認成 tar)。"""
        off, last, nul, before = self.spool.seek(0, os.SEEK_END), b"\n", False, self.lines

        def sink(piece):
            nonlocal last, nul
            if self.late():
                raise OutOfTime
            if piece:
                self._count(len(piece), piece.count(b"\n"))
                try:
                    self.spool.write(piece)
                except OSError as e:
                    self.host = e
                    raise
                last, nul = piece[-1:], nul or b"\0" in piece

        if "\0" in rel:                             # 看原本的路徑:name 裡太長的那一段已經截短過
            raise Unscannable("裡面有壞掉的檔名")
        feed(sink)
        if last != b"\n":
            self._count(0, 1)                      # 最後一行沒有換行也是一行
        size = self.spool.tell() - off
        self.spool.seek(off)
        head = self.spool.read(HEAD_LEN)
        if text or not is_archive(head):
            blind = "utf16" if head[:2] in (b"\xff\xfe", b"\xfe\xff") else "nul" if nul else ""
            self._keep(len(name))
            self.items.append(Item(name, rel[-PATH_MAX:], off, size, self.lines - before, blind))
            return
        self.spool.seek(off)
        body = io.BytesIO(self.spool.read(size))      # 各層合計受 ARC_BYTES 限制
        self.spool.seek(off)
        self.spool.truncate()
        self.open(body, label, rel.rsplit("/", 1)[-1], depth + 1)

    def open(self, fh, label, base, depth):
        """label=這支壓縮檔在回報裡的名字;base=它自己的檔名(gz、xz 裡面那個檔沒有可靠的名字,拿它去掉副檔名)。"""
        if depth > ARC_DEPTH:
            raise Unscannable("連開三次之後裡面還有壓縮檔")
        fh = _Source(fh, self)
        kind = is_archive(fh.read(HEAD_LEN))
        fh.seek(0)
        if kind == "zip":
            self._zip(fh, label, depth)
        elif kind == "tar":
            self._tar(fh, label, depth)
        else:
            self._entry()
            self._store(f"{label}!{_shown(_bare(base))}", label, _bare(base), depth, lambda sink: self._stream(fh, kind, sink))

    def _stream(self, fh, kind, sink):
        if kind == "gz":
            _gunzip(fh, sink)
        elif not self.xz(fh, sink):
            raise Unscannable("xz 解不開(截斷、壞掉、後面接了別的東西,或解壓要的記憶體太大)")

    def _inner(self, label, name, depth, feed):
        full = f"{label}!{_shown(name)}"
        self._store(full, full, name, depth, feed)

    def _zip(self, fh, label, depth):
        """目錄用標準庫讀;檔案本身自己從頭走到尾,每一段都要說得出是什麼(標準庫只照目錄跳著看,夾在縫裡的、壓縮資料用完之後多的都不出聲)。"""
        import zipfile
        fh.head(_KEPT_MAX - self.kept)
        with zipfile.ZipFile(fh) as z:
            fh.head(None)
            start, listed, texts = z.start_dir, sorted(z.infolist(), key=lambda i: i.header_offset), [z.comment]
            self._keep(fh.seek(0, os.SEEK_END) - start)      # 只算目錄:標準庫找結尾記號時多讀的檔尾,讀完就丟
        if (listed[0].header_offset if listed else start) != 0:
            raise Unscannable("zip 的第一個檔前面接了別的內容")
        _zip_tail(fh, start + sum(46 + len(_zip_name(i)) + len(i.extra) + len(i.comment) for i in listed), len(texts[0]))
        fh.seek(max(start - len(_APK_SIG), 0))
        if fh.read(len(_APK_SIG)) == _APK_SIG:
            raise Unscannable("這是簽過章的 Android 安裝檔,簽章區證明不了沒藏東西")
        for i, after in zip(listed, [*(i.header_offset for i in listed[1:]), start]):
            self._entry()
            texts += (i.comment, *_zip_extra(i.extra, (i.file_size, i.compress_size, i.header_offset)))
            more = _zip_head(fh, i, after)
            self._keep(sum(map(len, more)))
            texts += more
            body = fh.tell()
            _zip_after(fh, i, after)
            fh.seek(body)
            feed = lambda sink, i=i: _inflate(fh, i, sink)      # noqa: E731
            if i.is_dir() and not i.file_size:
                feed(lambda piece: None)
            else:
                self._inner(label, i.filename, depth, feed)
        texts = [t for t in texts if t]
        if any(t.translate(None, _NOT_TEXT) != t for t in texts):
            raise Unscannable("zip 的註解裡有不是文字的東西")
        if texts:
            self._store(f"{label}!(zip 註解)", label, "zip-comment", depth, lambda sink: [sink(t + b"\n") for t in texts], text=True)

    def _tar(self, fh, label, depth):
        import tarfile
        end = fh.seek(0, os.SEEK_END)
        if end > _TAR_MAX:
            raise Unscannable(f"解開後超過 {ARC_BYTES / (1 << 20):g} MiB")
        fh.seek(0)
        fh.head(_TAR_HEAD)
        notes, at = [], 0
        with tarfile.open(fileobj=fh, mode="r:") as t:
            for m in t:
                fh.head(None)
                self._entry()
                notes += _tar_step(fh, m, at, t.offset)
                at = t.offset
                t.members = []                     # 標準庫會把每個項目都留著(各帶一份共用欄位),不清就跟「項目數 × 欄位數」一起長
                if len(t.pax_headers) > _TAR_KEYS:
                    raise Unscannable(f"tar 整包共用的延伸標頭超過 {_TAR_KEYS:,} 個欄位")
                if sum(len(k) + len(v) for k, v in t.pax_headers.items()) > _TAR_HEAD:
                    raise Unscannable(f"tar 整包共用的延伸標頭加起來超過 {_TAR_HEAD >> 20} MiB")
                if m.issym() or m.islnk():         # 不跟過去,把它指到的路徑當內容看
                    target = m.linkname.encode("utf-8", "surrogateescape")
                    self._inner(label, m.name, depth, lambda sink, target=target: sink(target))
                elif not m.isdir():
                    self._inner(label, m.name, depth, lambda sink, m=m: _pump(t.extractfile(m), sink))
                fh.head(_TAR_HEAD)
            stop = t.offset                        # 標準庫碰到中間壞掉的標頭會安靜停下,所以自己核對停的地方到檔尾全是空白
        if end - stop < tarfile.BLOCKSIZE:
            raise Unscannable("tar 沒有結尾記號(可能截斷)")
        fh.head(None)
        fh.seek(stop)
        if not _all_zero(fh):
            raise Unscannable("tar 中間壞掉,或結尾後面還有別的內容")
        if notes:
            self._store(f"{label}!(tar 標頭)", label, "tar-headers", depth, lambda sink: _tar_text(fh, notes, sink), text=True)


# zip 附加欄位認得的種類 → 內容最長幾個位元組(大小與時間、擁有者、jar 記號);內容是文字或補白的另外判。沒列到的說不出是什麼,算掃不了
_ZIP_EXTRA = {0x000A: 32, 0x5455: 13, 0x5855: 12, 0x7855: 8, 0x7875: 24, 0xCAFE: 0}
_ZIP_TEXT = (0x6375, 0x7075)            # 註解、檔名的 UTF-8 寫法:前面 5 個位元組是版本與檢查碼
_ZIP_PAD = {0xD935: 2, 0xA220: 4}       # Android 對齊、Office 預留空間:開頭幾個位元組是設定,其餘要全是零
_APK_SIG = b"APK Sig Block 42"
_NOT_TEXT = bytes(c for c in range(32) if c not in b"\t\n\r")
_ODD_EXTRA = "zip 的附加欄位認不得,說不出裡面是什麼"


def _zip_name(i):
    return i.orig_filename.encode("utf-8" if i.flag_bits & 0x800 else "cp437")


def _zip_tail(fh, at, note):
    """目錄用完的地方到檔尾:只准有大檔格式的結尾(固定 76 個位元組)、結尾紀錄、它自己宣告長度的註解。"""
    fh.seek(at)
    tail = fh.read(76 + 22 + 0xFFFF + 1)
    if tail[:4] == b"PK\6\6":
        tail = tail[76:]
    if tail[:4] != b"PK\5\6" or not int.from_bytes(tail[20:22], "little") == note == len(tail) - 22:
        raise Unscannable("zip 的目錄後面或結尾後面還有別的內容")


def _zip_extra(raw, sizes):
    """一份附加欄位 → 裡面的文字。sizes:大檔格式的欄位裡可以出現的數字。"""
    texts, seen, at = [], set(), 0
    while raw[at:at + 4].strip(b"\0"):
        tag, n = int.from_bytes(raw[at:at + 2], "little"), int.from_bytes(raw[at + 2:at + 4], "little")
        body, at = raw[at + 4:at + 4 + n], at + 4 + n
        if tag == 1:
            fine = n <= 28 and not body[n // 8 * 8:].strip(b"\0") and all(int.from_bytes(body[k:k + 8], "little") in sizes for k in range(0, n // 8 * 8, 8))
        elif tag in _ZIP_TEXT:
            fine = n >= 5
            texts.append(body[5:])
        elif tag in _ZIP_PAD:
            fine = not body[_ZIP_PAD[tag]:].strip(b"\0")
        else:
            fine = n <= _ZIP_EXTRA.get(tag, -1)
        if at > len(raw) or tag in seen or not fine:
            raise Unscannable(_ODD_EXTRA)
        seen.add(tag)
    if raw[at:].strip(b"\0"):               # 剩下的是對齊用的零
        raise Unscannable(_ODD_EXTRA)
    return texts


def _zip_head(fh, i, after):
    """一個檔自己的開頭資料要跟目錄對得上 → 它的附加欄位裡目錄沒有的文字。讀完停在內容的開頭。"""
    import struct
    fh.seek(i.header_offset)
    sig, _need, flags, method, _time, _date, crc, packed, size, n_name, n_extra = struct.unpack("<4s5H3L2H", fh.read(30))
    if (flags | i.flag_bits) & 1:
        raise Unscannable("裡面有加密的項目")
    if i.compress_type not in (0, 8) or (flags | i.flag_bits) & 0x2060:      # 修補檔、強式加密、遮住的檔頭
        raise Unscannable("用了不認得的壓縮法")
    name, extra = fh.read(n_name), fh.read(n_extra)
    if sig != b"PK\3\4" or name != _zip_name(i) or b"\0" in name:
        raise Unscannable("zip 裡有檔的開頭資料跟目錄對不上,或檔名是壞的(檔名)")
    if method != i.compress_type:
        raise Unscannable("zip 裡有檔的開頭資料跟目錄對不上(壓縮方式)")
    # 這三欄是零=這裡沒寫(寫在內容後面,或像 Android 的 apksigner.jar 直接留空);真正的值照目錄,_inflate 會核對。0xFFFFFFFF=寫在附加欄位
    if crc not in (i.CRC, 0):
        raise Unscannable("zip 裡有檔的開頭資料跟目錄對不上(檢查碼)")
    if packed not in (i.compress_size, 0, 0xFFFFFFFF) or size not in (i.file_size, 0, 0xFFFFFFFF):
        raise Unscannable("zip 裡有檔的開頭資料跟目錄對不上(大小)")
    if fh.tell() + i.compress_size > after:
        raise Unscannable("zip 裡的檔互相重疊")
    return [t for t in _zip_extra(extra, (i.file_size, i.compress_size, 0)) if t not in i.extra]


def _zip_after(fh, i, after):
    """一個檔的內容用完到下一段的開頭,只准什麼都沒有,或那個檔自己的檢查碼與大小(四種合法寫法)。呼叫時停在內容的開頭。"""
    import struct
    gap = after - fh.seek(i.compress_size, os.SEEK_CUR)
    forms = [sig + struct.pack(form, i.CRC, i.compress_size, i.file_size) for sig in (b"PK\7\x08", b"") for form in ("<3L", "<LQQ") if form == "<LQQ" or max(i.compress_size, i.file_size) <= 0xFFFFFFFF]
    if gap and (gap > 24 or fh.read(gap) not in forms):
        raise Unscannable("zip 的檔與檔之間,或最後一個檔到目錄之間,有目錄沒列到的內容")


def _inflate(fh, i, sink):
    """把 zip 裡一個檔的內容交出來;壓縮資料要剛好用完、長度與檢查碼要跟目錄一樣(標準庫到宣告的長度就停,後面還有也不講)。"""
    import zlib
    d, left, size, crc = zlib.decompressobj(-15) if i.compress_type else None, i.compress_size, 0, 0
    while left and not (d and d.eof):
        piece = fh.read(min(_PIECE, left))
        if not piece:
            raise Unscannable("zip 截斷")
        left -= len(piece)
        piece = d.decompress(piece) if d else piece
        size, crc = size + len(piece), zlib.crc32(piece, crc)
        sink(piece)
        if size > i.file_size:
            break
    if left or size != i.file_size or crc != i.CRC or (d and i.compress_size and (not d.eof or d.unused_data)):
        raise Unscannable("zip 裡有檔的內容跟宣告的長度或檢查碼對不上,或壓縮資料後面還有別的內容")


# tar 只認得這幾種區塊,其他一律掃不了:量過 57 支正常的 tar(2026-12-28)只用到這些。b"\0" 是一般檔的舊寫法
_TAR_NOTES = (b"x", b"g", b"L", b"K")                 # 延伸標頭(單一檔、整包共用)、長檔名、長連結名:內容當文字看
_TAR_KINDS = (b"0", b"\0", b"5", b"2", b"1")          # 一般檔、資料夾、符號連結、硬連結


def _tar_step(fh, m, at, after):
    """走過一個項目的每一個 512 區塊:at(上一個項目的結尾)到 after(下一個項目的開頭)→ 延伸標頭內容的位置 [(開頭, 長度)]。
    從上一個項目的結尾走起,不靠標準庫給的起點:整包共用的標頭不算在那裡面。"""
    import tarfile
    notes = []
    while True:
        fh.seek(at)
        head = fh.read(tarfile.BLOCKSIZE)
        at += tarfile.BLOCKSIZE
        kind = head[156:157]
        if kind not in _TAR_NOTES:
            break
        notes.append((at, tarfile.nti(head[124:136])))
        at = _tar_pad(fh, at, notes[-1][1])
    if m.issparse() or kind == b"S":
        raise Unscannable("tar 裡有稀疏檔(只存有內容的部分,另帶一張對照表),證明不了沒藏東西")
    if kind not in _TAR_KINDS:
        raise Unscannable("tar 裡有認不得的項目種類")
    if at != m.offset_data or after != _tar_pad(fh, at, m.size if m.isreg() else 0):
        raise Unscannable("tar 裡有項目的長度前後對不上")
    return notes


def _tar_pad(fh, at, size):
    """內容(at 起 size 個位元組)後面補到整塊的那一段要全是零 → 下一塊的開頭。"""
    end = at + size
    fh.seek(end)
    pad = -end % 512
    if size < 0 or fh.read(pad).strip(b"\0"):
        raise Unscannable("tar 的內容後面補齊用的那一段不是空白")
    return end + pad


def _tar_text(fh, notes, sink):
    """延伸標頭的內容逐份交出去。空位元組換成換行:macOS 的檔案屬性裡很常見,留著會被當成看不懂的檔。"""
    for at, size in notes:
        fh.seek(at)
        sink(fh.read(size).replace(b"\0", b"\n") + b"\n")


def _shown(name):
    """回報用的檔名:太長的留頭尾、中間換成整個名字的短雜湊(兩支不同的檔不會變成同一個名字、同一個指紋)。"""
    if len(name) <= NAME_SHOW:
        return name
    import hashlib
    return f"{name[:NAME_SHOW // 2]}…{hashlib.sha256(name.encode('utf-8', 'surrogateescape')).hexdigest()[:16]}…{name[-NAME_SHOW // 4:]}"


def _bare(name):
    """gz、xz 的檔名去掉副檔名;tgz、txz 換成 tar;其他照原名。"""
    low = name.lower()
    for ext, new in ((".gz", ""), (".xz", ""), (".tgz", ".tar"), (".txz", ".tar")):
        if low.endswith(ext) and len(name) > len(ext):
            return name[:-len(ext)] + new
    return name


def _pump(src, sink):
    """內容比宣告的短時,兩種標準庫的讀檔物件自己會丟例外(unpack 接成掃不了)。"""
    while piece := src.read(1 << 20):
        sink(piece)


def _all_zero(fh, rest=b""):
    while not rest.strip(b"\0"):
        rest = fh.read(1 << 20)
        if not rest:
            return True
    return False


def _gunzip(fh, sink):
    """接在一起的多段照順序解完,後面只准補零。"""
    import zlib
    rest = b""
    while True:
        d = zlib.decompressobj(wbits=31)
        while not d.eof:
            rest = rest or fh.read(_PIECE)
            if not rest:
                raise Unscannable("gz 截斷")
            piece, rest = d.decompress(rest), b""
            sink(piece)
        rest = d.unused_data
        if len(rest) < 2:
            rest += fh.read(_PIECE)
        if not rest.startswith(b"\x1f\x8b"):
            break
    if not _all_zero(fh, rest):
        raise Unscannable("gz 結尾後面還有別的內容")


def unpack(fh, name, spool, late, xz):
    """把一支壓縮檔整支打開 → [Item],內容接在 spool(可讀寫的二進位檔)後面。證明不了整支看完 → Unscannable;時間到 → OutOfTime。
    fh:壓縮檔本身(可倒帶);xz(fh, sink):主程式那支限量的 xz 解壓,讀不完整回 False。
    ★解的時候冒出的例外都算掃不了★:標準庫碰到壞檔丟的種類沒有定數,漏接一種就變成內部錯誤、又沒有放行的出路。
    ★只有這台機器自己出事(記憶體不夠;系統回報的讀寫失敗,例如磁碟滿)原樣往外丟★:講成檔案壞掉的話會給出放行指令,照做之後那支檔再也不會被打開看。
    EINVAL 是照檔案裡寫的位置倒帶到開頭之前,算檔案壞掉。"""
    start = spool.seek(0, os.SEEK_END)
    o = _Opener(spool, late, xz)
    try:
        o.open(fh, name, name.rsplit("/", 1)[-1], 1)
        return o.items
    except Exception as e:      # 見上面那段;原文可能帶檔案內容,只講種類
        if o.host is not None:
            raise o.host from None
        if isinstance(e, MemoryError) or (isinstance(e, OSError) and e.errno not in (None, errno.EINVAL)):
            raise
        spool.seek(start)
        spool.truncate()
        if isinstance(e, (Unscannable, OutOfTime)):
            raise
        raise Unscannable(f"解不開,檔案可能截斷或壞掉({type(e).__name__})") from None


def _id_line(tail):
    return '{"kind": "probe", "token": "CANARY-' + tail + '"}\n'


def _probes():
    """每一批都放的探針 → [(路徑, 種類, 內容)]。放在 z 底下:排在這一批其他內容後面,工具讀到一半停下來時會少掉它。"""
    yield "z/control/a.txt", "control", "".join(_FAKE) + "\n"
    yield "z/own/a.txt", "own", _id_line(_OWN)
    for i, tail in enumerate(_NEAR):
        yield f"z/near{i}/a.txt", "near", _id_line(tail)


def _judge(seen):
    """seen:{種類: 工具在那種探針上報的規則}。對照或貼邊沒抓到、正常編號被報出來 → ProbeFailed。"""
    if PROBE_RULE not in seen.get("control", ()):
        raise ProbeFailed("交給工具的假金鑰它沒有報出來")
    if ID_RULE not in seen.get("near", ()):
        raise ProbeFailed("長得像編號、但多一個字的假金鑰它沒有報出來(工具壞了,或放行規則寫太寬)")
    if ID_RULE in seen.get("own", ()):
        raise ProbeFailed("它把正常的 lumos 編號報成金鑰,認不得這道閘的放行規則", old_tool=True)


def tree_path(path):
    """任何來源的路徑(位元組)→ git 的樹收得下的路徑:空的段與「.」拿掉;「..」與「.git」換成佔位字;太長的留後面那一段(工具照副檔名與檔名判)。"""
    parts = []
    for x in path[-PATH_MAX:].split(b"/"):
        if x not in (b"", b"."):
            parts.append(b"_" if x == b".." or x.lower() == b".git" else x)
    return b"/".join(parts) or b"_"


def _quoted(path):
    for a, b in ((b"\\", b"\\\\"), (b'"', b'\\"'), (b"\n", b"\\n")):
        path = path.replace(a, b)
    return b'"' + path + b'"'


# ── 一次性倉庫 ──────────────────────────────────────────────────────────────

_BOX_CONFIG = """[core]
\trepositoryformatversion = {version}
\tbare = true
\tquotePath = false
\tattributesFile = /dev/null
\tignorecase = false
\tprecomposeunicode = false
\tprotectHFS = false
\tprotectNTFS = false
\tlogAllRefUpdates = false
[gc]
\tauto = 0
"""
_WHO = {f"GIT_{who}_{k}": v for who in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "lumos"), ("EMAIL", "lumos"), ("DATE", "@0 +0000"))}


def make_box(root, objects, shallow, sha256):
    """開一個空的裸倉庫:物件從 objects(原倉庫的物件資料夾清單)唯讀借用,寫只寫在自己這邊。自己寫檔、不叫 git init:那會套使用者的範本與設定。
    protectHFS、protectNTFS 關掉是因為路徑由 tree_path 整理過、從不取出到檔案系統。"""
    for d in ("objects/info", "objects/pack", "refs/heads", "info"):
        os.makedirs(os.path.join(root, d))
    conf = _BOX_CONFIG.format(version=1 if sha256 else 0) + ("[extensions]\n\tobjectformat = sha256\n" if sha256 else "")
    for rel, body in (("HEAD", b"ref: refs/heads/none\n"), ("config", conf.encode()),
                      ("objects/info/alternates", b"".join(_quoted(os.fsencode(o)) + b"\n" for o in objects))):
        with open(os.path.join(root, rel), "wb") as fh:
            fh.write(body)
    if os.path.exists(shallow):
        with open(shallow, "rb") as src, open(os.path.join(root, "shallow"), "wb") as fh:
            fh.write(src.read())


def box_env(root, home, environ):
    """對一次性倉庫下指令用的環境 → (要加的, 要拿掉的名字)。使用者的 GIT_ 變數全部拿掉、家目錄換成空的:設定、屬性檔、掛鉤、合併程式都進不來。
    ★只當參數傳給那幾個程序,不可以寫進 lumos 自己的環境★:之後跑的使用者測試與掛鉤會跟著變。"""
    add = {"GIT_DIR": root, "HOME": home, "XDG_CONFIG_HOME": home, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_SYSTEM": os.devnull,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ATTR_NOSYSTEM": "1", **_WHO}
    return add, [k for k in environ if k.startswith("GIT_") and k not in add and k != "GIT_EXEC_PATH"]


def _redo(git, parents):
    """git 自己會把這幾個來源合成什麼樣子 → 樹的編號;做不出來回 None。三個以上依序一個一個合進去,跟 git 自己的做法相同。"""
    head, tree = parents[0], None
    for i, p in enumerate(parents[1:]):
        rc, out = git(["merge-tree", "--write-tree", "--allow-unrelated-histories", "--no-messages", "--name-only", head, p])
        if rc == 129:
            raise GitTooOld
        if rc not in (0, 1):            # 1 是有衝突,正常結果
            return None
        tree = out.split(b"\n", 1)[0].decode("ascii")
        if i + 2 < len(parents):
            rc, out = git(["commit-tree", tree, "-p", head, "-p", p, "-m", "x"])
            if rc != 0:
                return None
            head = out.decode("ascii").strip()
    return tree


def _need_objects(git, shas):
    rc, out = git(["rev-list", "--objects", "--missing=print", "--no-walk", "--stdin"], "".join(s + "\n" for s in shas).encode())
    gone = [ln[1:].decode("ascii", "replace").strip() for ln in out.split(b"\n") if ln.startswith(b"?")]
    if rc != 0 or gone:
        raise MissingObjects(gone[0] if gone else "")


def redo_merges(git, merges, partial, late, marks):
    """merges:[(合併提交, [來源…])] → {替身提交: 合併提交}。替身是「git 自己會合出來的樣子」上面疊「真正的合併結果」,它的新增行就是手寫的內容;
    兩邊一樣的(沒有手寫內容)不做。git(args, 輸入) → (離開碼, 輸出);partial:這是只抓部分物件的倉庫;marks:git 寫編號對照用的檔。"""
    if not merges:
        return {}
    if partial:
        _need_objects(git, [s for m, ps in merges for s in (m, *ps)])
    want = "".join(f"{s}^{{tree}}\n" for m, ps in merges for s in (m, ps[0])).encode()
    rc, out = git(["cat-file", "--batch-check=%(objectname)"], want)
    trees = out.decode("ascii", "replace").split("\n")
    if rc != 0 or len(trees) != 2 * len(merges) + 1 or any(" " in t for t in trees):
        raise MissingObjects
    todo, imp = [], [b"feature done\n"]
    for i, (m, ps) in enumerate(merges):
        if late():
            raise OutOfTime
        real, base = trees[2 * i], _redo(git, ps)
        if base is None:                        # 重做不了:拿第一個來源當底,只會多看、不會少看
            _need_objects(git, (m, *ps))
            base = trees[2 * i + 1]
        if base != real:
            todo.append(m)              # 提交說明放合併的編號:兩筆合併的內容剛好一樣時,替身也不會是同一筆
            for tree in (base, real):
                imp.append(f'commit refs/m/{len(todo)}\nmark :{len(todo)}\ncommitter lumos <lumos> 0 +0000\ndata {len(m)}\n{m}\n'
                           f'deleteall\nM 040000 {tree} ""\n\n'.encode())
    return dict(zip(_import(git, b"".join(imp) + b"done\n", marks, len(todo)), todo)) if todo else {}


def _import(git, data, marks, n):
    """跑一次 fast-import → 第 1 到 n 個記號各自的提交編號。data:位元組,或已經寫好的檔的路徑。"""
    rc, _out = git(["fast-import", "--quiet", "--done", f"--export-marks={marks}"], data)
    if rc != 0:
        raise BoxWriteFailed(f"git fast-import 失敗({rc})")
    with open(marks, encoding="ascii") as fh:
        got = dict(ln.split() for ln in fh)
    return [got[f":{i}"] for i in range(1, n + 1)]


class Batches:
    """第二次掃描:把要看的內容分批做成提交、叫工具、對回來。每一批一個裝檔案的提交,加上既有的替身提交;每批都有探針。
    scan(提交清單) → 命中清單(每筆至少有 commit、file、rule);它自己核對工具說的筆數,少了就丟例外。
    found(what, hits, body):一個檔有命中時叫;body() 逐塊給那個檔的內容。沒有對應檔案的命中(替身提交裡的)what 是 None。"""

    def __init__(self, git, tmp, late, scan, found):
        self.git, self.late, self.scan, self.found = git, late, scan, found
        self.path, self.marks = os.path.join(tmp, "batch"), os.path.join(tmp, "marks")
        self.count = 0
        self._start()

    def _start(self):
        self.count += 1
        self.size = self.lines = 0
        self.commits, self.files = [], {}
        self.fh = open(self.path, "w+b")       # 跨好幾次呼叫寫同一支,close 收
        self.fh.write(f"feature done\ncommit refs/b/{self.count}\nmark :1\ncommitter lumos <lumos> 0 +0000\ndata 0\n".encode())

    def _room(self, size, lines, commit=0):
        if self.late():
            raise OutOfTime
        if (self.files or self.commits) and (self.size + size > BATCH_BYTES or self.lines + lines > BATCH_LINES
                                             or len(self.commits) + commit > BATCH_COMMITS):
            self._flush()
            self._start()
        self.size += size
        self.lines += lines

    def commit(self, sha, size, lines):
        self._room(size, lines, 1)
        self.commits.append(sha)

    def file(self, what, path, body, size, lines):
        """body:位元組,或 (檔, 起點)——從那支檔複製 size 個位元組。"""
        self._room(size + FILE_COST + 4 * len(what[1]), lines)      # what[1] 是名字,一個字最多佔 4 個位元組
        top = str(len(self.files))
        self.files[top] = (what, self._put(top.encode() + b"/" + tree_path(path), body, size), size)

    def _put(self, path, body, size):
        self.fh.write(b"M 100644 inline " + _quoted(path) + b"\ndata %d\n" % size)
        at = self.fh.tell()
        if isinstance(body, bytes):
            self.fh.write(body)
        else:
            src, off = body
            src.seek(off)
            while size:
                piece = src.read(min(size, 1 << 20))
                self.fh.write(piece)
                size -= len(piece)
        self.fh.write(b"\n")
        return at

    def _body(self, at, size):
        self.fh.seek(at)
        while size and (piece := self.fh.read(min(size, 1 << 20))):
            size -= len(piece)
            yield piece

    def _flush(self, names=()):
        probes = {}
        for path, kind, body in _probes():
            probes[path.split("/")[1]] = kind
            self._put(path.encode(), body.encode(), len(body))
        fake = ("".join(_FAKE) + "\n").encode()
        for i, (_show, path) in enumerate(names):
            if self.late():
                raise OutOfTime
            self._put(b"z/n%d/" % i + tree_path(path), fake, len(fake))      # 各自一層:只差大小寫的檔名不會互蓋
        self.fh.write(b"\ndone\n")
        self.fh.flush()
        top = _import(self.git, self.path, self.marks, 1)[0]
        seen, by = {}, {}
        for h in self.scan([top, *self.commits]):
            if h["commit"] != top:
                by.setdefault(None, []).append(h)
                continue
            head, _, rest = h["file"].partition("/")      # 只認自己編的那一段:後面的檔名工具寫 JSON 時可能換掉不合法的位元組
            if head == "z":
                key = rest.partition("/")[0]
                seen.setdefault(probes.get(key, key), set()).add(h["rule"])
            elif head in self.files:
                by.setdefault(head, []).append(h)
            else:
                raise Unmatched
        _judge(seen)
        for head, hits in by.items():
            what, at, size = self.files[head] if head is not None else (None, 0, 0)
            self.found(what, hits, lambda at=at, size=size: self._body(at, size))
        self.fh.close()
        return sorted(show for i, (show, _p) in enumerate(names) if PROBE_RULE not in seen.get(f"n{i}", ()))

    def finish(self, names):
        """掃最後一批,順便問 names([(顯示的名字, 路徑位元組)])裡哪些會被工具照檔名略過 → (會被略過的, 太多沒問的支數)。
        檔名放最後一批:壓縮檔裡面有哪些檔,要全部打開之後才知道。"""
        return self._flush(names[:NAME_MAX]), max(0, len(names) - NAME_MAX)

    def close(self):
        """這支檔不要了:關檔時補寫剩下的內容若失敗(磁碟滿),不蓋掉真正的原因。"""
        with contextlib.suppress(OSError):
            self.fh.close()
