severity: minor

## 結論

上一輪的重大問題已經修好,我沒有找到修補弄壞的行為。剩兩條 minor:掃描守衛有盲區;另有一個修前就存在的冷門放行情況。

## 實跑結果(修前 92939a288,修後 b19d3dfa2)

情境是專案沒有 `.git`、靠 `GIT_DIR` 加 `GIT_WORK_TREE` 指到儲存庫,並刪掉一個已提交的分段,掛鉤裡跑 `ledger cat canary`。

| 觸發方式 | 修前 | 修後 |
|---|---|---|
| 從頂層、子資料夾、帶路徑、`--amend` 提交 | rc=0(放行) | rc=2(擋下) |
| `git --git-dir --work-tree` 旗標,絕對與相對路徑 | rc=0 | rc=2 |
| 環境變數給相對路徑,從頂層或子資料夾提交 | rc=0 | rc=2 |
| 手動在子資料夾跑,絕對路徑 | rc=2 | rc=2 |
| 手動在子資料夾跑,`GIT_WORK_TREE=..` | rc=0 | rc=0(見 F2) |

- 掛鉤裡印出的環境確實是 `GIT_WORK_TREE=.`;帶路徑提交時的臨時索引 `next-index-*.lock` 也照樣清掉。
- `-k t_lsplit_foreign_git_env`:15 passed,0 failed。它含「別人的掛鉤寫成 `.`」、一般 clone 與 `init` 的案例。
- 把修補改回 `isabs` 版,「真的提交掛鉤」那條翻紅;改成接在 root 後面解開,「別人的掛鉤寫成 `.`」那條翻紅。兩條新測試都抓得到錯。
- `scripts/test_autonomous_loop.py` 整支放在 clone 的附加工作樹裡帶 `GIT_DIR` 跑:196 支 OK(略過 1),主設定與 refs 前後無差異。
- 修前版只跑 `damaged_ledger` 那支,同樣條件下主設定變成 `core.bare=true`。
- 拿掉建儲存庫之後,「帳讀不到要報錯」仍然成立:把 FORMAT 改成合法的 `1`,該測試翻紅。

## 發現

### F1 掃描守衛認不得一整類 git 包裝函式

severity: minor
blocking: 否
引句:「帳本區看工作樹現況的 git 呼叫都帶清除(新寫一處沒帶就紅;要例外就加進名單並寫理由)」
依據: repro: 在 `_ledger_enable_blocked` 開頭加一行 `_git_head(root)`(`_git_ignored(root, ["docs/x"])`、`_is_git_worktree(root)` 各試一次),清 `__pycache__` 後跑 `python3.14 scripts/test_lumos.py -k t_lsplit_foreign_git_env`
```
== MUT: new git call via _git_head
15 passed, 0 failed
== MUT: new git call via _git_ignored
15 passed, 0 failed
== MUT: new git call via _is_git_worktree
15 passed, 0 failed
```

- **原因**:比對式只認 `_lens_*`、`_nodehome_*`、幾個指名函式和 `subprocess`。`_git_*`、`_ns_git`、`_testmap_git`、`_secev_git`、`_note_reread_git`、`_is_git_worktree` 都看不到,所以「新寫一處沒帶就紅」不成立。
- **現在的程式沒有錯**:把現有的 `rev-parse` 呼叫換成 `_testmap_git` 會紅(行為測試紅,呼叫數下限 `>= 5` 也紅)。漏的只是日後新增的呼叫。
- ⚠ **等級判斷**:我試的改壞是多加一個呼叫、沒用回傳值,不改變目前行為,所以判 minor。若照「修補宣稱要擋的錯,改壞後測試照綠」嚴格讀,會是 major,由編排者裁。
- **歸因**:有證據的原有漏查。修前的比對式只認 `_lens_git`、`_lens_git_dl`、`_gov_ledger_ignored`,範圍更窄。我沒有在修前版另跑這組改壞,這點是讀修補差異得出的。

### F2 手動在子資料夾用相對的 `GIT_WORK_TREE`,少分段仍放行

severity: minor
blocking: 否
引句:「GIT_WORK_TREE 照目前資料夾解開再比,不是接在 root 後面」
依據: repro: 專案無 `.git`、刪一個已提交分段後,`cd <專案>/sub && GIT_DIR=../../store GIT_WORK_TREE=.. python3.14 <lumos> ledger cat canary --repo <專案>`
```
== before manual-sub-rel
rc=0
== after manual-sub-rel
rc=0
```

