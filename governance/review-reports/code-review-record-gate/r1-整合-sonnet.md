severity: major

整合與知識同步審查的結果是:一條 major(S5 有一列預期值,測試沒守住),其餘五條是 minor,多半是文件對不上。健檢範本我只讀過程式和它的測試,沒找到貼到 Actions 消費專案會壞的地方。紅燈訊息裡印的指令我沒有逐句實跑,現有測試也只比對字串。

## 發現

### F1 「找不到的舊頂端照常換起點」沒有測試守著
severity: major
blocking: 是
依據: rule:Projects/合併前查審查留痕_計劃#S5
file: `scripts/lumos_tests/test_pr_gate.py:580`、`scripts/lumos` 的 `_codeloop_strict_range_bad`
引句:「check("③起點 40 個 0 → 照現有規則換起點、不因此紅", rc == 0, out[-800:])」

- 預期值表 S5 的這一列寫「起點是 40 個 0,**或找不到的舊頂端**」要換起點後正常判,來源欄寫強制推送是合法情況。測試只餵了 40 個 0。
- 我把例外條件收窄成只認 40 個 0(改在臨時複本),`t_codeloop_strict_undecided` 仍是 19 passed、0 failed。
- 改壞之後,強制推送主線、舊頂端在線上複本找不到時,線上會紅成「判不清:範圍的起點 … 不是提交」。
- 現在的程式行為是對的,缺的是測試。建議在 ③ 補一列 `rng="de"*20 + "..HEAD"`,預期 rc 0。
- 我只跑了這一支測試。其他帶 `--strict` 的測試在 `test_pr_gate.py`,讀下來起點都是真的提交或 40 個 0,沒有跑它們來驗。

依據: repro: 複製 `scripts/` 到臨時目錄,把 `_codeloop_strict_range_bad` 的 `not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", rg[0])` 改成 `rg[0] != "0" * 40`,跑 `python3.14 scripts/test_lumos.py -k t_codeloop_strict_undecided`。再在兩個提交的小專案分別用原版與改壞版跑 `code-loop check --strict --diff <40 個 de>..HEAD --branch main --repo <小專案>`。
```
(改壞版跑測試)
  ✓ ③起點 40 個 0 → 照現有規則換起點、不因此紅
19 passed, 0 failed
(原版)
✅ code-loop check: OK——可以推(分支 main,版本 9ae6b2c8,tier=standard):tier=standard(非 high)
(改壞版)
擋下:判不清:範圍的起點 dededededededededededededededededededede 不是提交——分支 main,版本 9ae6b2c8。
```

### F2 驗證紀錄寫重放了四道,腳本實際只跑三道
severity: minor
blocking: 否
依據: file: `governance/eval/pr-gate-replay/replay.py:53`
引句:「| 每個多花的時間(四道加算範圍) | 17.9 到 57.7 秒,中位數 40.1 秒;同一台機器另有測試在跑,偏慢 |」

- `replay.py` 只叫 `ci-range`、`code-loop check`、`note-shape`、`drift check`,沒有 `reread-check`。jsonl 每筆也只有這四欄。
- 我用 jsonl 重算,17.9、57.7、40.1 正是這四欄相加,所以是「三道加算範圍」。接手的人會以為回頭重讀那步的耗時量過了。
- 同一篇的〈重演〉說「跑的是流程檔裡那幾步的原文」,清單裡列了「分級失敗」。那一項其實是在同一個程序裡換掉函式測的(`_prg_strict_inproc`),沒有經過流程檔。

