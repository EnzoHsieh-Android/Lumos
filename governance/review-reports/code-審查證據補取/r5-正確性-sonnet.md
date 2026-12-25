severity: major

## F1 Windows 上的復原會跳過每一份半截檔,接著刪掉記錄(be-api-compat 不適用)
severity: major
blocking: 是
引句:「if n in ids and p.is_file() and os.path.realpath(p) == os.path.join(top, n):      # 中間有捷徑的不寫:會寫到別的地方去」
file: `scripts/evidence_sparse.py:176`
依據: repro: python3.14 -c(ntpath 比對)
```
$ python3.14 -c 'import ntpath
top=r"C:\repo"; n="governance/review-reports/x/r1.md"
rp=ntpath.normpath(ntpath.join(top,n))   # ntpath.realpath 回傳反斜線形式
print(repr(rp)); print(repr(ntpath.join(top,n))); print(rp==ntpath.join(top,n))'
'C:\\repo\\governance\\review-reports\\x\\r1.md'
'C:\\repo\\governance/review-reports/x/r1.md'
False

# 載入模組,把它的 os.path.realpath 換成回反斜線、os.path.join 換成 ntpath.join;放一份半截檔與記錄,呼叫 recover()
修後:recover 成功 檔完整: False 磁碟大小 15 / 18 記錄還在: False
修前:recover 成功 檔完整: True  磁碟大小 18 / 18 記錄還在: False
```
1. 輸入:Windows 上補取寫到一半被中斷,磁碟上留下半截檔與「正在補」的記錄。README 有列 PowerShell 安裝,模組本身也處理了沒有 `fcntl` 的平台。
2. `n` 是 git 的寫法,用斜線。`os.path.join(top, n)` 在 Windows 保留這些斜線,`os.path.realpath(p)` 回的全是反斜線,所以每一份的比對都是假。
3. 每一份都被跳過,然後照樣走到 `note.unlink()`。這次指令放行,半截檔從此被當成完整的證據,之後不會再補。
4. 這違反 S23 與 S27,正是上一版要擋的那種壞法。CI 只在類 Unix 環境跑,S31 的測試抓不到。
5. 我沒有在真的 Windows 上跑,上面是用 `ntpath` 模擬路徑語意。
6. 修法方向:兩邊都先正規化再比,例如 `os.path.normpath(os.path.join(top, n))`。另外,因捷徑而跳過的檔目前也會連記錄一起刪掉,值得一併想清楚。

歸因:有證據的修復回歸(修前版本沒有這個比對,同一案例補得完整)。

## F2 開著換行轉換時,完整的檔也會被重寫;唯讀就擋下所有指令
severity: minor
blocking: 否
引句:「whole = self._whole(ids[n], p.read_bytes(), n)」
file: `scripts/evidence_sparse.py:177`
依據: repro: 開 `core.autocrlf=true`、取出完整的 CRLF 檔、`chmod 444`、寫入記錄、呼叫 `recover()`
```
修後:擋下: 上一次補取證據沒做完,寫到一半的檔補不完整:[Errno 13] Permission denied: '…/x/r1.md'
        排除之後再跑一次。 | 檔本來就完整: True
修前:recover 成功 檔完整: True 磁碟大小 20 / 20 記錄還在: False
```
1. 完整的 CRLF 檔雜湊跟版本庫的 LF 版不同,所以會往下讀原文。
2. CRLF 版的 `startswith(have)` 成立,`_whole` 回傳的內容跟磁碟上一模一樣,接著還是 `write_bytes`。
3. 檔是唯讀的話就丟 `PermissionError`,每支指令都擋下,訊息還說它只寫了一半。`Systems/審查證據補取` 寫的是只動開頭一段的檔。
4. 修法:`whole == have` 時不寫。

歸因:有證據的修復回歸。

