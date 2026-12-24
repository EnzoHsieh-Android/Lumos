severity: minor

## F1 `carry` 在入口本身撞到時,不再擋落在入口的新測試,照樣寫檔
severity: minor
blocking: 否
依據: repro: python3.14 scripts/test_lumos.py -k t_zz_probe_entryclash
```
修後(2c4d90c8e):
PROBE rc 1 unchanged False
⚠ 兩邊改到同一段,要人解:scripts/test_lumos.py
✓ 搬進 scripts/lumos_tests/test_001_a.py
✓ 搬進 scripts/lumos_tests/test_002_c.py
✓ 搬進 governance/anchor-baseline.json

只把 scripts/suite_split.py 換回 646ff807d:
PROBE rc 1 unchanged True
✗ 測試 t_stray 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,…
```
引句:「except SplitError:      # 入口自己留著衝突標記,讀不懂:解完之後 --check 會再看一次」

探針是我在臨時複本裡加的一支測試,做法如下:
- 用 `_ts_old_branch`,讓主線把 `mkvault` 的 `return 1\n` 改成 `return 3\n`,分支那側是 `return 7`,所以入口本身撞到。
- 放棄合併,在分支入口的 `def main():\n    return 5\n` 後面加 `def t_stray():`,提交後再 `git merge main`。
- 跑 `_ts_no_change(root, tool, "carry")`。

失敗場景(`scripts/suite_split.py:278` `_entry_strays`):
- 結果的入口帶衝突標記,`units()` 丟 `SplitError`,函式回空清單。
- `carry` 於是寫出檔案、只列衝突,沒提到 `t_stray`。
- 使用者解完衝突跑 `carry --check` 才被告知要 `git merge --abort` 重來,剛解的衝突白做。
- 這跟 `t_tsplit_carry_writes_checked` 說明寫的「會落在入口的新測試要擋、一個檔都不動」不符。那支測試的「別檔另外撞到」案例只撞分檔,沒撞入口,所以照綠。

有兩道後擋,所以沒有列高:`--check` 會抓;有分檔後 `t_tsplit_growth_reminders` 的「有分檔時入口不放測試」會紅。

歸因:有證據的修復回歸。修前擋下且不動檔,修後寫檔。兩版用的是同一支探針,輸出如上。

## F2 簽章資料夾裡有一支叫 `.json` 的壞檔時,核可寫到一半才停,之後一直過不了
severity: minor
blocking: 否
依據: repro: python3.14 scripts/test_lumos.py -k t_zz_probe_stray
```
修後(2c4d90c8e):
PROBE approve 2  擋下:這個檔名不能拿來寫簽章(會寫到 governance/anchors 外面,或寫法沒整理過):scripts/
 M governance/anchors/scripts/lumos_tests/test_001_a.py.json
 M scripts/lumos_tests/test_001_a.py

只把 scripts/lumos 換回 646ff807d:
PROBE approve 0 ⚠ 不再把關:scripts/(檔不見了;留一份墓碑)
```
引句:「if _anchor_name_unsafe(rel) or not q.resolve().is_relative_to(top):   # 解析過捷徑與往上跳之後再確認一次,寫檔前最後一關」

探針做法:`_ts_repo()` 之後寫入 `governance/anchors/scripts/.json`(內容 `x`),再改分檔 a,依序跑 `verify`、`approve --note x`。

失敗場景(`scripts/lumos:48080`,經 `48135` 那圈寫墓碑的迴圈):
- 這支檔進 `bad["scripts/"]`。它以 `.json` 結尾,所以不在 `links` 那道事前擋裡。
- 要改的簽章先寫完,輪到寫墓碑時 `_anchor_name_unsafe("scripts/")` 成立而丟錯。
- 結果是部分簽章已改、指令回 2;`verify` 仍叫人「重新核可」,再跑也停在同一處,只能手動刪那支檔。訊息裡沒講。
- `_anchor_approve_split` 的說明寫丟錯時「一個檔都還沒寫」,這條路徑不成立。

這個檔名很少見,所以列低。

歸因:有證據的修復回歸。同一案例修前回 0,修後回 2 且寫了一半。

