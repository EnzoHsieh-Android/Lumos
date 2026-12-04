# r1 收貨紀錄(2026-12-04)

材料:`r1-snapshot.patch`(1560 行,sha256 44a47efe606212e38215831a2f6f04c60fcd687b8320990e508b6437b9309f85),base_commit 51c9ab21e1d3cdcd13588bf8c41089596c1dbbfb。

八席(皆 sonnet):正確性、資源、邊界、整合、通才、架構對齊、資安、對答案。報告數:正確性 1、資源 2、邊界 4、整合 3、通才 4、架構對齊 3、資安 1、對答案 0(clean)。

編號:正確性 c1、資源 r1–r2、邊界 b1–b4、整合 i1–i3、通才 g1–g4、架構對齊 a1–a3、資安 s1(照報告內出現順序)。

## 機械三道

- report-normalize:八份全過(邊界席重交一次:總結行含 severity 字樣,退回重寫後再正規化)。
- quote-check:八份全錨。
- refcheck:八份全部 ok。

## 重現表

| id | 觀察 | 重現指令/讀法 | 結果 |
|---|---|---|---|
| c1 b1 i1 | S2「換常數後不再唸」那條斷言 `"沒比過" not in out1` 固定成立不了(`_TG_LIMITS` 新句含「沒比過」,印在輸出尾端) | `python3.14 scripts/test_lumos.py -k t_honest_test_guard_names_unseen_cs` → 9 passed, 1 failed | HIT |
| b2 i2 | 抓不到清單跟測試品質標準第 39 行不同步 | `python3.14 scripts/test_lumos.py -k t_tq_guard_cli_contract` → S11 逐字相同那條紅 | HIT |
| i3 | pitfalls-lint-adapter 筆記還寫舊收尾字面 | 讀 `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md` 第 55 行 | HIT |
| b3 g2 | 推主線本身、不帶範圍、merge-base 等於 HEAD 時,`_codeloop_disp_range` 原樣回 None,`_codeloop_unseen_step` 印「算不出來(git 讀不到)」 | 讀 `_codeloop_guard_verdict`:`diff_range is None` 且 `mb == head_sha` 直接 `_fin`,掛勾拿到的 `cur_range()` 是 None;`_codeloop_disp_range` 在 `marker_branch` 是主線時回 `(False, diff_range)` | HIT |
| g1 a3 | 常數換掉時提醒消失,但作弊比對的切函式與斷言判讀(`_rg_hunks` 的 `"*.kt","*.java"` 等)仍只認 Kotlin/Java;test-guard 內另有字面 `.kt`/`.java` | 讀 `_rg_hunks`、test-guard 主體的 `tpath.endswith((".kt", ".java"))` | HIT |
| a1 | `_unseen_lists` 自跑 `ls-tree -r --name-only -z` 並自帶 `_UNSEEN_MEMO`,既有 `_nodehome_list(repo_root, where, timeout=)` 已提供同一份清單 | 讀兩個函式 | HIT |
| r1 | `_vendored_skip` 每格各算一次、不吃截止時間 | 讀 `_unseen_files` 每次呼叫 `_vendored_skip(rr, rng, paths=paths)`,三格各一次 | HIT |
| r2 b4 | test-guard 文字輸出的沒看清單無上限 | 讀 `_unseen_guard_lines` 逐檔列出 | HIT |
| g3 | 拿掉 `if not mech_only`、`lv.get("status") != "off"` 沒測試紅 | 讀測試:沒有 mech_only 與 lint off 的案例 | HIT |
| g4 | 設定解析三次、`_unseen_choice_cell` 讀 skip_dirs 跟 `_choice_skip_dirs_at` 分岔 | 讀 `_unseen_decl_cfg`、`_unseen_choice_cell`、`_unseen_lint_seen` | HIT |
| a2 | skip_dirs 讀工作目錄 | 讀 `_unseen_choice_cell` | HIT(放行,見處置) |
| s1 | 檔名可印字元原樣輸出 | 讀 `_unseen_guard_lines`(經 `_kill_esc`) | HIT(放行,見處置) |

## 根因分組

- G1 測試與文件耦合:c1 b1 i1 b2 i2 i3
- G2 沒有本分支改動時當成算不出來:b3 g2
- G3 常數的說法過頭(常數是「已認得」的宣告,不是加副檔名就會比):g1 a3
- G4 自帶第二份樹清單與快取:a1
- G5 vendored 重算:r1
- G6 清單沒上限:r2 b4
- G7 測試缺口:g3
- G8 設定解析分散:g4、a2
- G9 輸出面:s1

## 先查世界

- G6 清單上限:PRIOR-ART: 同類 CLI 多用固定上限加尾行「… and N more」,完整清單走機器格式。fallow 每段 10 筆加「... and N more」(https://docs.rs/crate/fallow-cli/2.27.5/source/src/report/human/check.rs);aditi 檔案清單 10 筆後「… and X more」(https://rolfedh.github.io/aditi/blog/2025/08/29/1425-improved-file-list-handling);Redocly `--max-problems` 預設 100(https://redocly.com/docs/cli/commands/lint)。採用:文字輸出列 20 支加「另 N 支」,`--json` 照列全部(機器讀,跟 Vale 的 JSON 全量同)。
- G4 樹清單:PRIOR-ART: 本檔既有 `_nodehome_list`(帶單次逾時),不新寫;沒有外部依據需要。
- G1 G2 G3 G5 G7 G8 G9:讀程式即可裁,屬本工具內部行為,沒查外部。

## 新機制的最小解理由

- 沒看清單上限常數(新):不加的最小解是「全列」,改動數百支 .cs 時提醒會把候選清單擠出畫面;`--json` 照全列,所以上限只影響人看的那份。
- 其他修補不新增機制(G4 刪掉自帶快取、改用既有函式)。

## 處置

- 折入(G1):c1 b1 i1 b2 i2 i3
- 折入(G2):b3 g2
- 折入(G3):g1 a3
- 折入(G4):a1
- 折入(G5):r1
- 折入(G6):r2 b4
- 折入(G7):g3
- 折入(G8):g4
- 放行:a2(計劃〈不做〉已寫明讀工作目錄:只提醒、不擋,沒有被推送提交自己改設定來繞過的動機;選擇點那道讀可信版本是為了擋)、s1(席位自標推論;輸出經 `_kill_esc` 跳脫控制字元,可印檔名原樣印跟候選清單既有做法一致;工具鏈威脅模型對外來文字回顯放行)
- refuted:none
