severity: major

## F1 `finding-rules check --diff` 另寫一套範圍端點解析,不收專案其他 `--diff` 都收的空樹縮寫
severity: major
blocking: 是
引句:「r = _lens_git(repo_root, "rev-parse", "--verify", "--quiet", end + "^{tree}", timeout=120)」
file: `scripts/lumos:55816`

- **既有做法**:起點走 `_range_start_sha`(`scripts/lumos:88934`),收提交,也收空樹的完整碼或至少 7 碼前綴,大小寫都行;終點走 `_lens_full_sha`,要是提交。docstring 寫明 choice-points、lint-waive、test-guard「要收同一個字串」。lint-new 也走這支,註解是「認空樹縮寫……代碼審 r1 A3」(`scripts/lumos:57245`)。
- **新碼**:`_fr_range_ends` 兩端都用 `^{tree}` 解析,沒有走上面兩支。
- **輸入**:`finding-rules check --diff 4b825dc..HEAD`,大寫 `4B825DC` 也一樣。
- **走到哪**:`rev-parse 4b825dc^{tree}` 解析失敗。
- **壞在哪**:rc 2,印「git 認不得範圍」,一支檔都沒查。同一字串在 `_range_start_sha` 解得出完整空樹。
- **另一個差異**:終點給樹編號也照收,其他指令要求終點是提交。
- **測試**:`t_finding_rules_diff_from_empty_tree` 只測完整 40 碼,所以照綠。
- **修法方向**:起點改用 `_range_start_sha`,終點改用 `_lens_full_sha`。認出空樹後,要把完整編號寫回傳給 `_ns_diff` 的範圍(lint-new 的做法)。測試補一條 `4b825dc..HEAD`。

歸因:有證據的原有漏查。同一個臨時 repo,修前(800b65d5)與修後(214c70c5)跑 `finding-rules check --diff 4b825dc..HEAD`,兩版都是 rc 2。完整 40 碼是修前 rc 2、修後 rc 0,所以這次修補只補了一半。

依據: repro: `python3.14 <repo>/scripts/lumos finding-rules check --diff <起點>..HEAD`(臨時 repo,一個提交,`a.py` 含 `src.startswith(root)`)
```
== 4b825dc..HEAD
擋下:git 認不得範圍 '4b825dc..HEAD' 的 '4b825dc'
rc=2
== 4B825DC..HEAD
擋下:git 認不得範圍 '4B825DC..HEAD' 的 '4B825DC'
rc=2
== 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD
  a.py:2  fr/path-prefix-startswith  …
rc=0
_range_start_sha(".", "4b825dc") -> 4b825dc642cb6eb9a060e54bf8d69288fbee4904
```

## F2 二進位檔另用一條正規式抽檔名,檔名被 git 加引號的二進位 `.py` 兩邊都不列
severity: minor
blocking: 否
引句:「_FR_BINARY_RE = re.compile(r"^Binary files (?:a/.*|/dev/null) and b/(.*) differ$")」
file: `scripts/lumos:55787`

- **既有約定**:同一段差異裡,被 git 加引號的檔名(`_notelines_parse_hunks` 給 None)會計數,列進「沒檢查」。專案也有解引號的 `_git_unquote_path`,`_sd_split` 在用(`scripts/lumos:21215`)。
- **輸入**:內含 NUL、檔名是 `q".py` 的新檔,跑 `--diff HEAD~1..HEAD`。
- **走到哪**:git 印 `Binary files /dev/null and "b/q\".py" differ`。正規式要求 `and b/`,比不中;這種檔沒有逐行段,引號計數也不會加。
- **壞在哪**:輸出只列 `plain.py`,`q".py` 沒出現,也沒算進「(N 支)」。
- **影響範圍**:只有檔名含引號、反斜線或控制字元時才會遇到。

歸因:未判定。一般檔名的二進位檔,修前不列、修後列。引號檔名這個案例只在修後跑過。

依據: repro: `python3.14 <repo>/scripts/lumos finding-rules check --diff HEAD~1..HEAD`
```
三條規則都沒有命中(只看範圍裡改到的行)。
這幾支沒檢查(1 支):
  plain.py——git 當成二進位檔,沒有逐行差異
rc=0
Binary files /dev/null and b/plain.py differ
Binary files /dev/null and "b/q\".py" differ
```

## 逐條判定

**證據包與 manifest**
- E571e27abc06f(`scripts/lumos:54851`,open 有沒有關):不成立,`_fr_read_head` 用了 `with`。
- r1-manifest 的同類 claim:同上,不成立。
- 秘密掃描:證據包標「沒檢查」(off),本席也沒補掃。

