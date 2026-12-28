# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_secret_scan_archive:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# 秘密掃描打開壓縮檔(Projects/Lumos自己打開秘密掃描_計劃 範圍 6;家 Systems/secret-scan)。假權杖一律執行當下才組。


def _ssa_open(data, limits=None):
    """把一份壓縮檔的位元組交給模組打開 → {裡面的路徑: 內容};打不開回原因字串。limits:暫時換掉的上限。"""
    import io
    g, m = _ssg_mod(), _load_lumos_inproc()
    for k, v in (limits or {}).items():
        setattr(g, k, v)
    with tempfile.TemporaryFile() as spool:
        spool.write(b"before")
        try:
            items = g.unpack(io.BytesIO(data), "x.bin", spool, lambda: False, m._ss_xz)
        except g.Unscannable as e:
            check("掃不了的不在暫存檔留下半份", spool.seek(0, 2) == 6, str(e))
            return str(e)
        out = {}
        for it in items:
            spool.seek(it.off)
            out.setdefault(it.name, []).append(spool.read(it.size))
        spool.seek(0)
        check("前面已經有的內容沒被蓋掉", spool.read(6) == b"before", "")
        check("中間那一層解完就清掉,暫存檔只留最裡面的檔", spool.seek(0, 2) == 6 + sum(it.size for it in items), str(items)[:200])
    return out


def _ssa_tar(entries, fmt=None):
    """[(名稱, 內容位元組)] 或 (名稱, 內容, {TarInfo 欄位}) → tar 的位元組。"""
    import io
    import tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT if fmt is None else fmt) as t:
        for name, body, *more in entries:
            ti = tarfile.TarInfo(name)
            ti.size = len(body)
            for k, v in (more[0] if more else {}).items():
                setattr(ti, k, v)
            t.addfile(ti, io.BytesIO(body))
    return buf.getvalue()


def _ssa_zip(entries, method=None):
    import io
    import warnings
    import zipfile
    buf = io.BytesIO()
    with warnings.catch_warnings(), zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED if method is None else method) as z:
        warnings.simplefilter("ignore")
        for name, body in entries:
            z.writestr(zipfile.ZipInfo(name), body, z.compression)
    return buf.getvalue()


def _ssa_zip_locked(name=b"a.txt"):
    """有加密記號的 zip(標準庫做不出加密的,直接把兩處旗標改成有加密)。"""
    raw = bytearray(_ssa_zip([(name.decode(), b"hidden\n")]))
    for sig, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        raw[raw.index(sig) + at] |= 1
    return bytes(raw)


def t_secret_scan_archive_opens():
    """[S17][S39][S44] 四種壓縮格式與巢狀都打得開,同名、只差大小寫、連結的目標字串都在;系統工具做的(補零、最高等級)也打得開。
    應抓到的錯:同名項目後面蓋前面;tar 的連結跟過去讀;gz 補零被當成壞檔;多段 gz 只讀第一段。"""
    import gzip
    import io
    import lzma
    import tarfile
    a, b = b"alpha\n", b"beta\n"
    check("gz", _ssa_open(gzip.compress(a)) == {"x.bin!x.bin": [a]}, str(_ssa_open(gzip.compress(a))))
    check("gz 兩段接在一起、後面補零", _ssa_open(gzip.compress(a) + gzip.compress(b) + b"\0" * 700) == {"x.bin!x.bin": [a + b]}, "")
    check("xz、後面補零", _ssa_open(lzma.compress(a) + b"\0" * 512) == {"x.bin!x.bin": [a]}, "")
    m = _load_lumos_inproc()
    for cut in (1, 2, 512):         # 解壓那一側一次讀 64 KiB:串流剛好停在讀取邊界時,補零在下一次讀到
        raw = lzma.compress(a)

        class _Cut(io.BytesIO):
            def read(self, n=-1, raw=raw):
                at = self.tell()
                return super().read(len(raw) - at if at < len(raw) else n)
        got = bytearray()
        check(f"xz 停在讀取邊界、後面補 {cut} 個零", m._ss_xz(_Cut(raw + b"\0" * cut), got.extend) and got == a, "")
        check(f"卷證那條路照舊不收補零({cut})", m._evidence_xz_decompress(_Cut(raw + b"\0" * cut)) is None, "")
    check("最高等級的 xz(字典 64 MiB)", _ssa_open(lzma.compress(a, preset=9)) == {"x.bin!x.bin": [a]}, "")
    check("zip", _ssa_open(_ssa_zip([("d/a", a), ("b", b)])) == {"x.bin!d/a": [a], "x.bin!b": [b]}, "")
    check("zip 裡名字像資料夾卻有內容的項目照看", _ssa_open(_ssa_zip([("d/", a), ("e/", b"")])) == {"x.bin!d/": [a]}, "")
    check("空的 zip", _ssa_open(_ssa_zip([])) == {}, str(_ssa_open(_ssa_zip([]))))
    got = _ssa_open(_ssa_tar([("a.env", a), ("a.env", b), ("A.env", b), ("d", b"", {"type": tarfile.DIRTYPE}),
                              ("ln", b"", {"type": tarfile.SYMTYPE, "linkname": "no/such"}), ("hd", b"", {"type": tarfile.LNKTYPE, "linkname": "a.env"})]))
    check("tar:同名兩個都在、大小寫分開、連結是目標字串、資料夾略過",
          got == {"x.bin!a.env": [a, b], "x.bin!A.env": [b], "x.bin!ln": [b"no/such"], "x.bin!hd": [b"a.env"]}, str(got))
    for fmt in (tarfile.USTAR_FORMAT, tarfile.GNU_FORMAT, tarfile.PAX_FORMAT):
        long = "d/" * 60 + "é.txt"
        got = _ssa_open(_ssa_tar([(long, a)], fmt))
        heads = got.pop("x.bin!(tar 標頭)", [])
        check(f"tar 格式 {fmt}、長路徑", got == {"x.bin!" + long: [a]}, str(got)[:200])
        check(f"tar 格式 {fmt}:路徑寫在另一個標頭裡的,那段字也交出去;寫在自己標頭裡的不多一支", len(heads) == (fmt != tarfile.USTAR_FORMAT) and all(long.encode() in h for h in heads), str(heads)[:200])
    for first in ("PKI/token.txt", "PKGBUILD", "PK"):       # tar 的開頭就是第一個檔的名字
        for fmt in (tarfile.USTAR_FORMAT, tarfile.GNU_FORMAT):
            got = _ssa_open(gzip.compress(_ssa_tar([(first, a)], fmt)))
            check(f"第一個檔叫 {first} 的 tar.gz(格式 {fmt})→ 不會被當成 zip", got == {f"x.bin!{first}": [a]}, str(got)[:200])
    tgz = gzip.compress(_ssa_tar([("in.txt", a)]))
    check("tar.gz 只多一層名字", _ssa_open(tgz) == {"x.bin!in.txt": [a]}, "")
    check("zip 裡的 gz 裡的文字檔", _ssa_open(_ssa_zip([("n.gz", gzip.compress(a))])) == {"x.bin!n.gz!n": [a]}, "")


