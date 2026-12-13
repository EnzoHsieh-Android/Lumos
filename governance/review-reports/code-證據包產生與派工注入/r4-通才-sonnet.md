severity: clean

我沒找到需要擋下的問題。以下依指定的八個角度和三問回報,每條主張附同一案例證據。

## Findings

零條 finding。

## 已驗主張

**證據 1:修補測試真的守住程式包的判斷(改壞程式包那一處,測試會紅)**
- claim:`t_evidence_pack_stable_ids` 新補的「只差行號」案例守得住編號的六欄。
- input:臨時 clone 的 `scripts/lumos` 把 `_EVIDENCE_ID_FIELDS` 的 `"line"` 拿掉。
- expected:測試變紅。
- case_source:`r4-behavior-cases.json` 的 G1 f31。
- 修前(未改壞的 1a5a96ade):`python3.14 scripts/test_lumos.py -k t_evidence_pack_stable_ids` 回報 12 passed、0 failed。
- 修後(改壞程式包):`✗ S1 只差行號 → 兩筆、編號不同`,測試變紅。
- attribution:有證據,測試守得住。

**證據 2:大寫 sha256**
- claim:`t_lens_evidence_pack_missing_note` 的大寫 sha 案例守得住 `.lower()`。
- input:把 `hexdigest() != sha.lower()` 改成 `hexdigest() != sha`。
- expected:測試變紅。
- case_source:`r4-behavior-cases.json` 的 f35。
- 修前:未改壞版 `python3.14 scripts/test_lumos.py -k t_lens_evidence_pack_missing_note`,未另行跑基線。
- 修後:`✗ S14 sha256 寫成大寫 → 照讀、不是 sha_mismatch  sha_mismatch`,結果 38 passed、1 failed。
- attribution:有證據,測試守得住。

**證據 3:`.lumos` 資料夾是捷徑**
- claim:`t_lens_evidence_pack_gate_off` 新補的捷徑資料夾案例守得住 `_evidence_pack_config` 的捷徑判斷。
- input:把 `p.is_symlink() or (p.exists() and p.resolve() != ...)` 縮成 `p.is_symlink()`。
- expected:測試變紅。
- case_source:`r4-behavior-cases.json` 的 f32。
- 修前:未改壞版 `python3.14 scripts/test_lumos.py -k t_lens_evidence_pack_gate_off`,未另行跑基線。
- 修後:`✗ S19 .lumos 資料夾是捷徑(指到 off)→ 當 on、一條警告講明捷徑  {'mode': 'off', 'warnings': []}`,結果 12 passed、1 failed。
- attribution:有證據,測試守得住。

**證據 4:`evidence-pack` 寫檔與暫存收尾**
- claim:`lumos evidence-pack a0ea8df..1a5a96ad --out governance/review-reports/t1/r1-evidence.json --json` 能正常寫檔,不留 `.lumos/lintbase-*` 暫存。
- input:在臨時 clone 內,先建本地 `main` 指向 a0ea8df,再跑上面的指令。
- expected:rc0,印出 `LUMOS-EVIDENCE:` 行和 `items` 數,不留殘骸。
- case_source:我自己補的案例。
- 修後(1a5a96ade):寫出 632 位元組的檔,`items` 為 1,`.lumos` 底下只有 `config.json`、`lint-waivers.json`、`lint.json`、`settle`,沒有暫存目錄。
- 修前:沒有適用的修前版本。本輪沒改程式包,修前和修後相同。

**證據 5:中文與孤立代理字元檔名**
- claim:含孤立代理字元的檔名不會讓序列化崩掉。
- input:`_evidence_pack_build` 收到 `file: "a\udcffb.py"`。
- expected:不丟例外。
- case_source:我自己補的案例。
- 修後:回傳 377 位元組,沒有例外。
- 修前:沒有適用的修前版本。

## 三問

1. **原問題的修復效果:**
   - 範圍是 r3 邊界席的 f31 到 f35(編號六欄、`.lumos` 資料夾捷徑、外來字串換行、同一提交空範圍、大寫 sha)。
   - 補的測試都對得上程式包對應的判斷,上面三例改壞後都變紅。
   - f33(五個外來字串出口帶換行)和 f34(空範圍與不存在的提交)我沒做改壞實驗,未判定。
2. **修補處的正常、錯誤與相鄰呼叫路徑:**
   - 正常寫檔路徑已實跑(證據 4)。
   - `_repo_file_lstat_why` 與 `_spec_freeze_lstat` 的重構,和舊版「成敗」語意逐項對得上。
   - `_read_nofollow_capped` 取代 spec-freeze 原本的讀檔段,too_large 與 OSError 兩條路徑一致。
   - `_review_reports_segs_ok` 非 strict 時與舊 `--out` 判斷相同。
   - 掛鉤重叫用 `i != ev_at` 剔除證據參數,`ev_at` 在 `argv.append` 之前就記下,索引正確。
   - `_lint_new_tools` 的 `_LINT_WT_REG["work"]` 登記和清除,與同檔既有兩處寫法(47536、61162 附近)一致。
3. **新發現同一案例的修前與修後:** 沒有新發現。

## 程式包八個角度

沒有找到會出錯的候選。以下是只能算小事的觀察,都不夠構成具體失敗場景,所以不報:
- `find_evidence_marker` 遇到第一行 `LUMOS-EVIDENCE:` 值為空就回 None,不再往下找第二行。這與 docstring 寫的「第一行」一致。
- `main()` 在 `--arm`、`--claim` 同時給 `--evidence` 時靜默忽略。派工詞格式不會觸發,所以不報。

## pitfalls manifest

`scripts/lumos:81627` 的 `open(` 類別「資源」,我判**誤報**。這次新增的讀檔都走 `_read_nofollow_capped`,它用 `with fh` 讀檔,`fdopen` 失敗時先關 fd,錯誤路徑都有釋放。

## 圖譜固定席

本席沒有逐一核對 `/private/tmp/claude-501/s/101637553636/scratchpad/r4-lens.txt` 裡每個固定席節點。
- 合約:`lumos-cli-read` 的 search 排除 superseded 合約、`guard-kill` 的 rc 優先序與 `--json` 純淨度合約,這份 diff 都沒碰到對應程式。
- 程式範圍:diff 只動 `dispatch-lens`、`evidence-pack`、`spec-freeze` 共用讀檔輔助、`_lint_new_tools` 暫存登記和 `_situation_rule_force_exit` 的選用回呼。
- 預設行為:`on_force` 不設時,行為與原本相同。
- 未判定:`design-loop`、`bound-tests-gate`、`pitfalls-code-loop`、`lumos-cli-lifecycle` 等節點的細項合約我沒有逐條對照。

## 未驗範圍

- 沒跑完整的 `dispatch-lens --evidence` 端到端。這台機器上圖譜段算超過 120 秒,我取消了,所以只靠測試裡替換圖譜段的版本驗證。
- 沒有對 `r4-behavior-cases.json` 其餘案例逐條跑修前版本。

臨時目錄已用整行字面指令刪除。

最高嚴重度:clean