## F3 有其他內容轉換時,半截檔認不出來,記錄照樣刪掉
severity: minor
blocking: 否
引句:「return next((w for w in (blob, blob.replace(b"\n", b"\r\n")) if w.startswith(have)), None)」
file: `scripts/evidence_sparse.py:191`
依據: repro: 版本庫那份是混合換行 `one\r\ntwo\nthree\n`,之後加上 `*.md text eol=crlf`,取出後截掉尾 3 個位元組,寫入記錄,呼叫 `recover()`
```
修後:recover 成功 檔完整: False 磁碟大小 14 / 17 記錄還在: False
修前:recover 成功 檔完整: True  磁碟大小 17 / 17 記錄還在: False
```
1. git 只把單獨的 LF 轉成 CRLF。這裡的整批 `replace` 會把原有的 CRLF 變成 `\r\r\n`,兩種寫法都對不上半截內容。
2. 半截檔被當成使用者改過的檔,記錄刪掉,之後不會再認出來。
3. `ident`、`working-tree-encoding`、smudge 過濾器(例如 LFS)照程式讀起來是同一類,這三種我沒有實跑。
4. 觸發條件要有明寫的屬性,所以列 minor。不跑過濾器是合理的取捨;至少可以讓 CRLF 的轉法跟 git 一致,並把這個限制寫進筆記。

歸因:有證據的修復回歸(修前用 `cat-file --filters`)。

## 三問

**① 上一輪的重大問題修好了嗎?**

- **e1(復原時會執行目錄自帶的轉換程式,索引鎖在時做不完):在 macOS 上已修好。** 我自寫同一案例跑兩版:
  - 修前:`rc 0 | 轉換程式被執行: True`。
  - 修後:`rc 0 | 轉換程式被執行: False`,半截檔內容完整。
  - `-k evsp_recover_runs` 4 條全過,其中含索引鎖還在的案例。
  - Windows 上因 F1,半截檔實際上沒有復原。
- **e3(唯讀或版本庫讀不到時要講明原因):** `-k evsp_undo` 5 條全過。修前行為我沒有另跑,歸因未判定。
- **e4、e5(兩支掛鉤講對原因):** `-k evsp_other` 2 條全過。修前沒跑新測試;從差異看,修前沒有認標記那段。

**② 修補處的正常、錯誤與相鄰路徑仍成立嗎?**

在 macOS 上,下列選例在修後版本都通過:

| `-k` 關鍵字 | 通過數 |
|---|---|
| `evsp_half` | 12 |
| `evsp_hook` | 5 |
| `evsp_broken` | 6 |
| `evsp_entry_no_git` | 2 |
| `evsp_block` | 5 |
| `evsp_unfetchable` | 25 |
| `evsp_same_result` | 73 |

另外試了「git 寫不進迴圈資料夾」:兩版都擋下,`S` 記號都保留,沒有出現缺檔被當成已刪的情形。例外是 F1 到 F3。

整組 `-k evsp` 我跑超過 5 分鐘,已停掉,沒有結果;其餘沒列到的案例未驗。

**③ 新發現在兩版的結果:** 見各條附的輸出,三條都是修前通過、修後失敗。

## 其他判讀

- **證據包:**
  - 誤報: Eaf7ca43ecd50 理由:併發類在這個 repo 範圍外。
  - 誤報: Eb0f892710d95 理由:靜態警告落在既有的檔案鎖輪詢,有 60 秒上限。
  - Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176 是通用提問,本次修補沒看到對應隱患。復原時逐份讀一份證據,記憶體沒有問題。
- **固定席筆記:**
  - 這次修補只動補取模組、兩支掛鉤與主程式的指紋常數和註解。
  - search 濾網、處置閘第五步、re-inject、guard kill 離開碼這幾條合約的程式路徑都沒被改到,判不影響。
- **角色卡:** be-api-compat 與 be-authz 沒有對上的發現;這次沒有改端點、欄位或權限。
- **暫存:**
  - 我的 `/tmp/lumos-seat-work/code-審查證據補取/正確性-sonnet` 已刪。
  - 被我停掉的那次整組測試,可能在系統暫存區留下 `gctl-*` 資料夾。我沒有記下路徑,所以沒刪,請編排者確認歸屬。

最高嚴重度:major(F1)。

結束