### F3 問題單已結案,但它列的第二種證據找不到紀錄 ⚠
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Verification/合併請求查審查留痕重放與重演_2026-12-26.md:33`
引句:「所以改成兩種證據:本機用真的合併提交形狀跑流程檔原文、同一個重演送到 GitHub 的機器跑。」

- 問題單改成 `status: done`,結案條件是上面這兩種證據。
- 驗證紀錄只寫了本機那一種。整份 diff 裡沒有送到 GitHub 機器跑的任何紀錄。
- ⚠ 我判不準是沒跑,還是跑了沒記;開 PR 後的 CI 也會跑這些測試。沒跑就先別結案,跑了就把執行編號補進驗證紀錄。

### F4 計劃說紅燈訊息會教怎麼處理包裝命令,程式沒有這句
severity: minor
blocking: 否
依據: file: `scripts/lumos:117834`
引句:「紅燈訊息講:在線上裝好那支工具,或把命令改成直接叫它。」

- 情境:消費專案的宣告是 `npx eslint …`,線上沒裝 eslint,嚴格模式判不清而紅。
- `_cl_say_unjudged_block` 只印「照上面講的那一樣修好(設定檔、檢查工具、完整歷史)再推」。整支 `scripts/lumos` 搜不到「改成直接叫」或「在線上裝好」。
- 使用者看不出紅的原因是包裝寫法。補上那句,或改掉計劃的說法。

### F5 指令總目錄漏了 `ci-range`
severity: minor
blocking: 否
依據: file: `skills/lumos-project-notes/commands/INDEX.md:40`
引句:「推送範圍（`ci-range` 線上流程核對取出的提交、算後盾要查的範圍；」

- `reference.md` 說 `commands/INDEX.md` 是 117 個指令的總目錄。
- INDEX 第 40 行列了 `push-range`、`push-summary`,整個檔沒有 `ci-range`。`06-代碼審與推送.md` 有寫,但從總目錄查不到。

### F6 舊計劃留著「PR 上照舊不跑」的原句,只在後面加括號
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/安全主張驗收閘_計劃.md:583`
引句:「（2026-12-26 起合併請求那趟也跑這一道，見 [[Projects/合併前查審查留痕_計劃]]。）」

- 同一行的粗體標題仍是「PR 事件不跑這一道」,並說「所以本篇不定 PR 的起點」,跟括號裡的話相反。
- 只讀標題或用搜尋撈到這行的人會拿到舊結論。建議把原句改寫成「當時的決定」。

## 條款與預期值表的覆蓋
- S1–S4、S6、S7、S9–S11 都有對應的行為測試。S8 是人工重放,見 F2。
- S5 除了 F1,另有兩項沒有直接案例:
  - 「檢查命令逾時」只用「沒有報告」代替。
  - 「題庫檔不在 → 不因此紅」在 `test_pr_gate.py` 沒有對應列。
- 後兩項我沒有做改壞實驗,只當觀察,不另立發現。
- 健檢範本:兩步的條件、補本機主線、`develop` 當預設分支、五種略過情境,`t_doctor_ci_review_step_hint` 有實際執行。我沒有另外重跑它。

## 證據包與表態
- 誤報: E7a5880c5d95d 理由:`replay.py:70` 用 `with Path(OUT).open(...)`,離開區塊就關檔。
- 誤報: Efd5da2dd1c6e 理由:改到的是跑完即結束的指令列程式;`_PRG_STD` 那段 async 只是寫進暫存專案的文字。
- 表態 `py-eventloop na`:同意,理由同上。

## 固定席筆記
| 節點 | 判定與理由 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不影響。推主線那趟的 before、sha、branch 跟原本一樣,只是改由 `ci-range` 印出。 |
| Systems/bound-tests-gate(合約) | 不影響。線上仍設 `LUMOS_SKIP_BOUND_TESTS`,嚴格旗標不改合約測試的判定,本機不帶旗標。 |
| Systems/測試假綠形態(合約) | 新測試多半有前置斷言;F1 是現場沒造到的那一型。 |
| Systems/design-loop(合約) | 不影響。沒改到處置閘。 |
| Systems/lumos-cli-read(合約) | 不影響。沒改到 search。 |
| Systems/pitfalls-code-loop | 不破壞。合併側認定沒放寬,紅燈分類只改說法,筆記新段落與此一致。 |
| Systems/lumos-cli-lifecycle(合約) | 不影響。沒改到 re-inject。 |
| Systems/guard-kill(合約) | 不影響。沒改到 guard kill 的離開碼或 `--json` 輸出。 |
| 只列名的其他節點 | 不在固定席展開範圍。我只另外查了存量漂移守衛與筆記內容閘的改寫段,跟流程檔一致。 |

這批沒有帶殘留徽章的合約行,尾端也沒有「這次新增的殘留」段。

我的臨時目錄 `/tmp/lumos-seat-work/code-review-record-gate/整合-sonnet` 已刪除,repo 內沒有改任何檔。

總結 max severity: major

實際型號:claude-sonnet-5-6
