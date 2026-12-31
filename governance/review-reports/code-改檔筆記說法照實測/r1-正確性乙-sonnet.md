severity: major

## F1 這個提交有 5 支受簽章保護的檔案跟基準不一致,推送會被擋

severity: major
blocking: 是
引句:「# 2026-12-31 改字前留下的對話紀錄還在,兩種字樣都要認」
file: `scripts/lumos_tests/test_045_bound_tests.py:1259`
依據: repro: python3.14 scripts/lumos anchor verify

```
(輸出末段)
  scripts/lumos_tests/test_026_quote_full.py(期望 a73e0b72d0b8f2ac… 實際 85ff2a53c467817c…)
  scripts/lumos_tests/test_045_bound_tests.py(期望 bca208075fbc44a5… 實際 fda6de275c2010ef…)
是刻意改的 → 用這個 repo 裡那份 lumos 重新核可並留理由:
    python3.14 scripts/lumos anchor approve --note "<理由>"
(它寫出的帳)"5 個驗證器檔跟基準線不一樣:scripts/hooks/claude/lumos-entry-hook.py, scripts/hooks/claude/impact-hook.py, scripts/lumos_tests/test_019_impact_hook.py, scripts/lumos_tests/test_026_quote_full.py"
```

- **失敗情境**:在 HEAD `4349236a1` 上直接推送,pre-push 跑 anchor verify 就擋下。`git diff --stat d7265f946..HEAD -- governance/anchors` 是空的,提交裡沒有重新核可。
- **處理方式**:這一步通常需要使用者同意簽章,可能是作者刻意留到推送前做。若是如此,推送前要補上,並跟功能放在同一個提交。

## F2 漏改一句「動手前判」,跟同一節改過的說法打架

severity: minor
blocking: 否
引句:「天花板:trigger 人寫(GIGO)、regex 假陽假陰、命中=「可能相關」非定論(Claude 動手前判)」
file: `skills/lumos-project-notes/reference.md:324`
依據: file: `skills/lumos-project-notes/reference.md:314`

第 314 行已改成「用編輯工具改檔時附的,改完那一次才看得到」,十行後仍寫「Claude 動手前判」。讀者會以為事故提示在改之前就到手,於是不先跑 `lumos impact`。

## F3 多份技能檔把沒驗過 Codex 的行為寫成通則

severity: minor
blocking: 否
引句:「改檔時 hook 也會附一份,但改完那一次才看得到、只列你碰到的檔,所以動手前自己跑」
file: `skills/lumos-project-notes/SKILL.md:35`
依據: file: `scripts/templates/graph-discipline.md:14`

- **不一致處**:範本、開場提醒、`commands/02`、`commands/08` 都寫了「Codex 沒驗」。`SKILL.md:35`、`reference.md:314` 以及各 idioms 技能的「改完那一次才看得到」都沒加這句。
- **失敗情境**:用 Codex 的讀者會把它當成已驗事實。圖譜 `codex-harness` 的 FACT 明寫這件事沒驗過。
- **影響範圍**:照「動手前自己查」去做不會做錯,只是說法精度問題。

## F4 改檔提醒掛鉤裡還有「動手時」的舊說法

severity: minor
blocking: 否
引句:「拿這次改動對照上面這些筆記:會不會影響到它們講的事?」
file: `scripts/hooks/claude/impact-hook.py:657`
依據: file: `scripts/hooks/claude/impact-hook.py:657`

- **模型看得到的字**:第 656、657 行的棧別檢核標題仍是「動手時順答這幾個問題」。這段跟收尾指示在同一份附文裡,模型改完才看到。實際輸出會是上面叫它「動手時」答,結尾又叫它拿已做的改動對照。
- **順帶過期的註解**:第 527 行的 docstring「尾加動手前分析指令」,以及第 610 行「不說『動手前』」的理由,都已經過期。

## 鏡頭結果

- **掛鉤字樣有沒有下游靠它解析**:
  - 靠它解析的只有 `recount.py`,新舊兩種事故標題和收尾句都認得。
  - 「必看——」標頭沒改,所以 `parse_pins` 與 Codex 掃描不受影響。
  - 帶舊事故標題的 `build_additional_context` 那條路,全 repo 只有定義和測試在呼叫,執行時走不到。
- **測試抓不抓得到錯**:照程式推演,拿掉新舊任一種認法,`test_045` 的 ①、⑤ 或 ⑥ 會紅。我沒有實際做改壞實驗。
- **範本與衍生檔**:範本每一個非空行都在 `CLAUDE.md` 和 `AGENTS.md` 裡,缺 0 行。
- **spec-decisions 兩份紀錄**:用關鍵字掃 email、金鑰樣式與本機路徑沒有命中。命中「繞過」的是未採用的先擋一次設計的取捨描述,不是現有漏洞的重現步驟。JSON 可解析。

## 固定席分組判定

| 節點 | 判定 |
|---|---|
| 改檔前推播、codex-harness | 不破壞。只改字,判斷邏輯沒動。Codex 說法精度見 F3。 |
| lumos-cli-read(search 預設排除 superseded) | 不影響。`scripts/lumos` 只改模組說明與一行註解。 |
| 測試假綠形態 | 不破壞。⑥ 帶了「舊字樣確實在輸入裡」的前置斷言。 |
| design-loop、bound-tests-gate | 不影響,處置閘與合約測試閘的邏輯沒動。 |
| README圖產生器、測試執行器 | 不影響。圖產生器的 diff 在另一包,我沒細看。 |
| 只列名的其餘節點 | 沒逐篇打開。 |

角色卡:`be-api-compat` 看的是新舊字樣相容,沒問題;`be-authz` 不適用。

## manifest 與既有告警

- `recount.py`、兩支掛鉤、`scripts/lumos` 的 ruff 項目是複雜度、一行多句、時區等風格類,判為跟本次改字無關,沒逐條開檔。
- `test_019_impact_hook.py:1497` 的 `fr/json-shape-unchecked` 不是這次造成的,那一行沒改。它也不是真隱患:讀的是測試自己掛鉤的輸出,形狀錯了測試本來就會紅。
- 證據包沒有任何 `E` 條目;秘密掃描是「部分沒檢查」。

## 範圍

- **讀過**:2of2 的掛鉤、主程式、三支測試、範本與技能各段,以及 `recount.py` 的相關函式。
- **沒讀完**:`spec-decisions` 兩個檔只抽看開頭和部分條目,加關鍵字掃描。
- **跑過的測試**:`-k` 分別跑 `t_lens_recount`(111 passed)、`t_impact_hook_inject`(15)、`t_impact_hook_incidents`(13)、`t_impact_hook_stack`(16)、`t_impact_hook_v11`(12),全部 0 failed。沒跑全套。

## 我在原 repo 留下了一個檔,要請你處理

我跑 `anchor verify` 時,它在原 repo 自動寫了一筆擋下紀錄,違反了「不准改任何檔」。檔案是未追蹤的 `/Users/enzo/orca/workspaces/lumos-toolchain/notes-before-work/docs/.ledger/governance/20261231T084200180430Z-13b9a9ef.jsonl`。

依刪檔限制我沒有刪它。請編排者確認後刪掉,或決定保留。我沒有用到自己的臨時目錄,那裡沒有東西要清。
