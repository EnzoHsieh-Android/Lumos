severity: major

## F1 tar 的三道限制擋不住稀疏檔對照表與巢狀延伸標頭,幾十 KB 的檔仍吃掉 700 MB 到 1.8 GB
severity: major
blocking: 是
引句:「_TAR_HEAD = 1 << 20     # tar 一個延伸標頭最大多少(標準庫整塊讀進記憶體、自己不設限;Go 的標準庫為同一個問題也訂 1 MiB)」
依據: repro: `python3.14 -B mem.py <種類> <大小> scripts/leak_scan_guard.py`。腳本在我的臨時目錄,已刪,做法見下。
```
oldsparse 63(GNU 舊式稀疏,延伸區塊一路串)  tar.gz 309 KB → items=1  7.3s   最長兩次 late() 間隔 5.5s   peakRSS 591 MB
sparse10 15(PAX 稀疏 1.0,對照表在資料區)    tar.gz  15 KB → items=1  6.6s   間隔 5.6s    peakRSS 880 MB
sparse10 32(同上,沒壓縮的 tar)              tar     32 MB → items=1  15.7s  間隔 12.9s   peakRSS 1814 MB
paxchain 35(35 個連續的 x 標頭,各約 1 MiB)  tar.gz  55 KB → items=1  11.8s  間隔 11.8s   peakRSS 735 MB
(未解包前基準 15–18 MB;機器負載 60–105,秒數偏高)
```
做法(都用 `tarfile.TarInfo(...).tobuf(USTAR_FORMAT)` 手組標頭):
- **oldsparse**:型別 `GNUTYPE_SPARSE`,`isextended` 位元組設 1,後面接一串 512 位元組區塊。每塊 21 組非零的(位移, 長度),最後一塊旗標清 0。
- **sparse10**:一個 `x` 標頭帶 `GNU.sparse.major=1`、`minor=0`、`realsize=10`。下一個檔的資料是「組數」加一長串 `5\n`。
- **paxchain**:同一個約 1 MiB、內容全是 `5 a=\n` 的 `x` 標頭連放 35 次,再接一個空檔。

壞在三處:
- **稀疏檔對照表**:標準庫的 `_proc_sparse` 每次只讀 512 位元組,`_proc_gnusparse_10` 也是一塊一塊讀。`_TarReader` 的 1 MiB 上限永遠碰不到,清單卻一直長。
- **連續的延伸標頭**:`_proc_pax` 會遞迴讀下一個標頭,每一層都留著自己的 `buf` 與 `raw_headers`。每一個都不到 1 MiB,但疊在一起。
- **1,000 個欄位的檢查**:它只看整包共用的 `t.pax_headers`,而且要等一個項目讀完才看,`x` 標頭完全不受限。

這些都發生在單一次 `next()` 裡,`late()` 插不進去,時間上限停不了它。上面四個案例最後都回 `items=1`,沒有當成掃不了。沒壓縮的 tar 上限是 128 MiB,照 32 MB 那筆線性推估約 7 GB(推估,沒量)。

計劃寫這道限制是因為「很小的檔就能吃掉上 GB 記憶體」,這一類並沒有被關掉。固定席的表態 `py-memory satisfied` 因此不成立。

歸因:有證據的原有漏查(修補第 3 條沒修完)。同一腳本換成 `git show c43307b1f:scripts/leak_scan_guard.py`:sparse10 15 是 871 MB、oldsparse 63 是 592 MB、paxchain 35 是 759 MB,三個都是 `items=1`。修後結果相同。

## F2 寫批次檔時磁碟滿,收尾的 close 蓋掉原本的訊息,畫面只剩「內部錯誤(OSError)」
severity: minor
blocking: 否
引句:「except (OSError, MemoryError, guard.BoxWriteFailed) as e:」
依據: repro: 一個小專案,一筆提交放假權杖,一筆放 5 支 tar.gz(各 1,100 個約 3 KB 的檔)。用 `ulimit -S -f 10000` 模擬寫不下,跑 `lumos secret-scan --diff <base>..HEAD`。
```
提醒:這次另外沒掃完,下面不一定是全部:lumos 內部錯誤(OSError)
```
直接呼叫 `Batches`,檔案上限 1 MiB:
```
write raised: File too large
what the caller receives: OSError [Errno 27] File too large
```
`_SsSecond.run` 的 `except` 已經把錯誤轉成「寫不進一次性倉庫…看磁碟」。接著 `finally` 裡的 `batches.close()` 要把緩衝區剩下的資料寫出去,又失敗一次,新的 `OSError` 蓋掉了那個訊息。最外層的 `except Exception` 於是印「內部錯誤」。