**新增殘留與問答**
- 沒有。`359309ad..214c70c5` 沒改 `governance/residual-index.json`。
- `docs/.governance-log.jsonl` 新增 41 列,gate 是 lint-new、spec-gate、anchor、anchor-approve、design-loop、code-loop、canary、fix-check、bound-tests,沒有 residual 列。
- 所以沒有換號重問或第二代理要核對。

**圖譜固定席**(只從架構對齊角度看,合約綁的測試我沒有逐支跑)
- lumos-cli-read、guard-kill、design-loop、bound-tests-gate、lumos-cli-lifecycle 的合約:修補差異沒改到這些行為的程式路徑。
- 測試假綠形態:新測試多數先斷言現場成立(例如先確認命中或 rc),沒看到違反。F1 是案例沒涵蓋,不屬於這條合約。
- pitfalls-code-loop、loop-convergence-recording:本次沒看到牴觸。
- 其餘只列名的節點:沒有逐篇讀,未判定。

## 三問

**架構一問:分層與依賴方向**
- 大致跟鄰居一樣。入口仍是 `_fr_dispatch`(`scripts/lumos:55963`)到 `cmd_finding_rules_*`。
- 讀 blob 改走共用的 `_nodehome_cat_sizes` 與 `_nodehome_cat_blobs_capped`(`scripts/lumos:55845`)。
- Python 判定改用 `_drift_probe_is_py`(`scripts/lumos:76562`)。
- 決策帳的連結檢查重用 `_escape_log_guard`,只加 `label` 參數(`scripts/lumos:24376`)。
- 沒有看到跨層直呼。

**架構二問:命名與錯誤處理**
- 一致。`_fr_` 前綴、`cmd_` 入口、rc 0/2、stderr 的「擋下:」都照舊。
- `_fr_err`(`scripts/lumos:55143` 一帶)是本段自己的消毒輸出包裝,底層仍是 `_kill_esc`。
- 「回原因、合格回 None」的 `_fr_decide_error`,跟 `_fr_check_target_error` 同形。

**架構三問:第二種做法**
- 有兩處,即 F1 與 F2。
- ⚠ 另一處交編排者:`_fr_top_spans` 是 `scripts/lumos` 第一次用標準庫 `tokenize`(`scripts/lumos:55606`)。
  - `_ns_wd_toplevel` 的 docstring(`scripts/lumos:65842`)記著,曾有一次用 tokenize 判頂層定義,被當成第二種做法。
  - 這次目的不同,是在不建 AST 的前提下數語法單元、切頂層範圍。我沒找到做同一件事的既有函式,所以不列為發現。

**修補核對①:修復效果的行為證據**(同一案例、修前 800b65d5 對修後 214c70c5)

| 案例 | 修前 | 修後 |
|---|---|---|
| 開頭有 BOM 的 `.py`(`--diff`) | 列「語法錯誤(第 1 行)」 | `bom.py:2` 命中 |
| 一般檔名的二進位 `.py` | 不列 | 列進「沒檢查」 |
| 類別表輸出裡的 `\u000a` 行數 | 6 | 0 |
| 決策帳是符號連結 | rc 0,寫進連結目標 181 位元組 | rc 2,目標 0 位元組 |
| 空樹完整 40 碼 | rc 2 | rc 0 |
| 空樹縮寫 | rc 2 | rc 2(未修到,見 F1) |

語法單元上限、同名重複指派效能、段外宣告計數、標記行首寫法、批次讀取行程數這幾項:只在修後跑過測試,沒有修前對照,未判定。

**修補核對②:正常、錯誤與相鄰路徑**(保留案例,兩版同一案例)
- 一般提交範圍:兩版都報 `a.py:2`。
- 路徑模式:兩版都報 `a.py:2`。
- 範圍以 `-` 開頭:兩版都擋,也都沒寫出檔案;訊息文字有改。
- `-k t_escape`(`_escape_log_guard` 的原呼叫端):兩版都是 126 passed。
- 修後另跑 `-k t_finding_rules`,232 passed;這只有單版,不當成修復或無回歸的證明。
- 其他改到的函式沒有兩版對照,未判定。

**修補核對③:新發現在兩版的結果**
- F1:修前、修後都是 rc 2。
- F2:引號檔名只在修後跑過,未判定。

臨時目錄已刪(只刪本席那一層)。

不對齊共 2 條,其中 major 1 條。

最高等級是 major。
