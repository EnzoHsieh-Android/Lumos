severity: major

## 發現 1:嚴格模式會把「沒查成」誤判成「工具沒裝」,線上新增告警閘照樣放行

severity: major
blocking: 是

引句:「return first if r.returncode != 0 else None」

file: `scripts/lumos:54234`(去掉 `VAR=` 詞)、`scripts/lumos:54244`(回傳缺的工具名)、`scripts/lumos:116797`(帶 `absent` 的紀錄不算沒跑完)

依據:無對應的證據包編號。

`_lint_new_cli_missing` 只看命令切出來的第一個詞。下面兩種常見寫法會切出一個「`command -v` 查不到」的詞:

1. `ROOT=$(git rev-parse --show-toplevel) && …`
   - `shlex` 把它切成 `ROOT=$(git`、`rev-parse`、……
   - 第一個詞被當成環境變數設定丟掉,於是判成「沒裝 `rev-parse`」。
2. `source .venv/bin/activate && ruff …`
   - 線上 Ubuntu 的 `/bin/sh` 是 dash,沒有 `source`,所以判成「沒裝 `source`」。
   - macOS 的 `/bin/sh` 認得 `source`,本機跑得好好的,不會有人發現。

只要判成沒裝,`_lint_new_unjudged` 就不算它,`--strict` 放行。之後這條命令不管因為什麼失敗(逾時、工具壞掉、拉不到規則),結果都一樣是綠的。

**攻擊路徑**
- **誰**:專案維護者,或照常操作的 AI,沒有惡意。
- **從哪**:編輯 `.lumos/lint.json`。
- **送什麼**:上面任一種寫法的檢查命令。
- **拿到什麼**:合併請求與推主線兩趟的新增告警後盾被走過。檢查一次都沒跑成,結果仍是 `✅ 可以推`、rc=0。

**實測**(臨時 repo,本工作樹的 `scripts/lumos`,`code-loop check --strict --branch main`):

| `.lumos/lint.json` 裡的命令 | 結果 |
|---|---|
| `false {LINT_SARIF_OUT} {LINT_FILES}`(對照) | rc=1,判不清 |
| `ROOT=1 && /usr/bin/false …`(對照) | rc=1 |
| `ROOT=$(git rev-parse --show-toplevel) && false …` | **rc=0**,只印「跑了 0 條檢查命令、……自動放行並記帳」 |

- `source` 那一種我只驗了兩件事:`/bin/dash -c 'command -v source'` 回 127;本機(macOS)上函式回 `None`。沒有在 Linux 上跑完整流程。
- 實作照著計劃的規則寫(第一個詞加 `command -v`)。規則的本意是「確定沒裝才算沒裝,其他都是判不清」,這兩種寫法違反了本意。
- 等級的理由是,這個洞不會執行任意碼,也不外洩資料。我依「非刻意、一步就繞過守衛、四件填得出」列 major。編排者若嚴格套嚴重度錨,可以降為 minor。

**修法方向**
- 命令的前置 `VAR=` 值含 `$(` 或反引號,或切出來的括號不成對時,一律回 `None`。
- `source` 這類「某些殼層才有的內建詞」永遠不算沒裝。
- 兩種寫法各補一支測試。

## 發現 2:判不清的擋下訊息原樣印出子程序的錯誤輸出(推論)

severity: minor
blocking: 否

引句:「return {"blocked": True, "reason": f"判不清:{str(why).replace('(fail-open)', '')}", "tier": tier or "unknown", "reason_kind": "not_judged"}」

file: `scripts/lumos:116746`、`scripts/lumos:117834`

依據:無對應的證據包編號。

- `why` 可能是 `pitfalls 失敗: {r.stderr[:120]}`、例外訊息 `{e}`,或 `dv['error']`。這些沒有經過 `_out_clean` 或 `_kill_esc`,就由 `_cl_say_unjudged_block` 印進線上紀錄。
- 同一段訊息裡的命令名與檔名都有跳脫,只有這幾個來源沒有。換行開頭的 `::…` 會被 Actions 當成工作流程指令,AI 讀紀錄時也會看到原文。
- **推論**:我寫不出實際能利用的路徑。能讓合併請求那趟的 stderr 帶任意字的人,本來就能改該趟執行的 `scripts/lumos`。
- 建議:在 `_codeloop_not_judged` 一處套 `_out_clean`。

## 看過、不列為發現

- **①提示注入**:
  - 紅燈訊息點名的檔名經過 `_kill_esc`。
  - 帳本裡的迴圈編號經過 `_out_clean` 加 `shlex.quote`。
  - `git add` 的路徑是常數。
  - `<遠端>/{mainline}` 沒加引號,但分支名是 repo 擁有者設的預設分支,不報。
- **②流程檔與範本**:
  - 事件字串全部走 `env:`,沒有 `${{ }}` 直接拼進指令。
  - `ci-range` 寫進 `$GITHUB_OUTPUT` 的值裡,分支名不能含換行。
  - `permissions: contents: read` 沒變,沒有 `pull_request_target`,沒有引用密鑰。
  - 合併請求那趟執行的是請求方的程式碼,這是 `pull_request` 本來就有的性質。
  - `command -v` 的詞有字元白名單,用位置參數傳,沒有殼層注入。
- **新檔的密鑰與信箱**:對快照掃了常見權杖、私鑰、Gmail 樣式,沒有命中。
- **`replay.py`(E7a5880c5d95d)**:這是評測用的一次性腳本,命令都用參數清單傳,沒有資安面。檔案沒關是資源問題,不歸我。
- **E(py-eventloop)**:併發類,不歸資安席。
- **秘密掃描**:證據包記「沒檢查(off)」,我上面的樣式掃描不能取代它。
- **順手提(不算發現)**:範本對「目標不是預設分支的合併請求」是略過。疊著開的合併請求在父分支刪掉後,會自動改目標到預設分支,舊的綠燈會留著,合併前不會查。計劃已明寫接受這個代價,範本註解也有寫;推主線那趟事後仍會紅。

## 固定席筆記逐條

| 節點 | 回答 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 這次讓合併請求那趟也查,缺口是縮小的。新的漏口只有發現 1(限新增告警那一道)。 |
| `Systems/bound-tests-gate`(合約) | 合約測試那段判定在這份 diff 沒改,紅了照擋。線上照舊設 `LUMOS_SKIP_BOUND_TESTS`。沒有違反。 |
| `Systems/測試假綠形態`(合約) | 屬測試品質,不在資安範圍。我只看到 `test_pr_gate.py` 的合併提交形狀有前置斷言,沒有逐支驗。 |
| `Systems/design-loop`(合約) | 處置閘沒有改動,不牽涉。 |
| `Systems/lumos-cli-read`(合約) | `search` 的濾網沒有改動。 |
| `Systems/pitfalls-code-loop`(風險) | 分級邏輯沒改。嚴格模式下 `pitfalls` 失敗改成擋下;訊息跳脫問題見發現 2。 |
| `Systems/lumos-cli-lifecycle`(合約) | 重新注入區段的程式沒有改動。 |
| `Systems/guard-kill`(兩條合約) | 離開碼順序與 `--json` 輸出都沒有改動。 |
| 其餘超出上限、只列名的節點 | 沒有逐篇讀。 |

**其他**
- 我沒有跑任何既有測試,只跑了上述臨時 repo 實驗。
- 自己的臨時目錄已刪。
- repo 裡沒有改任何檔。

實際型號:claude-sonnet-5-6
