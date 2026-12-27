severity: major
審的材料是 r1-snapshot.patch

## F1 第三處讀舊版程式的測試漏改,內容抓不到時照樣綠
severity: major
blocking: 是
引句:「代價:讀真專案舊版本的測試要跑到時才連網抓,抓不到就紅」
依據: repro: `python3.14 /private/tmp/cr-arch-064.py`。這支暫存腳本載入 `scripts/test_lumos.py`,只把 `git show e6213559:scripts/lumos` 換成回傳 128,再跑 `t_graph_discipline_negation_revisit`。腳本跑完已刪。
```
t_graph_discipline_negation_revisit
  ✓ ①前置:範本裡恰好一條鐵則 4
  ✓ ②鐵則 4 逐字(標點全半形不計)、不含緊鄰原句
  [注入] git show e6213559:scripts/lumos → 內容抓不到
  ✓ ③LUMOS_VERSION 跟改之前不同(拿不到改之前那版,只釘不是 v1.0)
True ③LUMOS_VERSION 跟改之前不同(拿不到改之前那版,只釘不是 v1.0)
```
位置在 `scripts/lumos_tests/test_064_drift_m1.py` 的 `t_graph_discipline_negation_revisit`,約第 1236 行。

- **問題**:這支測試也讀真專案的舊版 `scripts/lumos`,拿不到時改走 `m.LUMOS_VERSION != "v1.0"`,這個條件幾乎永遠成立。
- **具體情境**:改版忘了升版本號,而分片機器補抓那個檔案內容失敗(網路或伺服器出錯),第③格照樣綠。
- **為什麼是這次造成的**:改之前完整取檔,內容一定在;改成用到才抓之後,這條替代路才走得到。
- **連帶影響**:筆記寫的「抓不到就紅」因此不屬實;這次新增的 `_old_version_bytes` 正是為此而寫,卻只接了兩處,同一件事現在有兩種做法。
- **建議**:改用 `_old_version_bytes(root, "e6213559", "scripts/lumos")`,回 `None` 才走「沒有歷史」那條路。該函式已經會在提交存在但內容拿不到時記紅。

另外我對 `test_081` 的舊版擷取做了同樣的注入(讓 `test_quality*.py` 抓不到),它會拋 `FileNotFoundError` 而紅,不會安靜通過,所以不列。

## F2 幾處說明仍寫每個工作都完整取檔
severity: minor
blocking: 否
引句:「這三個工作各自抓全部提交(shards 不下載審查證據、檔案內容用到才抓」
依據: file: `.github/workflows/ci.yml:13`

`bound-tests-gate.md` 這一行改對了,下面幾處沒跟著改:

- `.github/workflows/ci.yml:13` 的檔頭:「每個工作各自 checkout(完整歷史)」。
- `scripts/lumos_tests/test_056_drift_code.py:1463` 的 `t_ci_yml_matrix_and_gates_shape` 說明,以及第 1477 行的檢查名:「三個工作都抓完整歷史」。實際只驗 `fetch-depth: 0`。
- `scripts/lumos_tests/test_081_secev_r1.py` 的 `t_secev_r2_golden_capture_reproduces` 說明:「fetch-depth: 0,一定拿得到那一版」。分片機器上現在只保證提交在,檔案內容要連網補抓。

後面的人照這些話,會以為分片機器上舊版內容一定在本機,於是又寫出 F1 那種替代路。建議改成「全部提交都在;分片機器的檔案內容用到才抓」。

## 逐問其餘結果
- **分層、命名、錯誤處理**:稀疏清單跟 `SLIM_RULES` 一致,並有測試比對。`_old_version_bytes` 跨分檔共用,`_review_report_scripts` 用 `ls-files` 補磁碟看不到的檔,我沒有發現要列的問題。
- **`cloud-run.yml` 對照**:它用 `filter: blob:none` 取檔,這次用 `sparse-checkout`。兩者目的不同,不算重複做法。
- **專案別處**:我用關鍵字搜了 `skills/`、`ARCHITECTURE.md` 和 Systems 筆記,沒看到其他因這次改動而變錯的句子。
- **未驗證**:筆記裡的下載量與秒數(544 MB、476 MB、51 到 87 秒)我沒有重量。

我只跑了 `-k t_ci_yml_matrix`(22 過 0 敗)和上述兩次注入。repo 沒有新增改動,暫存腳本已刪。

總結:最高等級 major,blocking 1 條(F1),另有 minor 1 條。
