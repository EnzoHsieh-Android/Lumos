severity: clean

我沒找到會出錯的輸入,整份程式包都走過。這輪本來就沒改 `scripts/lumos` 與派工掛鉤,所以不可能有修補造成的回歸。

## 三問

**① 原問題的修復效果有何行為證據?** 五個修補點的測試都會抓錯。我在自己的 clone(固定在 1a5a96ad)逐一改壞程式,再跑對應測試:

| 改壞的地方 | 測試 | 結果 |
|---|---|---|
| 去重編號的欄位表拿掉 `line` | `t_evidence_pack_stable_ids` | 紅:「只差行號」那條 |
| 空範圍判斷改比原字串 | `t_evidence_pack_range_edges` | 紅:`main..<同一提交完整編號>` 變成 rc0 寫檔 |
| sha256 比對拿掉 `.lower()` | `t_lens_evidence_pack_missing_note` | 紅:大寫 sha256 那條 |
| 外來編號不過名字出口 | `t_lens_evidence_pack_sanitized` | 紅:編號帶換行那條 |
| 設定檔的捷徑判斷只留 `p.is_symlink()` | `t_lens_evidence_pack_gate_off` | 紅:`.lumos` 資料夾是捷徑那條,得到 `mode: off` 而不是 `on` |

「範圍相同」那次我另外看到第二條也紅,那是第一條失敗後留下的檔造成的連帶,不是獨立的失敗。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 我在 clone 跑 `python3.14 scripts/test_lumos.py -k evidence`,1009 個案例全綠。
- 我跑 `lumos evidence-pack a0ea8df3..1a5a96ad --out ...`:寫檔成功,產出的編號 `E382f7af2c1fa` 等於我自己用 JSON 陣列 sha256 前 12 字算的值,同範圍重跑 sha256 相同。接著跑 `dispatch-lens --evidence=<該行> --json`,證據包段排在圖譜段前面,`evidence_text` 欄位存在。
- 我在 evidence-pack 執行中送 SIGTERM:延遲 3 秒與 6 秒兩次都是 rc130、沒寫檔、`.lumos/lintbase-*` 全清掉。延遲 1 秒那次訊號落在匯入階段,按預設動作 rc -15 結束,沒有暫存也沒有寫檔。
- 邊界:證據包超過 1 MB 的截斷會照 UTF-8 位元組量,中文長檔名的密鑰命中收得進 1 MB 內。檔名帶孤立代理字元也寫得出來(564 位元組)。

**③ 新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。修前(1509b6b)到修後只差測試、文件與派工範本,沒有改產線程式,所以回歸歸因不成立。

## 已確認但不算新 finding 的一點
截斷估算偏小,所以超過 1 MB 時會多刪一些:`cap=5000`、3000 筆 lint 的輸入會留 0 筆。這是已登記的 `Issues/證據包截斷多刪與測試缺口.md`(症狀第 1 條)。狀態列的 `omitted` 照實記載,計劃預期值表 S5 也沒要求精確保留,所以不報。

## manifest 判定
`scripts/lumos:81627` 的 `open(` 命中屬誤報。命中處是 `_lint_wt_write_pgids` 裡的 `with open(...)`,已確定關閉。這次新增的讀檔都走 `_read_nofollow_capped`,`fdopen` 失敗時會自己關 fd。

## 圖譜固定席
這份 diff 不會破壞下列節點宣稱的行為或合約:
- **lumos-cli-read(search 排除 superseded)**:沒碰 `search`。
- **pitfalls-code-loop(RISK)**:`pitfalls` 只被以 `no_lint=True` 的 `--json` 同程序呼叫,輸出與分級邏輯沒改。
- **design-loop(INVARIANT)**:設計審的 `--spec` 路徑只多一行「不附證據包」提醒。`_lens_emit_with_extra` 的 `prefix=None` 時兩條輸出路徑與原本逐字相同,我逐行比對過。
- **bound-tests-gate(INVARIANT)**:沒改閘本身。
- **guard-kill(INVARIANT)**:`_situation_rule_force_exit` 只多一個選用回呼,預設 `getattr(st, "on_force", None)` 是 None 時行為不變。
- **lumos-cli-lifecycle(re-inject)**:沒碰注入器。
- **測試假綠形態(還原翻紅釘)**:上面五次改壞都有「現場成立」的前置斷言,例如 gate_off 的「★前置★ 捷徑資料夾裡真的是 gate off」,加上改壞確實翻紅。
- **loop-convergence-recording(RISK)**:沒碰。
- **「這次新增的殘留」段**:鏡頭算不出來,我自己翻 diff:沒有改 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以沒有殘留問答被換編號或改字重問。

## 角色鏡頭
- **be-api-compat**:`dispatch-lens` 的 JSON 只新增 `evidence_text`、`evidence_fail` 兩個鍵。舊版 lumos 不認 `--evidence=` 時回 rc2 空輸出,掛鉤會拿掉那一個參數元素重叫。我讀 `ev_at` 索引與重叫的列舉過濾,索引對得上。證據包格式版本不對時回 `bad_version`,不會當成有效資料。
- **be-authz**:沒有新增網路端點,N/A。讀證據包的存取範圍限在 repo 內 `governance/review-reports/` 底下。路徑段擋 `""`、`.`、`..`、反斜線、NUL 與 `.git`,逐段 lstat、O_NOFOLLOW 開檔,另核對 sha256 與範圍兩端。絕對路徑第一段是空字串,直接擋掉。

## 未驗範圍
- 沒跑完整 `pre-push` 閘與並行(鎖)路徑;manifest 的併發題照規定算範圍外。
- 掛鉤的「舊版 lumos 重叫」我只讀程式,沒用假的舊 lumos 實跑。
- 計劃範圍 6(secret-scan 接口)這次不做,所以密鑰命中的 2000 筆上限與截斷優先序只用合成輸入驗,沒有真實掃描資料。

我已照指令刪掉自己的臨時目錄 `/tmp/lumos-seat-work/code-證據包產生與派工注入/正確性-sonnet`。

最高嚴重度:clean