def t_secret_scan_archive_refuses():
    """[S18] 證明不了整支看完的一律是「掃不了」、講原因,不會變成內部錯誤、也不會當成看完了。
    應抓到的錯:標準庫碰到中間壞掉的 tar 標頭會安靜停下;兩個 zip 接在一起只看後面那個;超過上限照樣解完。"""
    import gzip
    import lzma
    import zipfile
    a = b"alpha\n" * 50
    t2 = _ssa_tar([("a", a), ("b", a)])
    second = t2.index(b"b\0", 512)
    broken = bytearray(t2)
    broken[second + 148:second + 156] = b"9999999\0"            # 第二個項目的標頭檢查碼
    z = _ssa_zip([("a", a)])
    big = _ssa_zip([("a", a * 40)])
    for what, data in (("gz 截斷", gzip.compress(a)[:-9]), ("gz 檢查碼錯", gzip.compress(a)[:-8] + b"\1\2\3\4" + gzip.compress(a)[-4:]),
                       ("gz 後面接明文", gzip.compress(a) + b"TOKEN\n"), ("gz 補零之後又有東西", gzip.compress(a) + b"\0" * 9 + b"x"),
                       ("xz 截斷", lzma.compress(a)[:-20]), ("xz 後面接明文", lzma.compress(a) + b"x\n"), ("xz 接另一支 xz", lzma.compress(a) + lzma.compress(a)),
                       ("tar 切在項目邊界", t2[:second]), ("tar 中間的標頭壞掉", bytes(broken)), ("tar 結尾後面有東西", t2 + b"TOKEN"),
                       ("tar 內容截斷", t2[:second + 512 + 20]), ("zip 截斷", big[:len(big) // 2]), ("兩個 zip 接在一起", z + _ssa_zip([("b", a)])),
                       ("zip 註解之後還有東西", z + b"TOKEN"), ("zip 後面補零", z + b"\0" * 22), ("zip 註解截斷", z[:-2] + b"\x0a\0half"), ("zip 有加密的項目", _ssa_zip_locked()),
                       ("zip 不認得的壓縮法", _ssa_zip([("a", a)], zipfile.ZIP_LZMA)), ("zip 內容壞掉", z.replace(z[31:39], b"\xff" * 8, 1)),
                       ("zip 名稱帶空位元組的 tar 項目", _ssa_tar([("a\0b", a, {"pax_headers": {"path": "a\0b"}})]))):
        got = _ssa_open(data)
        check(f"{what} → 掃不了", isinstance(got, str) and got, str(got)[:200])
    check("tar 本身就比上限的兩倍大 → 不打開(宣告很大的延伸標頭會整塊讀進記憶體)", "超過" in str(_ssa_open(t2, {"_TAR_MAX": len(t2) - 1})), "")
    check("★對照★ 剛好等於 → 照開", isinstance(_ssa_open(t2, {"_TAR_MAX": len(t2)}), dict), "")
    check("有加密的項目 → 原因講是加密,不是「檔案壞掉」", "加密" in str(_ssa_open(_ssa_zip_locked())), str(_ssa_open(_ssa_zip_locked())))
    deep = _ssa_zip([("t.txt", a)])
    for i in range(2):
        deep = _ssa_zip([(f"{i}.zip", deep)])
    check("連開三次:看得到", list(_ssa_open(deep)) == ["x.bin!1.zip!0.zip!t.txt"], str(_ssa_open(deep))[:200])
    got = _ssa_open(_ssa_zip([("n.zip", deep)]))
    check("開了三次裡面還有 → 掃不了", isinstance(got, str) and "三次" in got, str(got)[:200])


def t_secret_scan_archive_limits():
    """[S18][S39] 三種上限各自在邊界:剛好等於照常、多一就掃不了;巢狀的中間層也算;解到上限就停,不會先整份解完。
    應抓到的錯:只算檔頭宣告的大小(可以造假);上限整批共用(兩支各 40 MiB 就擋)。"""
    import gzip
    import time as _t
    g = _ssg_mod()
    check("上限是 64 MiB、800 萬行、10,000 個項目、三層", (g.ARC_BYTES, g.ARC_LINES, g.ARC_ITEMS, g.ARC_DEPTH) == (64 << 20, 8_000_000, 10_000, 3), "")
    lim = {"ARC_BYTES": 1000, "ARC_LINES": 50, "ARC_ITEMS": 3}
    for what, ok, over in (("大小", gzip.compress(b"x" * 1000), gzip.compress(b"x" * 1001)), ("行數", gzip.compress(b"\n" * 50), gzip.compress(b"\n" * 51)),
                           ("行數(最後一行沒換行)", gzip.compress(b"\n" * 49 + b"x"), gzip.compress(b"\n" * 50 + b"x")),
                           ("項目數", _ssa_zip([(str(i), b"x") for i in range(3)]), _ssa_zip([(str(i), b"x") for i in range(4)])),
                           ("中間層也算", _ssa_zip([("a.gz", gzip.compress(b"x" * 900))]), _ssa_zip([("a.gz", gzip.compress(b"x" * 990))]))):
        got = _ssa_open(ok, lim)
        check(f"{what}:剛好 → 打得開", isinstance(got, dict), str(got)[:200])
        got = _ssa_open(over, lim)
        check(f"{what}:多一點 → 掃不了、講上限", isinstance(got, str) and "超過" in got, str(got)[:200])
    bomb = gzip.compress(b"\0" * (200 << 20), 1)
    t = _t.monotonic()
    got = _ssa_open(bomb)
    check("很小、解開 200 MiB 的 gz → 掃不了", isinstance(got, str) and "超過" in got, str(got)[:200])
    print(f"    (200 MiB 那支 {_t.monotonic() - t:.1f} 秒)")


def t_secret_scan_archive_tar_headers():
    """[S18] tar 的延伸標頭:一個就超過 1 MiB、或整包共用的欄位超過一千個 → 掃不了;一般工具寫的(git archive 只有一個)照開;
    很多個檔配很多個共用欄位時,記憶體不跟兩者的乘積長。應抓到的錯:二十萬位元組的檔吃掉上 GB 記憶體(標準庫替每個檔各存一份共用欄位,又全部留著)。"""
    import io
    import tarfile
    import tracemalloc

    def tar(n, items, value="v"):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT, pax_headers={f"k{i}": value for i in range(n)}) as t:
            for i in range(items):
                t.addfile(tarfile.TarInfo(f"f{i}"))
        return buf.getvalue()
    for what, data in (("共用欄位 1,001 個", tar(1001, 1)), ("一個標頭超過 1 MiB", tar(1, 1, "v" * (1 << 20))),
                       ("檔名那種標頭超過 1 MiB", _ssa_tar([("d/" * (1 << 19) + "f", b"x")], tarfile.GNU_FORMAT))):
        got = _ssa_open(data)
        check(f"S18 {what} → 掃不了、講是標頭", isinstance(got, str) and "標頭" in got, str(got)[:200])
    for what, data in (("共用欄位剛好 1,000 個", tar(1000, 1)), ("一個標頭接近 1 MiB", tar(1, 1, "v" * ((1 << 20) - 2000))), ("git archive 那種一個", tar(1, 2))):
        check(f"S18 ★對照★ {what} → 照開", isinstance(_ssa_open(data), dict), "")
    glob, one = tarfile.TarInfo.create_pax_global_header, tarfile.TarInfo("f").tobuf()
    for what, big, small, word in (("共用欄位的名字加起來", glob({"a" * 600_000: ""}) + one + glob({"b" * 600_000: ""}), glob({"a" * 600_000: ""}) + one + glob({"b" * 400_000: ""}), "共用"),
                                   ("檔名加起來", _ssa_tar([(f"{i:04}" + "n" * 880, b"") for i in range(9900)]), _ssa_tar([(f"{i:04}" + "n" * 780, b"") for i in range(9900)]), "檔名")):
        rows = [_ssa_open(x + one + bytes(10240)) if word == "共用" else _ssa_open(x) for x in (big, small)]
        check(f"S18 {what}超過上限 → 掃不了、講是哪一種;沒超過 → 照開", isinstance(rows[0], str) and word in rows[0] and "超過" in rows[0] and isinstance(rows[1], dict), str([str(x)[:100] for x in rows]))
    data = tar(900, 1500)
    tracemalloc.start()
    got = _ssa_open(data)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    check("S18 900 個共用欄位配 1,500 個檔 → 打得開、記憶體峰值 20 MB 以內", len(got) == 1501 and "x.bin!(tar 標頭)" in got and peak < 20 << 20, f"{len(got)} {peak >> 20} MB")


def _ssa_zip_many(n, first=b""):
    """n 個名字只有一個字、各有自己一段的空檔的 zip;first=第一個檔的內容。目錄很大,但每一段都交代得出來(不重疊、沒有縫)。"""
    import struct
    import zlib
    out, listed = bytearray(), []
    for i in range(n):
        body = b"" if i else first
        crc = zlib.crc32(body)
        listed.append(struct.pack("<4s6H3I5H2I", b"PK\1\2", 20, 20, 0, 0, 0, 33, crc, len(body), len(body), 1, 0, 0, 0, 0, 0, len(out)) + b"a")
        out += struct.pack("<4s5H3I2H", b"PK\3\4", 20, 0, 0, 0, 33, crc, len(body), len(body), 1, 0) + b"a" + body
    table = b"".join(listed)
    return bytes(out + table + struct.pack("<4s4H2IH", b"PK\5\6", 0, 0, n & 0xffff, n & 0xffff, len(table), len(out), 0))


def _ssa_heads(kind, n):
    """手組一支標頭很多的 tar 或 zip:標準庫讀它的時候,記憶體會是檔案大小的好幾倍。n:重複幾次。"""
    import tarfile

    def head(typ, size=0, **raw):
        t = tarfile.TarInfo("f")
        t.type, t.size = typ, size
        b = bytearray(t.tobuf(tarfile.USTAR_FORMAT))
        if raw:
            b[482], b[148:156] = 1, b" " * 8       # 稀疏檔「後面還有對照表」的記號;總和要重算
            b[148:156] = b"%06o\0 " % sum(b)
        return bytes(b)

    def ext(typ, body):
        return head(typ, len(body)) + body + bytes(-len(body) % 512)

    def rec(text):
        n = len(text) + 3                          # 這裡的欄位都落在兩位數長度
        return b"%d %s\n" % (n + 1, text)
    empty, end = head(b"0"), bytes(10240)
    if kind == "zip":
        return _ssa_zip_many(n)
    if kind == "共用欄位配一串標頭":
        return ext(b"g", b"".join(b"12 k%06d=\n" % i for i in range(n))) + ext(b"x", b"6 a=b\n") * 9 + empty + end
    if kind == "一串標頭":
        return ext(b"x", b"6 a=b\n") * n + empty + end
    if kind == "一串大標頭":
        return ext(b"x", b"5 a=\n" * 100_000) * n + empty + end
    if kind == "舊式稀疏檔":
        block = (b"%011o " % 1) * 42
        return head(b"S", more=1) + (block + b"\1" + bytes(7)) * n + block + bytes(8) + end
    meta = b"".join(rec(b"GNU.sparse." + x) for x in (b"major=1", b"minor=0", b"name=f", b"realsize=0"))
    table = b"%d\n" % (n // 2) + b"0\n" * (n // 2 * 2)
    return ext(b"x", meta) + head(b"0", len(table)) + table + bytes(-len(table) % 512) + end


def t_secret_scan_archive_header_budget():
    """[S18] 讀一次標頭總共最多拿走多少(tar 每個項目 1 MiB、zip 整支目錄 8 MiB、tar 一個項目前面最多 10 個延伸標頭)→ 超過是掃不了,記憶體峰值 60 MB 以內;沒超過的照開。
    應抓到的錯:只限單次讀多大,分很多小塊讀的(稀疏檔的對照表)、一個接一個的標頭、zip 的目錄區就繞過去,幾十 KB 的檔吃掉近 1 GB。"""
    import tracemalloc
    import warnings
    for kind, small, big in (("一串標頭", 10, 11), ("一串大標頭", 2, 3), ("舊式稀疏檔", 2000, 2100), ("新式稀疏檔", 520_000, 530_000),
                             ("共用欄位配一串標頭", 1000, 80_000), ("zip", 2, 180_000)):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")        # 目錄裡同一個項目重複,標準庫會提醒
            got = _ssa_open(_ssa_heads(kind, small))
            check(f"S18 ★對照★ {kind} {small} → " + ("額度內,擋的原因是稀疏檔" if "稀疏" in kind else "照開"), "有稀疏檔" in got if "稀疏" in kind else isinstance(got, dict), str(got)[:200])
            data = _ssa_heads(kind, big)
            tracemalloc.start()
            got = _ssa_open(data)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        check(f"S18 {kind} {big} → 掃不了、講是標頭、峰值 60 MB 以內", isinstance(got, str) and "標頭" in got and peak < 60 << 20, f"{peak >> 20} MB {str(got)[:100]}")
    blob, tail = b"\0\1\2\3" * (3 << 18), bytes(10240)                 # 3 MiB
    good = _ssa_tar([("a", blob), ("b", blob)])
    for what, data, n in (("兩個 3 MiB 的檔", good, 2), ("結尾補 3 MiB 的零", good + bytes(3 << 20), 2),
                          ("zip 裡一個 12 MiB、沒壓縮的檔", _ssa_zip([("a", blob * 4)], 0), 1)):
        got = _ssa_open(data)
        check(f"S18 ★對照★ {what} → 照開(內容不算標頭)", isinstance(got, dict) and len(got) == n, str(got)[:100])
    small = [_ssa_zip([("f", b"x" * 80_000)], 0) for _ in range(140)]
    noted = [x[:-2] + b"\x28\0" + b"a" * 40 for x in small]                 # git archive 做的 zip 都帶一段 40 字的註解
    for what, inner, n in (("沒有", small, 140), ("帶", noted, 280)):      # 註解當一支檔看
        got = _ssa_open(_ssa_zip([(f"{i}.zip", x) for i, x in enumerate(inner)], 0))
        check(f"S18 ★對照★ 裡面 140 支{what}註解的小 zip → 照開(找結尾記號時讀過的不算目錄)", isinstance(got, dict) and len(got) == n, str(got)[:100])
    second = _ssa_tar([("a", b"x")]).rstrip(b"\0")
    got = _ssa_open(second + bytes(-len(second) % 512) + _ssa_heads("一串標頭", 11) + tail)
    check("S18 第二個項目前面標頭太多 → 掃不了", isinstance(got, str) and "標頭" in got, str(got)[:100])


def _ssa_greedy(kind, n=60, ch="\U0001F600"):
    """很小、但每一段資料都會被標準庫或 lumos 留到下一個項目的壓縮檔(沒再包一層 gz)。一個 ch 就讓整段字每個字佔 4 個位元組。"""
    import tarfile
    big, end, enc = "a" * 1_000_000 + ch, bytes(10240), ("utf-8", "surrogateescape")
    if kind == "共用標頭":
        return b"".join(tarfile.TarInfo.create_pax_global_header({f"k{i}": big}) + tarfile.TarInfo("f").tobuf() for i in range(n)) + end
    if kind == "長檔名":
        return b"".join(tarfile.TarInfo(f"{i}/{big}").tobuf(tarfile.PAX_FORMAT, *enc) for i in range(n)) + end
    if kind == "檔名夾空字元":
        return b"".join(tarfile.TarInfo(f"{i}/\0{big}").tobuf(tarfile.PAX_FORMAT, *enc) for i in range(n)) + end
    if kind == "很多中等長的檔名":
        return _ssa_zip([(f"{i}/" + "b" * 900 + ch, b"") for i in range(n * 160)], 0)
    body = b"x"                                    # 兩層目錄塞滿:裡面那支排在外面那支的第一個
    for _ in range(2):
        body = _ssa_zip_many(n * 2500, body)
    return body


_SSA_PEAK = 160          # MB;2026-12-28 量到最高 118,留約三成五餘裕
_SSA_GREEDY = ("共用標頭", "長檔名", "檔名夾空字元", "很多中等長的檔名", "兩層目錄塞滿")


def _ssa_peak(run):
    """→ (跑的結果, 這段時間 Python 多用掉的記憶體最高值 MB)。數的是配置量,跟機器忙不忙、哪個系統無關。"""
    import gc
    import tracemalloc
    import warnings
    gc.collect()
    tracemalloc.start()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")        # 目錄裡同一個項目重複,標準庫會提醒
            return run(), tracemalloc.get_traced_memory()[1] >> 20
    finally:
        tracemalloc.stop()


def t_secret_scan_archive_memory_one_file():
    """[S18] 打開一支壓縮檔最多用多少記憶體:五種很小但會累積的檔、二十四種固定種子的隨機組合,都在上限內;不管打得開還是掃不了。
    應抓到的錯:額度每個項目重給一次,留到下一個項目的(共用標頭、檔名、外層的目錄)沒人數,64 KB 的檔吃掉 290 MB。"""
    import gzip
    import random
    for kind in _SSA_GREEDY:
        got, peak = _ssa_peak(lambda kind=kind: _ssa_open(gzip.compress(_ssa_greedy(kind), 1)))
        print(f"    ({kind}:{peak} MB {str(got)[:60]})")
        check(f"S18 {kind} → 記憶體最高 {_SSA_PEAK} MB 以內", peak <= _SSA_PEAK, f"{peak} MB {str(got)[:120]}")
    full = gzip.compress(_ssa_zip([("pad", bytes(22 << 20)), ("b.zip", _ssa_heads("zip", 160_000))], 0), 1)
    got, peak = _ssa_peak(lambda: _ssa_open(full))
    print(f"    (內容與目錄都快到上限:{peak} MB {str(got)[:60]})")
    check(f"S18 內容與目錄都快到上限 → 記憶體最高 {_SSA_PEAK} MB 以內", peak <= _SSA_PEAK, f"{peak} MB")
    peaks = []
    for seed in range(24):
        r = random.Random(seed)
        kinds = r.sample(_SSA_GREEDY, r.randint(1, 3))
        parts = [(f"{i}.bin", _ssa_greedy(k, r.randint(10, 60) // len(kinds), r.choice("a\u4e2d\U0001F600\U0001F600"))) for i, k in enumerate(kinds)]
        parts.insert(r.randint(0, len(parts)), ("pad", bytes(r.randint(0, 5) << 20)))
        data = gzip.compress(r.choice((_ssa_tar, _ssa_zip))(parts), 1) if len(kinds) > 1 else gzip.compress(parts[-1][1] or parts[0][1], 1)
        got, peak = _ssa_peak(lambda data=data: _ssa_open(data))
        peaks.append(peak)
        check(f"S18 隨機組合 {seed} → 記憶體最高 {_SSA_PEAK} MB 以內", peak <= _SSA_PEAK, f"{peak} MB {kinds} {str(got)[:120]}")
    worst = max(peaks)
    print(f"    (隨機組合最高 {worst} MB:{peaks})")


def t_secret_scan_archive_memory_whole_push():
    """[S18][S42] 一次推四支這種壓縮檔 → 整次推送用的記憶體也在上限內,不跟支數一起長。
    應抓到的錯:每一支各自有上限,但檔名留到整次推送結束,推二十支就吃掉好幾 GB。"""
    import gzip
    m, helper = _load_lumos_module(), _ss_helper()
    _ssg_own(m)
    for kind in ("長檔名", "很多中等長的檔名"):
        root = _ss_repo("block")
        _ss_commit(root, {f"{i}.gz": gzip.compress(_ssa_greedy(kind, 40) + bytes(i)) if kind == "長檔名" else gzip.compress(_ssa_greedy(kind, 10 + i)) for i in range(4)}, "four")
        _ss_plan(helper, scanned=1)
        (rc, out), peak = _ssa_peak(lambda root=root: _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat"))
        print(f"    ({kind} 四支:{peak} MB)")
        check(f"S42 四支{kind} → 記憶體最高 {_SSA_PEAK} MB 以內、有掃完", peak <= _SSA_PEAK and "沒掃" not in out, f"{peak} MB {rc} {out[:600]}")


def t_secret_scan_archive_too_big_message():
    """[S18][S33] 因為目錄、檔名或共用標頭太大而沒看的 → 訊息講沒找到金鑰、是太大沒看,附那一筆的放行指令,照貼就放得掉。應抓到的錯:讓人以為掃到密碼,或只說打不開、沒有出路。"""
    import gzip
    import shlex
    helper, root = _ss_helper(), _ss_repo("block")
    bad = {"g.tgz": _ssa_greedy("共用標頭", 3), "d.gz": _ssa_greedy("兩層目錄塞滿", 40), "n.zip.gz": _ssa_greedy("很多中等長的檔名", 62)}
    _ss_commit(root, {k: gzip.compress(v, 1) for k, v in bad.items()}, "big")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = _ss_hit_lines(out)
    check("S18 三種各擋一筆、都講是太大、沒找到金鑰", rc == 1 and len(hl) == 3 and "沒找到金鑰,是打不開" in out and out.count("超過") + out.count("太大或太多") >= 3, f"{rc} {len(hl)} {out[-1500:]}")
    cmds = [shlex.split(ln) for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive")]
    for a in cmds:
        wrc, wout = _ss_waive(root, a[2], rule=a[a.index("--rule") + 1], file_rel=a[a.index("--file") + 1])
        check("S33 照著印的那一行放行 → 收", wrc == 0, wout[-300:])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S33 三筆都放行後 → 0", len(cmds) == 3 and rc == 0, f"{len(cmds)} {rc} {out[-400:]}")


def t_secret_scan_archive_host_trouble():
    """[S11][S18] 打開壓縮檔時是這台機器出事(暫存寫不進去、記憶體不夠)→ 原樣往外丟、整次判沒掃、不給放行指令;檔案自己壞掉的照舊是「掃不了」。
    應抓到的錯:磁碟滿被說成「檔案壞掉」還附放行指令,照做之後那支檔再也不會被打開看。"""
    import errno
    import gzip
    import io
    import lzma
    g, m = _ssg_mod(), _load_lumos_module()
    a = b"alpha\n" * 50

    class Bad(io.BytesIO):
        def __init__(self, where, exc):
            super().__init__()
            self.where, self.exc = where, exc

        def write(self, b):
            if self.where == "write":
                raise self.exc
            return super().write(b)

        def read(self, n=-1):
            if self.where == "read":
                raise self.exc
            return super().read(n)
    full = OSError(errno.ENOSPC, "No space left on device")
    for what, data in (("gz", gzip.compress(a)), ("xz", lzma.compress(a)), ("zip", _ssa_zip([("a", a)])), ("tar", _ssa_tar([("a", a)]))):
        for where, exc in (("write", full), ("read", OSError(errno.EIO, "I/O error")), ("write", MemoryError())):
            kind, e = _ss_mut_raises(lambda: g.unpack(io.BytesIO(data), "x", Bad(where, exc), lambda: False, m._ss_xz))
            check(f"S11 {what}、{where} 時 {type(exc).__name__} → 原樣往外丟", e is exc, f"{kind} {e}")
        class Src(io.BytesIO):
            count = 0

            def read(self, n=-1):
                self.count += 1
                if self.count > 1:                 # 第一次是認種類;之後才讀不到
                    raise lost
                return super().read(n)
        lost = OSError(errno.EIO, "I/O error")
        kind, e = _ss_mut_raises(lambda: g.unpack(Src(data), "x", io.BytesIO(), lambda: False, m._ss_xz))
        check(f"S11 {what} 讀到一半來源讀不到 → 原樣往外丟", e is lost, f"{kind} {e}")
    kind, _e = _ss_mut_raises(lambda: g.unpack(io.BytesIO(a), "x", io.BytesIO(), lambda: False, None))

    class Back(io.BytesIO):
        def seek(self, at, how=0):
            if how == 2:
                raise OSError(errno.EINVAL, "Invalid argument")
            return super().seek(at, how)
    kind2, _e = _ss_mut_raises(lambda: g.unpack(Back(_ssa_tar([("a", a)])), "x", io.BytesIO(), lambda: False, None))
    check("S18 照檔案裡寫的位置倒帶到開頭之前(EINVAL)→ 算檔案壞掉", kind2 == "Unscannable", str(kind2))
    check("S18 ★對照★ 檔案自己的問題 → 掃不了", kind == "Unscannable", str(kind))
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {"p.gz": gzip.compress(a)}, "p")
    _ss_plan(helper, scanned=1)
    for exc, word in ((full, "No space left"), (MemoryError(), "MemoryError")):
        def boom(*_a, exc=exc):
            raise exc
        _ssg_own(m).unpack = boom
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
        check(f"S11 {type(exc).__name__} → 1、說沒掃、講得出原因、沒有放行指令", rc == 1 and "沒掃" in out and word in out and "lint-waive" not in out and "內部錯誤" not in out, f"{rc} {out[-500:]}")


def t_secret_scan_archive_long_names():
    """[S41] 壓縮檔裡的檔名沒有長度上限:三萬字的名字(一般檔,或本身又是 gz)→ 命中照報、那一行與放行指令不超過幾千字、照著放行真的放得掉;兩個只差中間的長名字指紋不同;
    中間夾著 NUL 的長名字 → 照舊是「掃不了」、放得掉。
    應抓到的錯:整串印進擋下訊息,把其他命中擠出畫面;截短之後兩支檔算成同一個指紋,放行一支等於放行兩支;截短把 NUL 藏起來,寫不進 git 被說成磁碟滿、沒有出路。"""
    import gzip
    import shlex
    helper, root, g = _ss_helper(), _ss_repo("block"), _ssg_mod()
    names = ["a" * 15000 + x + "b" * 15000 + ext for x in "xy" for ext in (".txt", ".gz")]
    _ss_commit(root, {"a.zip": _ssa_zip([(n, gzip.compress(b"k = 1\n") if n.endswith(".gz") else b"k = 1\n") for n in names]),
                      "n.tar": _ssa_tar([("a" * 600 + "\0" + "b" * 600, b"k = 1\n", {"pax_headers": {"path": "a" * 600 + "\0" + "b" * 600}})])}, "long")
    cut = [g.tree_path(n.removesuffix(".gz").encode()).decode() for n in names]
    _ss_plan(helper, scanned=1, second={"hits": [_ss_hit("", c, 1) for c in dict.fromkeys(cut)]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fps, longest = _ss_fps(out), max(map(len, out.splitlines()))
    check("S41 四支都報、加上壞檔名那一支、指紋都不同、最長一行三千字以內", rc == 1 and len(set(fps)) == 5 and longest < 3000 and "壞掉的檔名" in out, f"{rc} {fps} {longest} {out[-300:]}")
    for ln in out.splitlines():
        if ln.strip().startswith("lumos lint-waive"):
            a = shlex.split(ln)
            wrc, wout = _ss_waive(root, a[2], rule=a[a.index("--rule") + 1], file_rel=a[a.index("--file") + 1])
            check("S41 照著印的那一行放行 → 收", wrc == 0, wout[-300:])
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S41 全部放行後 → 0", rc == 0, f"{rc} {out[-500:]}")


def t_secret_scan_archive_content():
    """[S17][S37] 假金鑰在 gz、xz、zip、tar、tgz、zip 裡的 gz、tar 的同名項目、只差大小寫的項目、連結的目標、開頭像 PDF 的跨行私鑰裡 → 全部報出來,
    寫明壓縮檔與裡面的檔、行號;懸空的連結不擋;副檔名寫成別的也一樣。真工具。應抓到的錯:只看外面那支檔,壓縮過的金鑰照樣上遠端;同名項目只看最後一個。"""
    import gzip
    import lzma
    import tarfile
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    toks = [_ss_tok() for _ in range(9)]
    line = [f'k = "{t}"\n'.encode() for t in toks]
    tar = _ssa_tar([("a.env", line[3]), ("a.env", b"clean\n"), ("A.env", b"\n" + line[4]), ("ln", b"", {"type": tarfile.SYMTYPE, "linkname": "no/such"}),
                    ("lt", b"", {"type": tarfile.SYMTYPE, "linkname": toks[5]})])
    root = _ss_repo("block")
    c = _ss_commit(root, {"g.gz": gzip.compress(b"x\n" + line[0]), "x.dat": lzma.compress(line[1]), "z.bin": _ssa_zip([("d/in.txt", line[2]), ("ok.txt", b"ok\n")]),
                          "t.tar": tar, "u.tgz": gzip.compress(_ssa_tar([("deep/f", line[6])])), "n.bin": _ssa_zip([("n.gz", gzip.compress(line[7]))]),
                          "p.gz": gzip.compress(b"%PDF-1.7\na\n" + _ss_pem(20).encode())}, "archives")
    _rc, _d, hits = _ssm_json(root, real=True)
    got = sorted((f, n, r) for f, n, r, _c in hits)
    want = sorted([("g.gz!g", 2, "github-pat"), ("x.dat!x.dat", 1, "github-pat"), ("z.bin!d/in.txt", 1, "github-pat"), ("t.tar!a.env", 1, "github-pat"),
                   ("t.tar!A.env", 2, "github-pat"), ("t.tar!lt", 1, "github-pat"), ("u.tgz!deep/f", 1, "github-pat"), ("n.bin!n.gz!n", 1, "github-pat"),
                   ("p.gz!p", 3, "private-key")])
    extra = [g for g in got if g not in want]      # tar 本身沒壓縮、很小的 xz 會原樣存:外面那支也看得到同一把,照報(檔頭裡的東西只有外面看得到)
    check("S17 九處都報、寫明在哪支壓縮檔裡的哪一支、行號對;另外只多報外面看得到的那兩支", [g for g in got if g in want] == want and {g[0] for g in extra} <= {"t.tar", "x.dat"}, f"少 {[w for w in want if w not in got]} 多 {[g for g in got if g not in want]}")
    check("S17 指到加進來的那筆提交", all(x[3] == c[:8] for x in hits), str(hits)[:300])
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    fps = _ss_fps(out)
    check("S17 推送前擋下、每一處都有指紋、不印本體", rc == 1 and len(fps) >= 9 and not any(t in out for t in toks), f"{rc} {len(fps)} {out[-600:]}")


def t_secret_scan_archive_unreadable():
    """[S18] 打不開的壓縮檔照一筆命中擋下:規則名固定、有指紋、訊息講沒找到金鑰、是看不到裡面;開頭不是壓縮檔的(自解壓腳本)照舊只提醒。
    應抓到的錯:打不開就安靜略過、照說乾淨;或整次判沒掃、沒有逐筆放行的出路。"""
    import gzip
    import lzma
    helper, a = _ss_helper(), b"alpha\n" * 400
    good = _ssa_zip([("a", a)])
    root = _ss_repo("block")
    bad = {"half.xz": lzma.compress(a)[:-20], "half.zip": good[:len(good) // 2], "lock.zip": _ssa_zip_locked(), "two.zip": good + good,
           "bomb.gz": gzip.compress(b"\0" * (200 << 20), 1), "lines.gz": gzip.compress(b"\n" * 8_000_001, 1)}
    _ss_commit(root, bad, "bad")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = _ss_hit_lines(out)
    check("S18 六種各一筆、有指紋、規則名固定", rc == 1 and len(hl) == 6 and all("lumos-unscannable-archive" in x for x in hl) and all(any(n in x for x in hl) for n in bad)
          and len(_ss_fps(out)) == 6, f"{rc} {out[-1500:]}")
    check("S18 講沒找到金鑰、是打不開;講得出超過上限", "沒找到金鑰,是打不開" in out and "超過" in out, out[-1500:])
    root = _ss_repo("block")
    _ss_commit(root, {"self.run": b"#!/bin/sh\nexit\n" + good}, "sfx")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S18 開頭是腳本、後面接乾淨的 zip → 0、提醒是二進位檔", rc == 0 and "含 NUL 位元組" in out and "self.run" in out, f"{rc} {out[-400:]}")


def t_secret_scan_unscannable_waivable():
    """[S33] 放行一支加密的 zip → 推送前與 --ci 都過、--json 仍列在已放行裡;換成另一份內容不同的加密 zip → 重新擋。
    應抓到的錯:放行綁的是路徑,之後換什麼進去都過;本機過了、雲端照擋。"""
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {"lock.zip": _ssa_zip_locked()}, "lock")
    _ss_plan(helper, scanned=1)
    fp = _ss_fps(_ss_run(root, *_ss_push(root), helper=helper)[1])
    wrc, wout = _ss_waive(root, fp[0], rule="lumos-unscannable-archive", file_rel="lock.zip", note="測試用的加密壓縮檔,裡面沒有東西")
    rcs = [_ss_run(root, *args, helper=helper)[0] for args in (_ss_push(root), ["--ci", "--diff", "main..HEAD"])]
    d = _ssm_json(root, helper=helper)[1]
    check("S33 放行後推送前與雲端都過、--json 仍列得出來", len(fp) == 1 and wrc == 0 and rcs == [0, 0] and [h["file"] for h in d["waived_hits"]] == ["lock.zip"] and d["hits"] == [],
          f"{wrc} {rcs} {wout[-200:]} {str(d)[:300]}")
    _ss_commit(root, {"lock.zip": _ssa_zip_locked(b"b.txt")}, "other")
    _ss_plan(helper, scanned=2)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S33 換了內容 → 重新擋、指紋不同", rc == 1 and _ss_fps(out) and _ss_fps(out)[0] != fp[0], f"{rc} {out[-400:]}")


def t_secret_scan_archive_limit_per_file():
    """[S39] 兩支各自解開 40 MiB(難壓縮的隨機內容)在同一個範圍裡 → 都打開、不因為合計超過 64 MiB 而擋。應抓到的錯:上限整批共用,推送前(分開推)過、雲端(一起看)擋。"""
    import gzip
    import os as _os
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {f"{i}.gz": gzip.compress(_os.urandom(40 << 20), 1) for i in range(2)}, "two")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    two = _ss_calls(helper, "second")
    check("S39 → 0、兩支都看了、分成兩批", rc == 0 and "2 支壓縮檔也打開看了" in out and [len(c["files"]) for c in two] == [1, 1], f"{rc} {[len(c['files']) for c in two]} {out[-400:]}")


def t_secret_scan_archive_odd_paths():
    """[S41] 壓縮檔裡的路徑帶「.」「..」空段、.git 或超長 → 掃得完、裡面的假金鑰照報、回報原本的路徑。真工具。
    應抓到的錯:git 不收這種路徑,整次變成內部錯誤;或把檔名換掉,使用者找不到是哪一支。"""
    import os as _os
    import subprocess as sp
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    body = [f'k = "{_ss_tok()}"\n'.encode() for _ in range(6)]
    long = "d" * 60 + "/" + "/".join(["e" * 70] * 12) + "/f.txt"
    root = _ss_repo("block")
    d = Path(tempfile.mkdtemp(prefix="gctl-ssa-dot-"))
    (d / "in.txt").write_text("clean\n", encoding="utf-8")
    dot = sp.run(["tar", "cf", "-", "."], cwd=str(d), capture_output=True, env={**_os.environ, "COPYFILE_DISABLE": "1"}).stdout
    _ss_commit(root, {"dot.tar": dot, "g.tar": _ssa_tar([(".git/config", body[0])]), "z.zip": _ssa_zip([("../x", body[1]), ("a//b", body[2]), (long, body[3]), ('q".txt', body[4]), ("b\\n.txt", body[5])])}, "odd")
    _rc, res, hits = _ssm_json(root, real=True)
    got = sorted(f for f, _n, _r, _c in hits)
    check("S41 六把都報、都是原本的路徑(tar 沒壓縮,外面那支也看得到)", res.get("status") == "scanned" and got == sorted(["g.tar", "g.tar!.git/config", "z.zip!../x", "z.zip!a//b", "z.zip!" + long, 'z.zip!q".txt', "z.zip!b\\n.txt"]), str(got)[:600])

    g = _ssg_mod()
    cut = g.tree_path(b"a/" * 900 + b"logo.svg")
    check("S41 太長的路徑留後面那一段(工具照檔名與副檔名判要不要略過)", len(cut) <= g.PATH_MAX and cut.endswith(b"/logo.svg"), str(len(cut)))
    names = {"a.gz": "a", "a.xz": "a", "a.tgz": "a.tar", "a.TXZ": "a.tar", ".gz": ".gz", "a.dat": "a.dat"}
    check("裡面那個檔的名字:去掉壓縮的副檔名、tgz 換成 tar", {k: g._bare(k) for k in names} == names, str({k: g._bare(k) for k in names}))


def t_secret_scan_batches():
    """[S42] 內容多時分批:每一批都在大小與提交數的上限內、都有自己的探針;最後一批裡的命中對得回哪一支;中間一批少報一筆 → 沒掃。
    應抓到的錯:一次塞太多把工具的記憶體撐爆;只核對第一批;只有第一批有探針。"""
    import gzip
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    _ssg_own(m).BATCH_BYTES = 1000
    _ss_commit(root, {f"p{i}.gz": gzip.compress(bytes([97 + i]) * 700 + b"\n") for i in range(5)}, "five")

    def go():
        return _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    _ss_plan(helper, scanned=1, second={"hits": [_ss_hit("", "p4", 1)]})
    rc, out = go()
    two = _ss_calls(helper, "second")
    hl = _ss_hit_lines(out)
    check("S42 五支分五批、每批一支、每批七支探針(最後一批另有檔名探針)", [len(c["files"]) for c in two] == [1] * 5
          and [len([p for p in c["probes"] if not p.startswith("z/n") or p.startswith("z/near")]) for c in two] == [7] * 5, str([c["probes"] for c in two])[:400])
    check("S42 命中指到最後一支", rc == 1 and len(hl) == 1 and "p4.gz!p4" in hl[0], f"{rc} {out[-500:]}")
    real, n = m._ss_run_tool, []

    def short(exe, tmp, name, *a):
        got = real(exe, tmp, name, *a)
        n.append(name)
        return (got[0], got[1] - 1, *got[2:]) if n.count("second") == 2 and name == "second" else got
    m._ss_run_tool = short
    _ss_plan(helper, scanned=1)
    rc, out = go()
    check("S42 第二批少報一筆 → 1、說沒掃、不往下跑", rc == 1 and "沒掃" in out and "乾淨" not in out and n.count("second") == 2, f"{rc} {n} {out[-400:]}")
    m = _load_lumos_module()
    _ssg_own(m).BATCH_LINES = 200
    root, pem = _ss_repo("block"), _ss_pem(8)

    def body(n, key=pem):
        return key + "x\n" * 50 + f"v = {n}\n" + "\n" * 40
    _ss_commit(root, {"k.pem": body(0)}, "start")
    _nh_git(root, "push", "-q", "origin", "feat")
    for n in range(1, 5):
        _ss_commit(root, {"k.pem": body(n)}, "touch")
    hit = {"hits": [_ss_hit("", "k.pem", 1, 9, rule="private-key")]}
    _ss_plan(helper, scanned=4, second=hit)
    rc, out = go()
    check("S42 改同一支檔四次、分成好幾批 → 沒動到的舊私鑰不報", rc == 0 and len(_ss_calls(helper, "second")) >= 2, f"{rc} {len(_ss_calls(helper, 'second'))} {out[-500:]}")
    _ss_commit(root, {"k.pem": body(4, pem.replace("\n", "\nQ", 1))}, "key")
    _ss_plan(helper, scanned=5, second=hit)
    rc, out = go()
    check("S42 ★對照★ 最後一筆動到私鑰 → 照報、只指到那一筆", rc == 1 and len(_ss_hit_lines(out)) == 1 and _ss_sha(root)[:8] in _ss_hit_lines(out)[0] and "等" not in _ss_hit_lines(out)[0], f"{rc} {out[-500:]}")
    g, sent = _ssg_mod(), []
    real_judge, g._judge = g._judge, lambda _seen: None
    g._import = lambda *_a: ["top"]

    def run(rows):
        sent.clear()
        b = g.Batches(lambda args, data=b"": (0, b""), tempfile.mkdtemp(prefix="gctl-ssa-b-"), lambda: False, lambda c: sent.append(len(c)) or [], lambda *_a: None)
        for i, (size, lines) in enumerate(rows):
            b.commit(str(i), size, lines)
        b.finish([])
        return list(sent)
    half = g.BATCH_LINES // 2
    check("S42 行數加起來剛好到上限 → 一批;多一行 → 兩批", (run([(1, half), (1, g.BATCH_LINES - half)]), run([(1, half), (1, g.BATCH_LINES - half + 1)])) == ([3], [2, 2]), str(sent))
    run([(1, 1)] * 501)
    check("★前置★ 只有提交的那幾案跑過", len(sent) == 2, str(sent))
    commits, g.BATCH_BYTES = list(sent), 20_000

    def files(name):
        sent.clear()
        b = g.Batches(lambda args, data=b"": (0, b""), tempfile.mkdtemp(prefix="gctl-ssa-b-"), lambda: False, lambda c: sent.append(len(c)) or [], lambda *_a: None)
        for _ in range(30):
            b.file(("inner", name, (), ""), b"x", b"y", 1, 1)
        b.finish([])
        return len(sent)
    check("S42 三十個一個位元組的檔 → 每個另算 1 KiB,分兩批;名字各兩千字 → 名字也算大小,分十五批", (files("n"), files("n" * 2000)) == (2, 15), str((files("n"), files("n" * 2000))))
    sent[:] = commits
    g._judge = real_judge
    check("S42 501 筆合併 → 兩批,一批最多 500 筆(另加裝檔案的那一筆)", sent == [501, 2], str(sent))


def t_secret_scan_archive_normal_tools():
    """[S44] 系統內建 tar 經標準輸出做的 .tgz、.txz(結尾有補零),xz -9 做的檔,內容乾淨 → 照常打開、不擋。應抓到的錯:只認標準庫自己做的樣子,一般人打包的檔都被當成壞檔。"""
    import shutil as _sh
    import subprocess as sp
    d = Path(tempfile.mkdtemp(prefix="gctl-ssa-sys-"))
    (d / "in.txt").write_text("clean\n" * 50, encoding="utf-8")
    made = {"a.tgz": sp.run(["tar", "czf", "-", "in.txt"], cwd=str(d), capture_output=True).stdout, "b.txz": sp.run(["tar", "cJf", "-", "in.txt"], cwd=str(d), capture_output=True).stdout}
    if _sh.which("xz"):
        made["c.xz"] = sp.run(["xz", "-9", "-c", "in.txt"], cwd=str(d), capture_output=True).stdout
    made = {k: v for k, v in made.items() if v}
    if len(made) < 3:
        print(f"  ⚠ 這台機器只做得出 {sorted(made)},其他幾種沒驗到")
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, made, "sys")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S44 → 0、每一支都打開看了", "a.tgz" in made and rc == 0 and f"{len(made)} 支壓縮檔也打開看了" in out, f"{rc} {sorted(made)} {out[-500:]}")


def t_secret_scan_archive_blind_files():
    """[S12] 壓縮檔裡面有工具看不懂的檔 → 照一般檔一樣點名:UTF-16(兩種記號)與含 NUL 的;普通文字不點名。
    應抓到的錯:裡面的 UTF-16 設定檔沒人看得到金鑰,畫面卻說乾淨、一個字都不提。"""
    helper, root = _ss_helper(), _ss_repo("block")
    _ss_commit(root, {"p.dat": _ssa_zip([("le.txt", "\ufeffk\n".encode("utf-16-le")), ("be.txt", "\ufeffk\n".encode("utf-16-be")), ("b.bin", b"a\0b\n"), ("t.txt", b"t\n")])}, "p")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    u16 = next((ln for ln in out.splitlines() if ln.startswith("提醒") and "le.txt" in ln), "")
    nul = next((ln for ln in out.splitlines() if ln.startswith("提醒") and "b.bin" in ln), "")
    check("S12 兩支 UTF-16 點在同一行、講 UTF-16", rc == 0 and "UTF-16" in u16 and "p.dat!le.txt" in u16 and "p.dat!be.txt" in u16 and "b.bin" not in u16, out[-600:])
    check("S12 含 NUL 的點在 NUL 那一行", "NUL" in nul and "p.dat!b.bin" in nul and "le.txt" not in nul, out[-600:])
    check("S12 普通文字不點名", "t.txt" not in out, out[-600:])


def t_secret_scan_archive_names_counted():
    """[S12][S42] 壓縮檔裡的檔比問得完的多時,名單只留問得完的那麼多,但數目要對:同一個檔在兩個版本裡只算一次、看不懂的照實際支數講、印出來的是真的檔名。
    應抓到的錯:為了省記憶體少留名字,順手把沒問到的也少報了。"""
    m, helper, root = _load_lumos_module(), _ss_helper(), _ss_repo("block")
    for body in (b"a\0b\n", b"a\0c\n"):
        _ss_commit(root, {"p.dat": _ssa_zip([(f"b{i}.bin", body) for i in range(6)] + [(f"t{i}.txt", b"t\n") for i in range(4)])}, "p")
    _ss_plan(helper, scanned=2)
    g, kept = _ssg_own(m), {}
    g.NAME_MAX = 6
    finish, line = g.Batches.finish, m._ss_files_line
    g.Batches.finish = lambda self, names: finish(self, kept.setdefault("ask", names))
    m._ss_files_line = lambda paths, what, *a: line(kept.setdefault(what[:6], paths), what, *a)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S12 十個裡面的檔加壓縮檔自己,問 6 個 → 另有 5 支沒查", rc == 0 and "另有 5 支沒查" in out, f"{rc} {out[-600:]}")
    dark = next((v for k, v in kept.items() if "NUL" in k), [])
    check("S42 手上真的只留 6 個裡面的檔名(加壓縮檔自己)、看不懂的只留 6 個名字", len(kept["ask"]) == 7 and sum(x.startswith("p.dat!") for x in dark) == 6, str(kept)[:400])
    nul = next((ln for ln in out.splitlines() if ln.startswith("提醒") and "NUL" in ln), "")
    check("S12 兩個版本各 6 支看不懂 → 講 12 支、點的是真的檔名", "這 12 支檔" in nul and "p.dat!b0.bin" in nul and "\U0010ffff" not in nul, nul[:300])


def t_secret_scan_archive_many_noted_zips():
    """[S17][S18] 裡面裝 140 支帶註解小 zip 的壓縮檔:乾淨的 → 0、不擋;最後一支裡藏一把假金鑰 → 擋、指到那一支。真工具。
    應抓到的錯:這種檔被當成目錄太大而整支不看;或為了不誤擋把額度放寬之後,後面的那幾支沒看到卻說乾淨。"""
    import gzip
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    tok = _ss_tok()

    def outer(last):
        inner = [_ssa_zip([("f.txt", (b"x" * 79 + b"\n") * 1000 + (last if i == 139 else b"ok\n"))], 0)[:-2] + b"\x28\0" + b"a" * 40 for i in range(140)]
        return gzip.compress(_ssa_zip([(f"{i}.zip", x) for i, x in enumerate(inner)], 0), 1)
    root = _ss_repo("block")
    _ss_commit(root, {"many.gz": outer(b"ok\n")}, "clean")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S18 乾淨的 → 0、打開看了", rc == 0 and "1 支壓縮檔也打開看了" in out and "乾淨" in out, f"{rc} {out[-500:]}")
    _ss_commit(root, {"many.gz": outer(f'k = "{tok}"\n'.encode())}, "key")
    hits = _ssm_json(root, real=True)[2]
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S17 藏在最後一支裡 → 推送前擋下、只報那一處、檔與行號都對、不印本體", rc == 1 and [h[:3] for h in hits] == [("many.gz!139.zip!f.txt", 1001, "github-pat")] and tok not in out,
          f"{rc} {str(hits)[:400]}")


def t_secret_scan_archive_same_twice():
    """[S17] 同一支壓縮檔(內容與路徑都一樣)出現在兩筆提交:改成別的又改回來 → 只打開一次,命中列出兩筆提交。
    應抓到的錯:只記第一筆,使用者照著改寫掉那一筆,另一筆還留在歷史裡。"""
    import gzip
    helper, root = _ss_helper(), _ss_repo("block")
    one, two = gzip.compress(b"k\n", mtime=0), b"plain\n"
    first = _ss_commit(root, {"p.gz": one}, "one")
    _ss_commit(root, {"p.gz": two}, "two")
    last = _ss_commit(root, {"p.gz": one}, "one again")
    _ss_plan(helper, scanned=3, second={"hits": [_ss_hit("", "p", 1)]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    hl = [ln for ln in _ss_hit_lines(out) if "p.gz!p" in ln]
    opened = [f for c in _ss_calls(helper, "second") for f in c["files"] if f.endswith("/p")]
    check("S17 一筆命中、兩筆提交都列、只打開一次", rc == 1 and len(hl) == 1 and first[:8] in hl[0] and last[:8] in hl[0] and len(opened) == 1, f"{rc} {opened} {out[-600:]}")


def _ssa_zip_raw(entries, before_dir=b"", after_dir=b"", in_dir=b"", end64=None, note=b"", lead=b""):
    """照欄位手拼一支 zip,可以在每一段塞東西。entries:每項是欄位 dict —— name、body 必填;其他見 d 的預設。end64:zip64 結尾紀錄後面多塞的位元組(None=不寫那一段)。"""
    import struct
    import zlib
    out, listed = bytearray(lead), []
    for e in entries:
        d = {"extra": b"", "cextra": b"", "note": b"", "method": 8, "flags": 0, "slack": b"", "desc": b"", "gap": b"", "local": {}, "listed": True, "size": None, "crc": None, **e}
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        data = d.get("packed", c.compress(d["body"]) + c.flush() if d["method"] == 8 else d["body"]) + d["slack"]
        size, crc = len(d["body"]) if d["size"] is None else d["size"], zlib.crc32(d["body"]) if d["crc"] is None else d["crc"]
        at, name = len(out), d["name"]
        h = {"name": name, "flags": d["flags"], "method": d["method"], "crc": crc, "csize": len(data), "size": size, **d["local"]}
        desc = d["desc"](crc, len(data), size) if callable(d["desc"]) else d["desc"]
        out += struct.pack("<4s5H3L2H", b"PK\3\4", 20, h["flags"], h["method"], 0, 33, h["crc"], h["csize"], h["size"], len(h["name"]), len(d["extra"])) + h["name"] + d["extra"] + data + desc + d["gap"]
        if d["listed"]:
            listed.append(struct.pack("<4s4B4HL2L5H2L", b"PK\1\2", 20, 0, 20, 0, d["flags"], d["method"], 0, 33, crc, len(data), size, len(name), len(d["cextra"]), len(d["note"]), 0, 0, 0,
                                      d.get("at", at)) + name + d["cextra"] + d["note"])
    out += before_dir
    start, table = len(out), b"".join(listed) + in_dir
    out += table + after_dir
    if end64 is not None:
        at = len(out)
        out += struct.pack("<4sQ2H2L4Q", b"PK\6\6", 44 + len(end64), 45, 45, 0, 0, len(listed), len(listed), len(table), start) + end64 + struct.pack("<4sLQL", b"PK\6\7", 0, at, 1)
    return bytes(out + struct.pack("<4s4H2LH", b"PK\5\6", 0, 0, len(listed), len(listed), len(table), start, len(note)) + note)


def _ssa_packed(tok):
    """一段壓過的明文(raw deflate):塞在縫裡的話,把整支當文字看也看不到。"""
    import zlib
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b'k = "' + tok.encode() + b'"\n' * 3) + c.flush()


def _ssa_field(tag, body):
    return tag.to_bytes(2, "little") + len(body).to_bytes(2, "little") + body


_SSA_ZERO = {"crc": 0, "csize": 0, "size": 0}


def _ssa_zip_hides(tok):
    """每一段各藏一把的 zip → [(說法, 位元組, 原因裡要有的字)]。藏的都壓過,只有拆到那一段才看得到。"""
    import zlib
    k, a, z = _ssa_packed(tok), {"name": b"a.txt", "body": b"alpha\n" * 30}, {"name": b"z.txt", "body": b"omega\n" * 30}
    secret, first = f'k = "{tok}"\n'.encode(), b"ok\n"
    hid = {"name": b"h.txt", "body": secret, "listed": False}
    one = lambda **kw: _ssa_zip_raw([{**a, **kw}, z])          # noqa: E731
    edge = b"e" * (_ssg_mod()._PIECE - 5)       # 自己寫的壓縮段:5 個位元組的開頭加原文,剛好一次讀完
    apk = k + b"\0" * 8 + b"APK Sig Block 42"
    return [("第一個檔前面有目錄沒列的檔", _ssa_zip_raw([hid, a, z]), "前面"),
            ("檔與檔之間有目錄沒列的檔", _ssa_zip_raw([a, hid, z]), "沒列"),
            ("檔與檔之間夾了一段", one(gap=k), "沒列"),
            ("最後一個檔到目錄之間有目錄沒列的檔", _ssa_zip_raw([a, z, hid]), "沒列"),
            ("最後一個檔到目錄之間夾了一段", _ssa_zip_raw([a, z], before_dir=k), "沒列"),
            ("像補在檔後面的長度,但數字對不上", one(desc=lambda *_: b"PK\7\x08" + k[:12]), "沒列"),
            ("Android 簽章區", _ssa_zip_raw([a, z], before_dir=apk), "簽過章的 Android 安裝檔"),
            ("目錄裡面多一段", _ssa_zip_raw([a, z], in_dir=k), ""),
            ("目錄後面夾了一段", _ssa_zip_raw([a, z], after_dir=k), ""),
            ("大檔格式的結尾多帶一段", _ssa_zip_raw([a, z], end64=k), "結尾"),
            ("目錄後面有個假的大檔格式結尾", _ssa_zip_raw([a, z], after_dir=b"PK\6\6" + (k * 3)[:72]), ""),
            ("結尾後面多一段", _ssa_zip_raw([a, z]) + k, ""),
            ("整支的註解不是文字", _ssa_zip_raw([a, z], note=k + b"\0"), "註解"),
            ("一個檔的註解不是文字", one(note=k + b"\0"), "註解"),
            ("檔頭有認不得的附加欄位", one(extra=_ssa_field(0x4242, k)), "附加欄位"),
            ("目錄有認不得的附加欄位", one(cextra=_ssa_field(0x4242, k)), "附加欄位"),
            ("認得的附加欄位,但長得不合理", one(extra=_ssa_field(0x5455, k)), "附加欄位"),
            ("對齊用的欄位裡不是零", one(extra=_ssa_field(0xD935, b"\4\0" + k)), "附加欄位"),
            ("同一種附加欄位重複很多次", one(extra=b"".join(_ssa_field(0x5455, k[n:n + 9]) for n in range(0, len(k), 9))), "附加欄位"),
            ("大檔格式的欄位裡不是大小", one(extra=_ssa_field(1, (k * 2)[:16])), "附加欄位"),
            ("附加欄位剩一截", one(extra=k[:3]), "附加欄位"),
            ("附加欄位的補零後面還有一段", one(extra=bytes(4) + k), "附加欄位"),
            ("壓縮資料用完之後還有一段", one(slack=k), "對不上"),
            ("壓縮資料剛好在讀取邊界用完,後面還有一段", one(body=edge, packed=b"\1" + len(edge).to_bytes(2, "little") + (len(edge) ^ 0xFFFF).to_bytes(2, "little") + edge, slack=k), "對不上"),
            ("宣告的長度比實際短、檢查碼照短的算", one(body=first + secret, size=len(first), crc=zlib.crc32(first)), "對不上"),
            ("資料夾項目裡有內容", one(name=b"d/", body=secret, size=0, crc=0), "對不上"),
            ("不壓縮的檔宣告得比實際短", one(method=0, body=first + k, size=len(first), crc=zlib.crc32(first)), "對不上"),
            ("檔頭的檔名跟目錄不同", one(local={"name": b"b.txt"}), "檔名"),
            ("檔頭的大小跟目錄不同", one(local={"size": 7}), "大小"),
            ("檔頭的壓縮後大小跟目錄不同", one(local={"csize": 7}), "大小"),
            ("檔頭的檢查碼跟目錄不同", one(local={"crc": 7}), "檢查碼"),
            ("檔頭的壓縮法跟目錄不同", one(local={"method": 0}), "壓縮"),
            ("檔頭三欄是零、目錄的檢查碼是錯的", one(local=_SSA_ZERO, crc=7), "對不上"),
            ("檔頭三欄是零、目錄的大小是錯的", one(local=_SSA_ZERO, size=7), "對不上"),
            ("檔頭三欄是零、壓縮資料後面多一段", one(local=_SSA_ZERO, slack=k), "對不上"),
            ("檔頭三欄是零、檔與檔之間夾了一段", one(local=_SSA_ZERO, gap=k), "沒列"),
            ("檔頭三欄是零、檔名不同", one(local={**_SSA_ZERO, "name": b"b.txt"}), "檔名"),
            ("檔頭三欄是零、壓縮法不同", one(local={**_SSA_ZERO, "method": 0}), "壓縮"),
            ("兩筆目錄指到同一個檔", _ssa_zip_raw([a, {**a, "at": 0}, z]), "重疊"),
            ("檔名裡有空位元組", one(name=b"a\0" + tok.encode()), "檔名")]


def t_secret_scan_zip_every_part():
    """[S18] zip 的每一段都要有交代:每一段各藏一把壓過的假金鑰 → 一律掃不了、講得出是哪一種;包在另一支 zip、gz 裡也一樣。
    應抓到的錯:只照目錄打開列到的檔,夾在縫裡、藏在附加欄位或壓縮資料尾巴的東西沒看,卻說整支看完。"""
    import gzip
    tok = _ss_tok()
    for what, data, why in _ssa_zip_hides(tok):
        got = _ssa_open(data)
        check(f"{what} → 掃不了、原因講得出「{why}」", isinstance(got, str) and why in got, str(got)[:200])
        check(f"{what}:原因不帶檔案內容", tok not in str(got), "")
        for wrap, deep in (("zip", _ssa_zip([("in.zip", data)])), ("gz", gzip.compress(data))):
            check(f"{what}:包在 {wrap} 裡判法相同", _ssa_open(deep) == got, str(_ssa_open(deep))[:200])


def t_secret_scan_zip_notes_read():
    """[S17] zip 裡讀得到的文字(整支的註解、一個檔的註解、附加欄位裡的檔名與註解)當內容看,不擋;沒有這些字的 zip 不多出東西。
    應抓到的錯:註解一律擋掉(正常檔推不上去),或照開卻沒把註解交給工具。"""
    import gzip
    a = {"name": b"a.txt", "body": b"alpha\n"}
    uni = lambda tag, s: _ssa_field(tag, b"\1" + b"\0" * 4 + s)       # noqa: E731
    data = _ssa_zip_raw([{**a, "note": "項目註解".encode(), "cextra": uni(0x6375, b"unicode-note")}, {"name": b"b.txt", "body": b"b\n", "extra": uni(0x7075, b"uni/b.txt")}], note=b"whole\r\nnote")
    for how, d, name in (("單獨", data, "x.bin!"), ("包在 gz 裡", gzip.compress(data), "x.bin!"), ("包在 zip 裡", _ssa_zip([("in.zip", data)]), "x.bin!in.zip!")):
        got = _ssa_open(d)
        text = b"".join(got.get(name + "(zip 註解)", [])) if isinstance(got, dict) else b""
        check(f"{how}:兩支檔照開、四段文字都交出來", isinstance(got, dict) and got.get(name + "a.txt") == [b"alpha\n"] and got.get(name + "b.txt") == [b"b\n"]
              and all(s in text for s in ("項目註解".encode(), b"unicode-note", b"uni/b.txt", b"whole\r\nnote")), str(got)[:300])
    check("沒有註解 → 不多一支", list(_ssa_open(_ssa_zip_raw([a]))) == ["x.bin!a.txt"], "")


def t_secret_scan_zip_normal_writers():
    """[S44] 合法的寫法不擋:大小補在檔後面(有沒有記號、4 或 8 位元組)、大檔格式、對齊補白、時間與擁有者欄位、Office 與 jar 的欄位、邊寫邊送的串流,以及系統的 zip 指令做的。
    應抓到的錯:為了擋夾帶,把一般工具打包的檔也擋掉。"""
    import io
    import shutil as _sh
    import struct
    import subprocess as sp
    import zipfile
    a, want = {"name": b"a.txt", "body": b"alpha\n" * 30}, {"x.bin!a.txt": [b"alpha\n" * 30], "x.bin!z.txt": [b"z\n"]}
    z = {"name": b"z.txt", "body": b"z\n"}
    n, full = len(a["body"]), 0xFFFFFFFF
    late = [(f"大小補在後面({'有' if sig else '沒有'}記號、{8 if q else 4} 位元組)", {"flags": 8, "local": _SSA_ZERO, "desc": lambda c, cs, s, sig=sig, q=q: sig + struct.pack("<LQQ" if q else "<3L", c, cs, s)})
            for sig in (b"PK\7\x08", b"") for q in (False, True)]
    probe = _ssa_zip_raw([a])
    packed = struct.unpack("<L", probe[18:22])[0]
    cases = [*late, ("有「大小在後面」的旗標,但檔頭已經寫了、後面沒補", {"flags": 8}), ("大檔格式的檔頭", {"local": {"csize": full, "size": full}, "extra": _ssa_field(1, struct.pack("<QQ", n, packed))}),
             ("大檔格式加串流", {"flags": 8, "local": {"crc": 0, "csize": full, "size": full}, "extra": _ssa_field(1, b"\0" * 16), "desc": lambda c, cs, s: b"PK\7\x08" + struct.pack("<LQQ", c, cs, s)}),
             ("時間、擁有者", {"extra": _ssa_field(0x5455, b"\3" + b"\1" * 8) + _ssa_field(0x7875, b"\1\4" + b"\1" * 4 + b"\4" + b"\2" * 4), "cextra": _ssa_field(0x5455, b"\3" + b"\1" * 4)}),
             ("Windows 時間", {"extra": _ssa_field(10, b"\0" * 4 + b"\1\0\x18\0" + b"\7" * 24)}), ("jar 記號", {"extra": _ssa_field(0xCAFE, b""), "cextra": _ssa_field(0xCAFE, b"")}),
             ("Android 對齊", {"extra": _ssa_field(0xD935, b"\4\0\0\0")}), ("用零補齊的對齊", {"extra": b"\0" * 3}), ("Office 預留空間", {"extra": _ssa_field(0xA220, b"\x28\xa0\1\0" + b"\0" * 260)}),
             ("檔頭三欄寫成零、沒有標記寫在後面(Android 的 apksigner.jar 就是這樣)", {"local": _SSA_ZERO}), ("檔頭只有檢查碼與壓縮後大小是零", {"method": 0, "local": {"crc": 0, "csize": 0}}),
             ("不壓縮", {"method": 0}), ("資料夾項目照略過", None)]
    for what, kw in cases:
        ents = [{**a, **kw}, z] if kw is not None else [{"name": b"d/", "body": b""}, a, z]
        got = _ssa_open(_ssa_zip_raw(ents))
        check(f"{what} → 照開、內容對", got == want, str(got)[:200])
    check("大檔格式的結尾", _ssa_open(_ssa_zip_raw([a, z], end64=b"")) == want, "")

    class _Pipe(io.RawIOBase):              # 不能倒帶的輸出:標準庫改用「大小補在後面」
        def __init__(self):
            self.got = bytearray()

        def writable(self):
            return True

        def write(self, b):
            self.got += b
            return len(b)
    p = _Pipe()
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as w:
        for x in (a, z):
            with w.open(x["name"].decode(), "w", force_zip64=x is a) as f:
                f.write(x["body"])
    check("標準庫邊寫邊送", _ssa_open(bytes(p.got)) == want, str(_ssa_open(bytes(p.got)))[:200])
    d = Path(tempfile.mkdtemp(prefix="gctl-ssa-zip-"))
    (d / "a.txt").write_bytes(a["body"])
    (d / "z.txt").write_bytes(b"z\n")
    made = 0
    for cmd in (["zip", "-q", "s.zip", "a.txt", "z.txt"], ["ditto", "-c", "-k", "--norsrc", ".", "../" + d.name + "/t.zip"]):
        if not _sh.which(cmd[0]):
            print(f"  ⚠ 這台沒有 {cmd[0]},這種沒驗到")
            continue
        (d / "s.zip").unlink(missing_ok=True)
        sp.run(cmd, cwd=str(d), check=True, capture_output=True)
        got = _ssa_open((d / ("s.zip" if cmd[0] == "zip" else "t.zip")).read_bytes())
        check(f"系統的 {cmd[0]} 指令做的 → 照開", isinstance(got, dict) and got.get("x.bin!a.txt") == [a["body"]], str(got)[:200])
        made += 1
    check("至少驗到一種系統指令,或這台一種都沒有", made or not (_sh.which("zip") or _sh.which("ditto")), "")


def t_secret_scan_zip_parts_pushed():
    """[S17][S18][S33] 真的推一次:每一段各藏一把的 zip 一支都不會被說成乾淨;註解裡的金鑰報得出是哪一把的規則;簽過章的安裝檔講明原因並附逐筆放行指令,照貼就放得掉,不教人整類放行。真工具。
    應抓到的錯:模組擋了、接線卻沒把它變成命中;訊息只說打不開,使用者不知道是簽章造成的。"""
    import gzip
    import shlex
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    tok, root = _ss_tok(), _ss_repo("block")
    line = f'k = "{tok}"\n'.encode()
    hides = _ssa_zip_hides(tok)
    files = {f"h{n:02}.gz": gzip.compress(data) for n, (_w, data, _y) in enumerate(hides)}
    files["note.gz"] = gzip.compress(_ssa_zip_raw([{"name": b"a.txt", "body": b"ok\n"}], note=line))
    files["item.gz"] = gzip.compress(_ssa_zip_raw([{"name": b"a.txt", "body": b"ok\n", "note": line}]))
    files["ok.gz"] = gzip.compress(_ssa_zip_raw([{"name": b"a.txt", "body": b"ok\n", "note": b"fine"}], note=b"fine"))
    _ss_commit(root, files, "parts")
    hits = _ssm_json(root, real=True)[2]
    by = {f.split("!")[0]: r for f, _n, r, _c in hits}
    check("S18 每一段各藏一把的都擋下", all(by.get(f"h{n:02}.gz") == "lumos-unscannable-archive" for n in range(len(hides))), str([hides[n][0] for n in range(len(hides)) if f"h{n:02}.gz" not in by]))
    check("S17 兩種註解裡的金鑰報成金鑰、乾淨的不報", by.get("note.gz") == by.get("item.gz") == "github-pat" and "ok.gz" not in by, str(by)[:400])
    root = _ss_repo("block")
    _ss_commit(root, {"app.apk": next(d for w, d, _y in hides if w == "Android 簽章區")}, "apk")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    cmds = [shlex.split(ln) for ln in out.splitlines() if ln.strip().startswith("lumos lint-waive")]
    check("S18 簽過章的安裝檔 → 擋、講明是簽章區證明不了、只給這一筆的放行指令", rc == 1 and "簽章區證明不了沒藏東西" in out and len(cmds) == 1 and cmds[0][2].startswith("secret:") and tok not in out, f"{rc} {out[-900:]}")
    if cmds:
        a = cmds[0]
        wrc, wout = _ss_waive(root, a[2], rule=a[a.index("--rule") + 1], file_rel=a[a.index("--file") + 1])
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S33 照貼那一行 → 放得掉", wrc == 0 and rc == 0, f"{wrc} {rc} {wout[-200:]} {out[-300:]}")


def _ssa_tar_head(typ, body=b"", pad=b"", name="h"):
    """一個 tar 標頭加內容,補齊用的那一段放 pad。"""
    import tarfile
    ti = tarfile.TarInfo(name)
    ti.type, ti.size = typ, len(body)
    return ti.tobuf(tarfile.USTAR_FORMAT) + body + pad.ljust(-len(body) % 512, b"\0")


def _ssa_tar_hides(tok):
    """每一種區塊裡各藏一把的 tar → [(說法, tar 位元組, 原因裡要有的字)]。藏的壓過,把整支當文字看也看不到。"""
    import tarfile
    k, end = b"\0" + _ssa_packed(tok), bytes(10240)
    a, z, rec = _ssa_tar_head(b"0", b"alpha\n", name="a.txt"), _ssa_tar_head(b"0", b"z\n", name="z.txt"), b"12 aa=bbbbb\n"
    pads = [("檔案", _ssa_tar_head(b"0", b"alpha\n", k)), ("單一檔的延伸標頭", _ssa_tar_head(b"x", rec, k) + a), ("長檔名", _ssa_tar_head(b"L", b"long\0", k) + a),
            ("長連結名", _ssa_tar_head(b"K", b"long\0", k) + _ssa_tar_head(b"2")), ("整包共用的標頭", _ssa_tar_head(b"g", rec, k) + a),
            ("兩個延伸標頭的前一個", _ssa_tar_head(b"g", rec, k) + _ssa_tar_head(b"x", rec) + a)]
    out = [(f"{what}後面的補白({where})", raw, "補齊") for what, one in pads for where, raw in (("最前面", one + z + end), ("中間", z + one + z + end), ("最後", z + one + end))]
    sparse = lambda extra, body: _ssa_tar([("s", body, {"pax_headers": extra}), ("z", b"z\n")])         # noqa: E731
    v1 = {"GNU.sparse.major": "1", "GNU.sparse.minor": "0", "GNU.sparse.name": "s", "GNU.sparse.realsize": "3"}
    out += [("稀疏檔的對照表指到檔案大小之外", sparse({"GNU.sparse.map": f"0,{len(k)}", "GNU.sparse.size": "0"}, k), "稀疏檔"),
            ("稀疏檔對照表那一塊的空白", sparse(v1, (b"1\n0\n3\n" + k).ljust(512, b"\0") + b"ok\n"), "稀疏檔"),
            ("正常的稀疏檔也證明不了", sparse(v1, b"1\n0\n3\n".ljust(512, b"\0") + b"ok\n"), "稀疏檔")]
    odd = [("沒看過的種類", b"Q"), ("連續檔", tarfile.CONTTYPE), ("管道", tarfile.FIFOTYPE), ("字元裝置", tarfile.CHRTYPE), ("區塊裝置", tarfile.BLKTYPE),
           ("Solaris 的延伸標頭", tarfile.SOLARIS_XHDTYPE), ("磁帶卷名", b"V"), ("資料夾內容清單", b"D")]
    out += [(f"{what}({where})", raw, "認不得") for what, t in odd for one in (_ssa_tar_head(t) + (a if t == tarfile.SOLARIS_XHDTYPE else b""),) for where, raw in (("最前面", one + z + end), ("中間", z + one + z + end))]
    return out


def t_secret_scan_tar_every_block():
    """[S18] tar 的每一個 512 區塊都要認得:補白藏東西、稀疏檔、表上沒有的項目種類 → 掃不了、講得出是哪一種,單獨一支與包在 gz、zip 裡都一樣;正常的檔(剛好整塊、空檔、連結、資料夾、共用標頭)照開。
    應抓到的錯:補齊用的 511 個位元組、稀疏檔的對照表放得下金鑰,包成 tar.gz 就沒有人看到,卻說看完。"""
    import gzip
    import tarfile
    tok = _ss_tok()
    for what, raw, why in _ssa_tar_hides(tok):
        for how, d in (("單獨", raw), ("包在 gz 裡", gzip.compress(raw)), ("包在 zip 裡", _ssa_zip([("in.tar", raw)]))):
            got = _ssa_open(d)
            check(f"{what}({how})→ 掃不了、講得出「{why}」", isinstance(got, str) and why in got and tok not in got, str(got)[:200])
    for fmt in (tarfile.USTAR_FORMAT, tarfile.GNU_FORMAT, tarfile.PAX_FORMAT):
        ents = [("d", b"", {"type": tarfile.DIRTYPE}), ("full", b"x" * 1024), ("empty", b""), ("one", b"y" * 513), ("ln", b"", {"type": tarfile.SYMTYPE, "linkname": "one"}),
                ("hd", b"", {"type": tarfile.LNKTYPE, "linkname": "one"}), ("d/" * 45 + "é", b"q")]
        got = _ssa_open(_ssa_tar(ents, fmt))
        check(f"格式 {fmt} 的正常檔 → 照開", isinstance(got, dict) and got.get("x.bin!one") == [b"y" * 513] and got.get("x.bin!hd") == [b"one"] and got.get("x.bin!" + "d/" * 45 + "é") == [b"q"], str(got)[:200])
    import io
    g = _ssg_mod()
    try:
        got = g._tar_pad(io.BytesIO(bytes(2048)), 1024, -1024)
    except g.Unscannable as e:
        got = str(e)
    check("長度是負的 → 掃不了(標準庫會先擋;這裡再擋一次,不然會一直走回同一塊)", "補齊" in str(got), str(got))
    good = _ssa_open(_ssa_tar_head(b"g", b"12 aa=bbbbb\n") + _ssa_tar_head(b"0", b"ok\n", name="a") + bytes(1024))
    check("共用標頭、最短的結尾 → 照開", isinstance(good, dict) and good.get("x.bin!a") == [b"ok\n"], str(good)[:200])


def t_secret_scan_tar_head_text():
    """[S17] 延伸標頭(單一檔與整包共用的)、長檔名裡的字當文字看,包在 gz 裡也看得到:藏假金鑰 → 擋、不印本體;夾空位元組的(macOS 的檔案屬性)不擋、不多一行提醒。真工具。
    應抓到的錯:標頭裡的註解放得下約 1 MiB,壓縮過就沒人看到;或把空位元組當成看不懂的檔。"""
    import gzip
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    tok, root = _ss_tok(), _ss_repo("block")
    a, end = _ssa_tar_head(b"0", b"ok\n", name="a.txt"), bytes(1024)

    def rec(value):
        body = b" comment=" + value + b"\n"
        n = next(n for n in range(len(body), len(body) + 9) if len(str(n)) + len(body) == n)
        return str(n).encode() + body
    _ss_commit(root, {"ok.tgz": gzip.compress(_ssa_tar_head(b"x", rec(b"fine\0\1\2bin")) + a + end)}, "clean")
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("乾淨的 → 0、沒有多的提醒", rc == 0 and "NUL" not in out and "1 支壓縮檔也打開看了" in out, f"{rc} {out[-500:]}")
    line = f'k = "{tok}"'.encode()
    bad = {"x.tgz": _ssa_tar_head(b"x", rec(line)), "g.tgz": _ssa_tar_head(b"g", rec(line)), "nul.tgz": _ssa_tar_head(b"x", rec(b"a\0" + line)), "l.tgz": _ssa_tar_head(b"L", b"long\0" + line)}
    _ss_commit(root, {k: gzip.compress(v + a + end) for k, v in bad.items()}, "key")
    hits = _ssm_json(root, real=True)[2]
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("四種各報一筆、指到那支壓縮檔的標頭、不印本體", rc == 1 and sorted((h[0], h[2]) for h in hits) == sorted((k + "!(tar 標頭)", "github-pat") for k in bad) and tok not in out, f"{rc} {str(hits)[:500]}")


def t_secret_scan_head_text_not_opened():
    """[S44] 合成出來的標頭文字、註解剛好長得像壓縮檔(第 257 個字是 ustar,或開頭是 gz 記號)→ 當文字看,不再拿去打開,正常檔照開。
    應抓到的錯:路徑長度剛好對上的 tar 被說成解不開。"""
    import tarfile
    long = "d/" * 128 + "x" + "ustar" + "y" * 10
    got = _ssa_open(_ssa_tar([(long, b"ok\n")], tarfile.GNU_FORMAT))
    check("長路徑裡的 ustar 剛好在第 257 個位元組 → 照開、路徑也交出去", isinstance(got, dict) and got.get("x.bin!" + long) == [b"ok\n"] and long.encode() in got["x.bin!(tar 標頭)"][0], str(got)[:200])
    got = _ssa_open(_ssa_tar_head(b"L", b"\x1f\x8bname\0") + _ssa_tar_head(b"0", b"ok\n") + bytes(1024))
    check("長檔名開頭是 gz 記號 → 照開", isinstance(got, dict) and len(got) == 2, str(got)[:200])
    got = _ssa_open(_ssa_zip_raw([{"name": b"a.txt", "body": b"ok\n"}], note=b"n" * 257 + b"ustar"))
    check("zip 的註解也一樣 → 照開", isinstance(got, dict) and got.get("x.bin!a.txt") == [b"ok\n"] and got["x.bin!(zip 註解)"][0].startswith(b"nnn"), str(got)[:200])
