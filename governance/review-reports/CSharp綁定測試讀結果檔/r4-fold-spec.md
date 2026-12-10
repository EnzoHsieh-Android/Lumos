# r4 折入規格(CSharp綁定測試讀結果檔)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。席位原報告在同目錄 `r4-正確性-sonnet.md`、`r4-架構對齊-sonnet.md`,判讀在 `r4-intake.md`。本規格與它們衝突時以本規格為準並回報。

規矩同 `r1-fold-spec.md` 開頭那段(只用 Edit;frontmatter 只准 `python3.14 scripts/lumos set/append`;不寫程式行號;條款句式 `當…時…應…不得…` 加 `[test:]`、綁本篇既有 `t_bound_tests_cs_*` 測試名、不新增測試名;同一件事所有出處一起改一致)。〈審計修正紀錄〉加一段「r4 設計審(2026-12-07)」:破例第四輪、只審第三輪折入差異、派架構對齊與正確性兩席(設計審編制沒有資安席,0b 同意)、7 條全 minor 全折、迴圈收斂;代決寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。

## 一 取列與辨認 C#(C1、A1)

- 定一支取列函式(名字由計劃定,例如從選擇點那批 `_choice_run_row` 的迴圈拆出「只取列」那一半,不看專案有沒有明寫宣告):輸入 profile 名,回語言表裡 `profile` 對上且 `run_env` 為真的那一列,沒有回 None。本篇所有「取語言表那一列」的地方(進工作迴圈前的 fail-closed、results 迴圈判走不走判定表、`_ran_evidence_check` 的防呆)都叫它;選擇點那批的 `_choice_run_row` 也改走它(落點同 `_cs_trx_run`:子三實作分支 rebase 後在那個分支改)。
- 列不在時怎麼認出是 C#:寫明一個常數(放主線,例如 `_BOUND_CS_PROFILES = {"csharp-xunit"}`),平台 profile 在這個集合裡而取列函式回 None → 判沒證據、原因碼照語言表缺列那一句(fail-closed),不得退回 `_ran_evidence_check` 的 `Passed:` 判法。S7 與預期值表那列跟著寫清楚;〈回退〉與範圍 2 的還原清單補這個常數。

## 二 共用函式參數(C2≈A2)

- `_cs_trx_run` 參數清單補齊:`cmd`、`cwd`、`timeout`、`keep_re`(兩邊各傳自己的:選擇點那批傳語言表那列的 `keep_re`、綁定測試閘傳 `_ran_evidence_re` 回的樣式),以及已有的語言表那列、前綴、上層目錄、`started`、`read`、`read_nonzero`。
- 寫明兩項既有行為要保留:`started` 為 None 時不傳給 `_kill_run`(選擇點那批既有測試的替身沒有這個參數);上層目錄給了但不存在時退回系統暫存區(同 `_ChoiceCsRun.run` 的 `os.path.isdir` 退回)。
- 改正「差異全部都是參數」那句,把 `keep_re` 列進去。

## 三 提醒的通道(C3)

- `hints` 一律印到標準輸出(所有分支),理由:推送前掛鉤用「提醒:」開頭的行轉印,不靠通道;放行分支本來就是標準輸出。正文「跟該分支其他提示同一個通道」那句改掉,S8 與預期值表維持標準輸出。

## 四 截斷量實際帳行(C4)

- 寫明量長度時要補上 `_append_governance_log` 自己加的 `ts` 與 `commit` 兩欄(例如量的時候用同格式的佔位值),或讓 `_append_governance_log` 提供量長度的出口(擇一,寫理由);S5 那列斷言改成量實際寫進帳的那一行。

## 五 落點寫回項(A3)與落地前必驗

- 範圍 2 加一行逐篇列出寫回什麼:`Systems/規格閘` 寫 `_spec_gate_verdict` 多認的標記與推送前判逃逸併進 `_ENV_MISSING_WHYS` 的兩句;`Systems/代碼審修正關卡` 寫第 4、5 項說明修法在前、截 200 字的取捨;判定表、事件欄位(`cs_items`、`cs_reasons`、`lang`)、`_cs_trx_run`、取列函式的家寫明是哪一篇(預設 `Systems/bound-tests-gate`)。
- 〈落地順序〉落地前必驗補一格:NUnit 泛型測試類別在 `.trx` 的類別名長相(帶不帶 `` `1 `` 或 `<T>`),驗不到就照實寫進〈實務隱患〉並加回頭條件。

## 交回前自查

`python3.14 scripts/lumos lint Projects/CSharp綁定測試讀結果檔_計劃`(0 問題)、`python3.14 scripts/lumos spec-gate Projects/CSharp綁定測試讀結果檔_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。交回列:每條改了哪幾處、改前→改後各一兩句;預期值表新增與改動的列;自己決定的地方;計劃總行數、條款數、預期值表列數。
