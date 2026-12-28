severity: major

## F1 pax 共用欄位的 1,000 上限要等整串延伸標頭解析完才檢查,小檔仍能吃掉數 GB 記憶體
severity: major
blocking: 是
引句:「                if len(t.pax_headers) > _TAR_KEYS:」
依據: repro: `python3.14 -I -B paxmulti.py`(在我自己的臨時目錄跑;腳本要點與輸出如下)
```
腳本:3 個全域標頭('g')各放 60,000 個不重複欄位(每個都小於 1 MiB),接 300 個擴充標頭('x',各只有 "6 a=b\n"),再接一個空檔;gzip 後交給 guard.unpack
輸出:
tar bytes 2830848
Unscannable tar 整包共用的延伸標頭超過 1,000 個欄位
size_in=427112 sec=16.4 maxrss_MB=2187
(1 個 'g'、60,000 欄位、300 個 'x':輸入 143,260 位元組,maxrss 630 MB)
```
敘述:
- 標準庫的 `_proc_pax` 遇到每個 `x` 標頭都把目前的共用欄位整份 `copy()`,然後遞迴讀下一個標頭。
- 整條遞迴走完,`for m in t` 才拿到第一個項目,第 220 行的檢查這時才跑得到。
- 峰值記憶體大約是「欄位數 × 連續 x 標頭數」。`_TarReader` 只限制單一標頭的大小,`t.members = []` 也擋不到這一段。
- 結果仍是「掃不了」,但記憶體已經先用掉了。這正是修補第 3 條與證據包 py-memory「satisfied」宣稱擋住的事。
- 在讀標頭的過程中就要擋,例如在 `_TarReader` 累計延伸標頭的總位元組數,超過就停。

歸因:有證據的原有漏查。同一腳本換成 c43307b1f 版,20,000 欄位配 300 個 x:舊版 155 MB 並回傳 items 1,新版 154 MB 並回 Unscannable。記憶體沒有改善,只多了事後拒絕。

## F2 壓縮檔裡的長檔名截短漏了 gz、xz 那一層,放行指令仍長達 6 萬字
severity: major
blocking: 是
引句:「        full = f"{label}!{_shown(name)}"」
依據: repro: zip 裡放一個 `"x"*60000+".gz"`,gz 內容是執行時組出的假憑證;開臨時 repo、gate 設 block,跑 `lumos secret-scan --diff <base>..HEAD`
```
rc=1
每行字數:開頭內容
312: 擋下:秘密掃描——…裡有 1 筆命中還沒放行(…1 支壓縮檔也打開看了)…
380:   - a.zip!xxxxxxxx…
60883:       lumos lint-waive secret:feae:a491:ea9a:a830 --rule github-pat --file 'a.zip!xxxxxxxx…
```
敘述:
- `_inner` 把項目名字截短後當 label,但交給 `_store` 的 rel 仍是原名。
- 原名以 `.gz` 或 `.xz` 結尾時走 `open()` 的 else 分支(`scripts/leak_scan_guard.py:178`),`_bare(base)` 沒過 `_shown`,整串又接回名字裡。
- 計劃寫「裡面的檔名超過 1,000 個字時,回報與指紋用頭、短雜湊、尾」,S41 的測試也要求放行指令不超過幾千字;這個輸入兩條都不成立。
- 影響限於輸出被灌爆。要特製長檔名才碰得到。
- `t_secret_scan_archive_long_names` 只測直接項目,沒測 gz 套在 zip 裡。
- 修法是第 178 行改用 `_shown(_bare(base))`。

歸因:有證據的原有漏查(修補沒蓋到)。同一輸入直接呼叫 `unpack`:舊版最長名字 120,010 字,新版 60,775 字。

## F3 GNU 1.0 稀疏表寫在資料區,不受 1 MiB 上限管,未壓縮的 tar 可吃掉數 GB
severity: minor
blocking: 否
引句:「_TAR_HEAD = 1 << 20     # tar 一個延伸標頭最大多少」
依據: repro: pax 標頭帶 `GNU.sparse.major=1`、`minor=0`,檔案資料區是 "4000000\n" 加 800 萬行 "0\n",直接交 `guard.unpack(…,"a.tar",…)`
```
tar bytes 16003072
items 1 maxname 7
size_in=16003072 sec=10.8 maxrss_MB=945
```
敘述:
- `_proc_gnusparse_10` 每次只讀 512 位元組,`_TarReader` 放行,但它把所有數字累成清單再配成 tuple。
- 頂層的 `.tar` 上限是 128 MiB,線性外推約 7 到 8 GB(外推,沒實跑)。
- 包在 gz 裡時受 800 萬行上限管,實測 3,200 萬位元組的那支直接被行數上限擋掉;200 萬對的那支是 7,919 位元組輸入、477 MB。

歸因:有證據的原有漏查。同一輸入舊版 974 MB、新版 945 MB。

