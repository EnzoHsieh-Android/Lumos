# r4 折入結果(改稿代理交回原文)

r4 規格五組改動都折進計劃檔了。四道自查全過,但 spec-gate 有一處需要說明,見最後一節。

另外,`docs/.canary-log.jsonl` 和 `docs/.governance-log.jsonl` 在 git status 顯示已修改,不是我改的。

## 每條改了哪幾處

**一、取列與辨認 C#(C1、A1)**
- 範圍 1〈借什麼、不借什麼〉:原本是「選列判準跟選擇點那批一致」的散文。現在定一支取列函式 `_cs_lang_row(profile)`,從 `_choice_run_row` 拆出只取列的那一半,不看專案有沒有明寫宣告。
- 三處改叫它:進迴圈前的 fail-closed、`results` 迴圈、`_ran_evidence_check` 防呆。`_choice_run_row` 也改走它,落點同 `_cs_trx_run`(子三實作分支)。
- 新增常數 `_BOUND_CS_PROFILES = {"csharp-xunit"}`。profile 在集合裡、`_cs_lang_row` 回 None 時,判沒證據、原因碼 `no-reader`,不得退回 `Passed:` 判法。
- 同步改到:fail-closed 那一點、判定表第 1 列、介面段(單一來源與防呆)、S2 與 S7 條款、S2 預期值那列、〈落地順序〉依賴項與同分支那條、〈回退〉兩處、〈審計修正紀錄〉。

**二、共用函式參數(C2、A2)**
- 參數清單補齊 `cmd`、`cwd`、`timeout`、`keep_re`。
- 寫明保留 `started` 為 None 不傳給 `_kill_run`、上層目錄不存在退回系統暫存區。
- 「差異全部都是參數」加上 `keep_re`。兩邊的 bullet 各寫自己傳什麼:選擇點那批傳語言表那列的 `keep_re`,綁定測試閘傳 `_ran_evidence_re` 回的樣式。
- 跑法段的 `_kill_run(cmd, root…)` 改成 `cwd`。PRIOR-ART、S6 條款與預期值表同步改。

**三、提醒的通道(C3)**
- 改前:`hints` 在 `red`、`unfilterable` 走「跟該分支其他提示同一個通道」,和 S8 的標準輸出矛盾。
- 改後:所有分支一律印標準輸出,理由是推送前掛鉤靠「提醒:」開頭轉印、不靠通道。S8 預期值那列補「連同放行分支、標準錯誤沒有」。

**四、截斷量實際帳行(C4)**
- 擇「回呼用佔位值補 `ts`(25 字元)與 `commit`(40 字元),量出來只大不小」,不改 `_append_governance_log` 的介面。理由是它被很多閘共用,改介面牽連面大。
- S5 條款加「實際寫進帳的那一行不得超過 4096 位元組」。60 條那列的斷言改成量實際帳行(讀帳最後一行)。

**五、落點寫回項(A3)與落地前必驗**
- 範圍 2 加一條逐篇寫回清單:
  - `Systems/規格閘`:`_spec_gate_verdict` 多認的標記,加併進 `_ENV_MISSING_WHYS` 的兩句。
  - `Systems/代碼審修正關卡`:第 4、5 項,修法在前、截 200 字的取捨。
  - 預設 `Systems/bound-tests-gate`:判定表、事件欄位、`_cs_trx_run`、取列函式、`hints` 等。
- 〈落地順序〉落地前必驗補一格:NUnit 泛型測試類別在 `.trx` 的 `className` 長相。

最後在〈審計修正紀錄〉加了「r4 設計審(2026-12-07)」一段,涵蓋破例第四輪、兩席、7 條全 minor 全折、迴圈收斂,以及代決的標註。

## 預期值表新增與改動

- **新增 3 列:**
  - S6:`started` 為 None、上層目錄不存在。
  - S7:語言表拿掉 C# 列、輸出含 `Passed: 3`,判 `no-reader` 而不判綠。
  - S7:對 `_cs_lang_row` 問四次(四種輸入),並確認 `_choice_run_row` 與綁定測試閘取到同一列。
- **改動 4 列:** S5 的 60 條那列、S6 的共用函式那列、S7 的語言表拿掉 C# 列那列、S8 的 `red`/`unfilterable` 那列。

## 我自己決定的地方

1. 量長度用佔位值法(見第四條),沒有讓 `_append_governance_log` 開出口。
2. 取列函式名取 `_cs_lang_row`,常數名取 `_BOUND_CS_PROFILES`,都標明「名字照實作定」。
3. 泛型類別名稱那一條,規格只說「驗不到就寫進〈實務隱患〉並加回頭條件」。我現在就加了一條〈實務隱患〉,在〈到期重看〉加了一行 REVISIT,綁既有測試名 `t_bound_tests_cs_trx_evidence`、`[by:2027-06-30]`,因為目前確實沒有樣本。
4. 「驗得到但對不上就寫成限制、說明教改綁方法名」是我補的處置寫法,規格沒講。
5. `_cs_lang_row` 在〈回退〉列為「留著」,和 `_cs_trx_run` 一樣,因為選擇點那批在用。`_BOUND_CS_PROFILES` 是本篇獨有,回退時拿掉。
6. 「`red`、`unfilterable` 的其他提示可能走標準錯誤」這句,我引用 r4-intake 的判讀,沒有逐行對程式驗證。

## 自查結果與規模

- `lumos lint`:0 問題。
- `lumos refcheck`:對得上 10、missing 0。
- `lumos prose-lint`:沒掃到模糊措辭。
- `lumos spec-gate`:rc0,條款 10、預期值表 48 列。**但「跑:8 條綁了測試但全懸空,沒東西可跑」**,條款綁的 `t_bound_tests_cs_*` 測試名在 `scripts/test_lumos.py` 找不到(S6、S7、S8、S10 都有列出)。這是設計階段的既有狀態,測試等實作才會建,不是這次改稿造成的。
- 計劃總行數 413(改前 395),條款 10,預期值表 48 列。

臨時目錄已用規定的字面指令刪掉。

改的檔:`/Users/enzo/harness/lumos-csharp-l3/docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`