有緩衝殘留才會這樣,小檔多時就會。大檔直接寫出的那種(5 支各一個 3 MB 檔),我實跑看到的是正確訊息。

仍然會擋、先抓到的命中照列、暫存資料夾有收掉,只是沒告訴使用者去清磁碟。修補第 4、8 條宣稱的「講清楚」在這條路上沒做到。`t_secret_scan_merge_box_write_fails` 是讓 `fast-import` 回 1,走不到這裡。

歸因:有證據的原有漏查。`close.py` 對 c43307b1f 與 HEAD 兩版輸出相同,都是呼叫端收到 `OSError`。

## 鏡頭四題的結果
1. **tar 限制**:見 F1。宣稱的案例有效,同一腳本在修前與修後的結果:

   | 案例 | 修前 | 修後 |
   |---|---|---|
   | 2 MiB 的 PAX 值、GNU 長檔名、長連結 | `items=1` | 掃不了 |
   | 共用欄位 1,001 個 | `items=1` | 掃不了 |
   | 1,000 個共用欄位配 9,990 個檔,峰值記憶體 | 354 MB | 71 MB |
   | 3,000 個約 5,000 字檔名的連結,峰值記憶體 | 359 MB | 79 MB |

2. **離開路徑**:我把 `TMPDIR` 指到空目錄,跑完寫入失敗的案例後沒有殘留。讀程式看,大檔的 `git cat-file` 在交出內容前就已等完。訊息是「沒掃完」,不是乾淨或檔案壞掉,缺陷只有 F2。記憶體不夠與子程序被訊號中止沒有實跑。
3. **分批改成先算位置**:`_ss_ml_plan` 只是把原本就在迴圈前做的 `touch` 拆出來,記憶體與時間沒有變化(讀程式判定,沒量)。
4. **補讀符號連結**:每批最多呼叫一次 `_read_links`,不是每筆命中一次。它只走有命中的替身提交的檔案清單,只讀還沒讀過的物件,上千筆命中不會重讀整份清單(讀程式判定,沒量)。

沒驗到:修補第 1、2、5、6、7、9、10 條的行為(不在資源鏡頭內),也沒有跑 repo 的測試。

## 固定席與證據包
- **固定席**:`secret-scan` 這篇受 F1、F2 影響的是記憶體與訊息,沒看到列出的合約被破壞。其餘有合約的幾篇(search 濾網、guard kill、測試假綠、design-loop、bound-tests),這次程式改動只落在 `_ss_` 與把關模組,不影響。
- **殘留**:修補的檔案清單裡沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,所以我沒看到新增的殘留要逐條回答。
- 誤報: Edef9b72d44df, E46e3d2635e96, E504761dadf81, E3fb9f52753d7, Ed32a372287b7, Ef16095c12fb9, Eca7caeab1070, E47f12d3812c9, Eb7fce258de7f, E1ae4a2be9751, E568df5d6c25a, Ed93ba90fb3ad 理由:指到的是 `with` 開檔、遞迴呼叫或函式定義,沒有資源漏關。
- Edf397c39a6cf:`Batches.fh` 有 `close` 收,不是漏關;但 `close` 本身會丟例外,見 F2。
- Eec3e726527a6(記憶體):成立,見 F1。
- 誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Ec13ee3166176 理由:沒有事件迴圈與新增併行,外部程序都帶截止時間,熱路徑沒找到具體問題。

臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/資源-sonnet` 已刪,repo 沒改動。

claude-sonnet-5-6:tar 的新上限擋得住它列出的案例,但稀疏檔對照表與連續延伸標頭仍能讓很小的檔吃掉近 1 GB 以上記憶體。
