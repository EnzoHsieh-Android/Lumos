severity: major

## F1 很小的 tar.gz 靠「整包共用欄位」跨項目累積,仍吃掉約 290 MB,而且照開放行
severity: major
blocking: 是
引句:「大標頭、一長串小標頭、稀疏檔的對照表都從這裡過(Go 的標準庫把延伸標頭與稀疏檔對照表都限在 1 MiB)」
依據: repro: 下面這支(在臨時目錄用 `python3.14 -I -` 跑)
```
python3.14 -I - <<'EOF'
import sys, io, gzip, tarfile, tracemalloc, importlib.util
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location("g","/Users/enzo/orca/workspaces/lumos-toolchain/self-secret-scan/scripts/leak_scan_guard.py"); g=importlib.util.module_from_spec(s); s.loader.exec_module(g)
b=io.BytesIO()
for i in range(60):
    with tarfile.open(fileobj=(one:=io.BytesIO()), mode="w", format=tarfile.PAX_FORMAT, pax_headers={f"k{i}": "a"*1_000_000+"\U0001F600"}) as t: t.addfile(tarfile.TarInfo("f"))
    d=one.getvalue(); n=int(d[124:135],8); b.write(d[:512+(n+511)//512*512+512])
d=gzip.compress(b.getvalue()+bytes(10240))
tracemalloc.start(); r=g.unpack(io.BytesIO(d),"x",io.BytesIO(),lambda:False,None)
print(len(d), "bytes ->", len(r), "items, peak", tracemalloc.get_traced_memory()[1]>>20, "MB")
EOF
```
```
63691 bytes -> 60 items, peak 290 MB
```
歸因:有證據的原有漏查。我用 `git show 0aff1f393:scripts/leak_scan_guard.py` 載入修前版跑同一種輸入,峰值也是 290MB;修後 HEAD 一樣是 290MB。

- **走到哪:** 每個項目前面放一個 `g`(整包共用)延伸標頭,各帶一個不同的鍵、值約 1 MB。
- **為什麼過得了:** 每個項目的標頭都在 1 MiB 額度內,延伸標頭數是 1,遠低於 10。鍵數 60,遠低於 `_TAR_KEYS` 的 1,000。
- **壞在哪:** `t.pax_headers` 不會清,值一直累積。值裡有一個非 BMP 字元時,整個字串每字占 4 位元組。
- **結果:** 62 KB 的檔讓 lumos 自己吃到 290 MB,而且照開、不算掃不了。上限大約由解開後 64 MiB 這條決定。
- **跟上一輪的關係:** 這就是這次宣稱修掉的「很小的 tar 吃掉幾百 MB」同一個症狀。計劃寫「讀標頭有總額度」,但額度每個項目重設,累積下來的量沒人數。到不了上 GB。
- **修法方向:** 除了鍵數,也限 `t.pax_headers` 的值總長(例如合計 1 MiB)。

## F2 zip 目錄在 8 MiB 額度內、巢狀兩層時,25 KB 的檔吃到 184 MB
severity: minor
blocking: 否
引句:「_ZIP_HEAD = 8 << 20     # zip 整支的目錄:一萬個項目、每個約 800 位元組」
依據: repro: 內外兩支 zip 各有約 178,000 筆重複的目錄項(各略小於 8 MiB),內層放在外層第一個項目,整支再 gzip,然後呼叫 `guard.unpack`
```
input=0.025MB peak=184MB t=13.1s -> Unscannable: 裡面超過 10,000 個項目
```
歸因:有證據的原有漏查。修前版同一輸入是 `peak=184MB t=12.4s`。

- **原因:** `ZipFile()` 一建構就把整份目錄做成物件,之後才數 10,000 個項目的上限。外層的物件在打開內層時還活著,所以逐層疊加。
- **單層:** 170,000 筆是 80 MB。不壓縮地疊三層是 269 MB。
- **影響:** 最後有擋下,只是記憶體與時間比 `header_budget` 測試量到的大。
- **測試沒蓋到:** 測試只量了超過額度的那一側(180,000 筆),沒量剛好在額度內的。

## 上一輪的修補有沒有行為證據