- **原因**:例外判定照目前資料夾解開 `..`,等於專案根,於是保留這組變數。接著 `git -C <專案根>` 又從專案根解一次相對路徑,指到別處。
- **範圍**:只在掛鉤外手動跑才會發生。掛鉤裡 git 會改寫成 `.`,上表已驗證會擋。
- **歸因**:有證據的原有漏查,兩版結果相同。

## 證據包逐筆

- 誤報: E3c918cc62e17 理由:開檔後同一行 `os.close` 就關了。
- 誤報: E1e2529a19535, E78d40bdd3a05 理由:指到的是類別與讀取介面的定義處,沒有留著未關的資源。
- 誤報: E67711f79d51f 理由:開出的檔回給呼叫端管理,分段在開舊帳之前就讀完。
- 誤報: Eece6243cdac4, E842ffe3c1a2a, E671e9e43d274, Eab0982a8cb07 理由:都由 `with` 收掉。
- 誤報: Eae6489d398a5 理由:管線斷掉時刻意把標準輸出改指到空裝置,程序隨即結束。
- Efd5da2dd1c6e(py-eventloop):修補沒有非同步碼。
- E876b46d7022a(py-external):修補沒有新增對外呼叫,問暫存區的 git 呼叫仍走有逾時的 `_lens_git`。
- secret-scan 在證據包裡標為沒檢查。

## 圖譜固定席

這次修補只改例外判定一行、兩支測試和兩篇筆記。以下是分組判定,依據是修補差異的範圍,沒有逐篇開節點全文。

- **帳的讀寫行為不變,只多擋原本漏掉的情況,不破壞**:reversibility-governance-ledger(本次只改一句讀帳方式)、pitfalls-code-loop、loop-convergence-recording、guard-kill、canary-audit、審查帳離線統計、judge-severity-gate、末輪修補複看、審查收斂規則、逃逸自動記、留痕相關的 code-loop守衛main-direct盲區。
- **推送掛鉤與自主迴圈腳本沒被修補改到,不影響**:autonomous-iteration-loop、bound-tests-gate、推送前一次列出全部擋下原因、雙向門放行、anchor-integrity、risk-tiered-review、cross-family-audit、design-loop。
- **只動到測試檔裡的兩支測試,不影響其宣稱**:測試假綠形態、測試執行器、test-quality-handbook、arch-alignment-lens、授權與歸屬。
- **用到 `scripts/lumos` 但不在修改段落,不影響**:
  - lumos-cli-read、lumos-cli-lifecycle、cochange-guard、lumos-refcheck、check-r-guard、節點範圍與索引守衛、check-t-sentinel、lumos-deinit、doctor-irreversible-hint、core-invariant-baseline
  - slim-get-一行安裝、slim-install-安裝器、slim-uninstall-一行卸載
  - 回頭重讀指紋不因主線前進失效、派工鏡頭可指定目標repo、規格閘不把不做節的詞算進風險、前端知識與風險詞、規格落成可驗收條件、撤掉不做清單不算風險、推播附一句重點、引用座標依實際換行、異常派工單回報輸入錯誤

角色鏡頭 be-api-compat、be-authz:修補沒有對外介面、端點或資料欄位,不適用。

## 三問

1. **原問題修好的行為證據**:真掛鉤下修前 rc=0、修後 rc=2,頂層、子資料夾、帶路徑、amend 都一致。
2. **正常、錯誤與相鄰路徑**:指定測試 15 條全過,自主迴圈整支通過。我沒有另外乾淨跑完整組 `t_lsplit_`。
3. **新發現的案例在兩版的結果**:F1 是修前就有、修後收窄但未補完;F2 兩版都是 rc=0。

## 清理

我的實驗目錄已刪,被審工作區沒有因我而改動。我已刪掉一個確認是自己留下的測試現場(`gctl-run-n4wn61r2`)。

另有三個現場依時間推斷是我改壞測試時留下的,但無法確認歸屬,所以沒刪,當時沒有程序開著:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-w_8r1zhb`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-zelc28qb`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-7spg8xj0`

總結:本輪最高為 minor,共兩條,都不擋。

模型 ID:claude-sonnet-5-6