## F4 xz 讀來源檔時的系統讀取錯誤仍被說成檔案壞掉
severity: minor
blocking: 否
引句:「★只有這台機器自己出事(記憶體不夠;系統回報的讀寫失敗,例如磁碟滿)原樣往外丟★」
依據: repro: 來源檔物件第 3 次 `read` 丟 `OSError(EIO)`,呼叫 `guard.unpack(F, "a.xz", spool, …, lumos._ss_xz)`
```
Unscannable xz 解不開(截斷、壞掉、後面接了別的東西,或解壓要的記憶體太大)
```
敘述:
- `_evidence_xz_stream` 的 `except` 含 `OSError`(`scripts/lumos:49463`),讀來源的錯誤在那裡變成回傳 False。
- `o.host` 只記 `spool.write` 的錯,所以這次會給出放行指令。
- 只有超過讀取上限、從暫存檔讀的頂層 xz 走得到,實務上很少見。

歸因:有證據的原有漏查(依讀碼:舊版 `unpack` 完全沒有往外丟系統錯誤的分支;沒另跑舊版)。

## F5 重做合併後那次 diff-tree 的寫檔錯誤仍印「內部錯誤」
severity: minor
blocking: 否
引句:「    except (OSError, guard.BoxWriteFailed) as e:」
依據: file: `scripts/lumos:73386`
敘述:
- `_ss_redo` 的 `try` 只包住 `guard.redo_merges`。
- 之後 `box.git(["diff-tree", …])` 會先寫 `box-in`;這裡磁碟滿時,`OSError` 一路到 `_ss_scan` 的總接手,印「lumos 內部錯誤(OSError)」,沒有叫人看磁碟。
- 重做過程中的 `MemoryError` 同樣沒被接。
- 判定仍是沒掃,不會放行。

歸因:未判定(只讀碼,沒跑兩版)。

## 十條修補逐條
| 條 | 結果 | 依據 |
|---|---|---|
| 1 分批誤報舊私鑰 | 路徑成立:先算 `touched`,再放窗口 | 讀碼;`t_secret_scan_batches` 7 passed |
| 2 `PKI/` 開頭的 tar | 成立:判斷與打開共用 `is_archive` | 讀碼 |
| 3 tar 記憶體 | **不完整**:F1、F3 | 實跑 |
| 4 機器出事當沒掃 | 主路徑成立,xz 讀取有漏:F4 | 讀碼與實跑 |
| 5 工具留家目錄 | 成立 | `t_secret_scan_second_tool_home` 2 passed |
| 6 改寫那筆提交 | 成立;搜「重新打包」沒有相關殘留 | grep |
| 7 共用 git 函式 | 成立 | 讀碼 |
| 8 寫不進倉庫的訊息 | 主路徑成立,有漏:F5 | 讀碼 |
| 9 合併裡的符號連結 | 成立 | `t_secret_scan_merge_symlink_waivable` 2 passed |
| 10 長檔名 | **不完整**:F2 | 實跑 |

沒驗到:
- 沒有逐支跑新增的其他測試,也沒做改壞驗證。
- 第 1、2、7 條沒有另外跑修前版本做行為對照。
- git 2.32 以下時,掃描工具叫的 git 是否會讀到使用者設定,沒驗。

## 固定席節點
- **secret-scan(家)**:F1、F2 與它宣稱的「掃不了就擋、訊息可用」有關。判定方向沒有被破壞(仍然擋)。
- **lumos-cli-read(search 濾網合約)**:不影響,這次沒動 search。
- **測試假綠形態**:不影響合約;F2 是測試現場沒走到 gz 分支的例子。
- **guard-kill、design-loop、bound-tests-gate、pitfalls-code-loop**:不影響,`scripts/lumos` 的改動都在 `_ss_` 範圍。
- **殘留問答**:沒有。這包差異沒改 `governance/residual-index.json`;固定席筆記說新增殘留算不出來,治理帳新增行裡我沒看到 residual-ask。

## 證據包
誤報: Edef9b72d44df, E46e3d2635e96, E504761dadf81, E3fb9f52753d7, Ed32a372287b7, Ef16095c12fb9, Eca7caeab1070, E47f12d3812c9, Edf397c39a6cf, Eb7fce258de7f, E1ae4a2be9751, E568df5d6c25a, Ed93ba90fb3ad 理由:這些行不是函式呼叫、就是在 `with` 裡;唯一長開的批次檔由 `close()` 在 `finally` 收掉。

棧別題:
- Efd5da2dd1c6e、E876b46d7022a、Ec13ee3166176(事件迴圈、外呼、平行):同意表態為不適用。
- Ef346573f6e5f(熱路徑):分批測試通過。
- Eec3e726527a6(記憶體):表態「satisfied」不成立,見 F1、F3。

我的臨時目錄已用指定的字面指令刪除;repo 的 `git status` 跟開始時一樣。

模型識別碼 claude-sonnet-5-6。總結:十條修補多數成立,但 tar 記憶體上限擋得太晚、長檔名截短漏了 gz/xz 那一層,另有三個小漏洞。