| 宣稱 | 修復證據 | 結果 |
|---|---|---|
| 1 長檔名夾空字元 | 同一支 tar:修前回傳一個 `rel` 帶空字元的項目;修後是 `Unscannable: 裡面有壞掉的檔名`。`t_secret_scan_archive_long_names` 7 過 | 修好 |
| 2 標頭記憶體 | `t_secret_scan_archive_header_budget` 53 過、`t_secret_scan_archive_tar_headers` 18 過。宣稱的那幾種寫法擋住了 | **未修完,見 F1、F2** |
| 3 gz、xz 項目的長檔名 | 長檔名測試通過;我量到名字長 1,543 字,三層巢狀 2,312 字 | 成立 |
| 4 系統錯誤的分流 | `t_secret_scan_archive_host_trouble` 20 過、`t_secret_scan_merge_box_write_fails` 4 過。tar 讀到一半 EIO,修前修後都原樣往外丟 | 成立 |
| 5 淺層查詢逾時、補讀逾時 | `t_secret_scan_merge_late_keeps_reason` 3 過 | 成立(只有修後測試,沒另跑修前) |

## 相鄰路徑與邊界
以下是讀碼加抽測,沒發現回歸。

- **讀取器介面:** tarfile 與 zipfile 用到的 `read`、`seek`、`tell`、`seekable` 都有。xz 解壓只呼叫 `read`。
- **截短回傳:** 超過額度一定丟例外。檔案比額度短時,回傳內容跟原檔一樣,我沒找到把壞檔當好檔的路。
- **延伸標頭計數誤判:** 要同一個項目湊到超過 10 個 512 位元組的讀取才會誤擋,一般 tar 到不了。
- **正常檔:** 系統 tar(含延伸屬性、稀疏檔、長路徑)、`git archive` 的 tar 與 zip、10,000 個項目的 zip 都照開。12 MiB 的大內容由測試涵蓋。300 MB 的稀疏檔擋在「解開後超過 64 MiB」,是預期行為。
- **`_ss_redo`、`_found`:** 縮排改動後 `rc` 只在有值時才用到。命中先記下再補讀,逾時走外層的 `except`,沒指紋的會補上 `no_key`。
- **新測試:** 對修補點各有對應斷言。我沒有逐條做「改壞看會不會紅」。

## 沒驗到
- 沒有用真的 gitleaks 重跑端到端。
- 沒跑 zip64、npm 實際打包的 `.tgz`。
- `固定席筆記.txt` 列的合約(search 排除作廢節點、翻紅釘前置斷言、guard kill、處置閘、bound-tests):這次修補只改秘密掃描的路徑與它的測試、筆記,讀碼判不影響。
- 同一份寫「這次新增的殘留算不出來」,那幾道殘留逐條問答我沒有資料可答。

## 角色卡
- **be-api-compat:** 這次修補沒改指紋格式、放行檔或輸出欄位,只多了掃不了的情況與訊息。
- **be-authz:** 本機命令列工具,沒有端點,不適用。

## 證據包
- 誤報: E116ac14d1678, E3a24bd6b3f6c 理由:是 `self.open` 的遞迴呼叫與方法定義,不是開檔。
- 誤報: E0c7449766cf3, E85ba3d0ebf1e, E7fac3cc83fc3, Eaa048774fc35, E7187e4f9a49c, Ed08660965034, Ec033ab70169b, E537defdaaeea, Efcbc2f9ab8f1 理由:都在 `with` 裡。
- 誤報: E0b5776f216a0 理由:`o.open` 是遞迴打開壓縮檔的方法。
- 誤報: E3668b05fa93f 理由:長開的批次檔由 `close()` 在 `finally` 收掉。
- Eec3e726527a6(py-memory):表態的 `satisfied` 只部分成立,反例是 F1。
- Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Ec13ee3166176:這次修補沒有新增非同步、外呼或平行路徑,與修補無關。

我自己的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/正確性-sonnet` 已刪;repo 裡我沒有改任何檔。

claude-sonnet-5-6:上一輪兩條重大裡,空字元那條修好了;記憶體那條擋住了列出的寫法,但整包共用欄位跨項目累積仍能讓很小的 tar.gz 吃到約 290 MB。
