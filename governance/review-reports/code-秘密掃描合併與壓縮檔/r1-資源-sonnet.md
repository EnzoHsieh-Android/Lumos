severity: major

## F1 tar 的全域延伸標頭讓記憶體跟「項目數 × 標頭鍵數」一起長,現有上限擋不住
severity: major
blocking: 是
引句:「with tarfile.open(fileobj=fh, mode="r:") as t:」
依據: repro: 直接呼叫 `leak_scan_guard.unpack`。壓縮檔是一個 `XGLTYPE` 全域標頭(N 個 `k000000=v` 紀錄)接 M 個空檔,再 gzip。量 `ru_maxrss`。
```
tar.gz bytes 18560  tar bytes 1051648    (N=2000,M=2000)   items 2000  secs 0.6  peakRSS MB 145
tar.gz bytes 36756  tar bytes 2101760    (N=4000,M=4000)   items 4000  secs 2.0  peakRSS MB 465
tar.gz bytes 238368 tar bytes 1455616    (N=100000,M=300)  items 300   secs 4.0  peakRSS MB 1160
(對照 N=10,M=2000:peakRSS MB 23)
```
- **原因:** 標準庫的 `_apply_pax_info` 給每個項目做一份 `pax_headers.copy()`,而 `TarFile.members` 把每個項目都留著,所以記憶體是 N × M。
- **上限為何沒用:** `ARC_BYTES`、`ARC_ITEMS`、`_TAR_MAX` 三道各自都沒超過,`late()` 只限時間、不限記憶體。
- **推算(未實跑):** N=100000、M=10000 時 tar 約 6 MB,仍在所有上限內,記憶體線性推到三十幾 GB。60 秒的預算內就能吃掉十幾 GB,推送的機器或雲端那一步會被撐爆。
- **前提:** 要有人特地做出這種檔,一般工具打包不會產生幾萬個全域鍵。依單人使用的威脅模型,編排者可以考慮附理由接受。
- **修法方向:** 打開時看到全域標頭或鍵數超過上限就丟 `Unscannable`,或每讀一個項目就清掉 `t.members`。清 `members` 之後每份 `copy` 才會放掉。

## F2 磁碟滿或記憶體不足被說成「壓縮檔壞了」,而且給得出永久放行指令
severity: major
blocking: 是
引句:「except Exception as e:      # 見上面那段;原文可能帶檔案內容,只講種類」
依據: repro: 給 `unpack` 一個 `write` 會丟 `OSError(ENOSPC)` 的 spool,餵一支完好的 gz
```
Unscannable 解不開,檔案可能截斷或壞掉(OSError)
```
- **路徑:** `_Opener._store` 的 `self.spool.write(piece)` 失敗,被 `unpack` 的萬用 `except` 轉成 `Unscannable`。`_SsSecond._archives` 再把它做成 `lumos-unscannable-archive` 命中,起訖行是 0。指紋只看規則、檔名與物件編號,所以放得掉。
- **xz 同樣中:** `sink` 丟的 `OSError` 在 `_evidence_xz_stream` 裡被吃成 `False`,訊息變成「xz 解不開」。
- **後果:** spool 每支壓縮檔都清空一次。磁碟快滿時可能只有大的那支寫失敗,後面照常跑完。使用者看到「檔壞了」並照指令放行,那份內容之後永遠不會再打開。
- **對照:** 同樣是寫暫存失敗,`Batches` 那邊會正確報「寫不進一次性倉庫……磁碟滿了沒有」並判沒掃。
- **修法方向:** `OSError`(至少 spool 寫入的那一段)與 `MemoryError` 往外丟,走沒掃那條。

## F3 暫存資料夾的磁碟用量沒有上限
severity: minor
blocking: 否
引句:「shutil.copyfileobj(pipe, fh, _SS_TOUCH_CHUNK)」
依據: file: `scripts/lumos:73396`
- **大壓縮檔:** 超過讀取上限的壓縮檔整支串流到 `arc` 暫存檔,沒有大小上限。幾 GB 的 zip 或 gz blob 會整份落地,之後才可能被解開上限拒絕。
- **一次性倉庫:** `batch` 檔每批覆寫,但 `fast-import` 寫進 `box/objects` 的物件到整趟結束才刪。分批只限住單批,總量是所有壓縮檔解開內容壓縮後的加總(每支最多 64 MiB)。
- **實際的界:** 只靠時間預算。這一條是讀程式得出的,沒有實量用量。

## 沒列為發現的查核結果
- **清理:** `_ss_workdir` 的 `finally` 會刪整個暫存資料夾,含 box、spool、arc、batch。新開的 git 走 `_ss_git_stream`,有登記,逾時與例外都收整個程序群組。我沒有實際送訊號測 Ctrl-C 或 SIGTERM。被 SIGKILL 時會殘留,計劃已列為限制。
- **截止時間:** 合併重做、分批、解壓、放檔名探針的迴圈都看得到截止時間。合併很多時逾時,以及大檔來不及認是不是壓縮檔,計劃〈照實講的限制〉已列,不重報。
- **zip:** 中央目錄在數項目上限之前就整份讀完。30 萬個項目(zip 25 MB)實量峰值 189 MB、1.0 秒,之後正確擋下,不列。

## 圖譜與證據包
- **圖譜:** 這次派工沒附固定席筆記,沒有可逐條判的項目。
- 誤報: E6abc85572530, Ee0ae6b47a537, E116ac14d1678, E5b998905b84d, Ebab2f7b2186e, E514dc636a16b, Eff3526d1dd11, Eef2165b690e6, E6b431b73f293, E8170c37f1cfb, E6747f1a545e5, E1ac4793ac8c0, E267c14cc8833 理由:檔案把手都由 `with` 或 `Batches.close` 的 `finally` 收掉,整份讀進記憶體的地方受 `ARC_BYTES` 限制。`tarfile.open` 那一行的記憶體問題另見 F1,不是把手沒關。
- **棧別題:** `py-memory`(Eec3e726527a6)為真,對應 F1。`py-eventloop`(Efd5da2dd1c6e)與 `py-parallel`(Ec13ee3166176)不適用,這段沒有事件迴圈,併發類判範圍外。`py-external`(E876b46d7022a)的外呼都帶截止時間。`py-hotpath`(Ef346573f6e5f)沒找到新的二次方熱點。

我沒有跑任何測試函式,也沒有用真的 gitleaks 做端到端;開跑時機器負載在 34 到 60 之間。我的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/資源-sonnet` 已刪。

claude-sonnet-5-6:清理與截止時間大致接得住,要處理的是 tar 全域標頭的記憶體放大,以及環境故障被當成可放行的壞檔。