## F3 圖譜那行 WHY 仍寫「有分檔資料夾就照一檔一份驗」,修補後已不成立
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md:33`
引句:「有沒有測試分檔;資料夾裡只有系統雜檔不算有,有不認得的東西算有」

`_suite_has_parts` 讓空資料夾、或只有 `.DS_Store`/`__pycache__` 的資料夾不再算一檔一份。同節點的 WHY 行仍寫「只要有測試分檔資料夾就照一檔一份驗」,應改成「有測試分檔(或資料夾裡有不認得的東西)」。

歸因:有證據的修復回歸(文件沒跟著改)。`git diff 646ff807d 2c4d90c8e` 顯示行為改了,該行沒動。

## 三問

**同一案例的修前、修後結果**

做法:測試用修後版本;修前是把 `scripts/lumos`、`scripts/suite_split.py`、`scripts/hooks/pre-push`、`governance/eval/merge_replay.py` 換回 646ff807d。每次 `python3.14 scripts/test_lumos.py -k <名>` 只跑一支。

| 測試 | 修前(過/紅) | 修後(過/紅) |
|---|---|---|
| `t_tsplit_prepush_unsaved_signature` | 5/2 | 7/0 |
| `t_tsplit_carry_old_branch` | 7/2 | 9/0 |
| `t_tsplit_carry_writes_checked` | 8/1 | 9/0 |
| `t_tsplit_carry_leftover_markers` | 7/1 | 8/0 |
| `t_tsplit_known_hook_message` | 1/3 | 4/0 |
| `t_tsplit_old_list_bad_names` | 0/1(例外) | 7/0 |
| `t_tsplit_parts_force_split` | 4/1 | 5/0 |
| `t_tsplit_replay_reads_names` | 2/1 | 3/0 |
| `t_tsplit_big_file_in_pieces` | 3/1 | 4/0 |

1. **原問題的修復效果**:上表九支修前都紅、修後都綠,紅的斷言對得上各組症狀。
2. **正常、錯誤與相鄰路徑**:
   - `t_tsplit_tamper_each_blocked` 修後 35/0,只跑了修後。
   - 臨時複本跑 `anchor verify`,17 支簽章全部一致。
   - 相鄰路徑有兩處不成立,即 F1、F2。
3. **新發現在兩版的結果**:F1、F2 見各條的兩版輸出;F3 是文件落差。

**未驗範圍**
- 沒跑整套。
- 沒跑 `merge_replay.py` 的完整歷史重演。
- 沒驗表態裡的記憶體峰值。
- `_write_all` 在登記索引之後又多一步刷新。若剛好在那一步被 Ctrl-C,工作目錄會還原、索引不會。這是讀程式看到的,沒重現,判定未定。

**收尾**
- 我的席位目錄已刪。
- 紅的那幾次在 `$TMPDIR` 留了 `gctl-run-*` 現場(例如 `gctl-run-zoio9g9j`、`gctl-run-hotwtwev`),不在准刪範圍,沒動,請編排者處理。

## 檢核題與證據

- **py-eventloop、py-external**:同意表態,改動裡沒有 async,也沒有網路外呼。
- **py-parallel**:重演工具仍是有界的 8 執行緒、4 程序池,跑唯讀 git;`git()` 失敗會 `SystemExit`,由 `map` 往外丟。
- **py-memory**:修補加了 `functools.cache`。回傳清單是共用的,我查過呼叫端都沒有原地修改;峰值數字沒量。
- **py-hotpath**:`t_tsplit_big_file_in_pieces` 修後綠、修前紅。
- **E1be9a7926f64(C901)**:是複雜度提示,不屬本鏡頭,沒另判。

## 固定席

- **`Systems/anchor-integrity`**:驗簽名單改成「該簽的加簽過的」,竄改案例 35 條仍全過;文件有 F3 的落差。
- **`Systems/bound-tests-gate`**:修補沒動綁定測試閘與挑測試的邏輯,不影響。
- **`Systems/lumos-cli-lifecycle`**:修補沒動 re-inject 與安裝,不影響。
- **`Systems/guard-kill`**:修補沒動 `guard kill` 的離開碼與 JSON 輸出,不影響。
- **`Systems/lumos-cli-read`**:修補沒動 search,不影響。
- **`Issues/code-loop守衛main-direct盲區`**:`pre-push` 只改簽名檔提交檢查那一段,沒碰 code-loop 守衛與 ref 判定,不影響。
- **`Systems/pitfalls-code-loop`**:修補沒動分級與留痕邏輯,不影響。
- **`Systems/測試執行器`**:修補只在測試總檔加案例,沒動載入、分片、`-k`、逾時,不影響。
- **只列名的其餘節點**:修補的程式改動限於驗簽、掛鉤提交檢查、切檔工具與重演工具,我沒看到牽到它們宣稱的行為;這些節點的全文沒逐篇讀。
- **殘留**:`governance/residual-index.json` 在這個範圍沒有改動,治理帳新增列裡也沒看到 residual-ask。所以沒有可逐條比對的問答,換編號、改字重問、第二代理是否另一個這三題沒有對象。

最高等級:minor
