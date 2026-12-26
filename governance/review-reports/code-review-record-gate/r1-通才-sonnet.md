severity: major

通才席代碼審,範圍是快照 `r1-snapshot.patch`。共 3 條發現,都是 major,都在臨時 repo 重現過。

重現用的腳本跑的是我複製到臨時目錄的 `scripts/`,跑完臨時目錄已刪。下面的指令與輸出就是當時跑的內容。

## 發現

### 1. 同一批改動把新增告警閘放寬,嚴格模式就完全失效

severity: major
blocking: 是
依據: repro: `lumos code-loop check --strict --diff main..HEAD --at-sha <HEAD> --branch main --repo .`
```
對照組(.lumos/lint.json 是 {"py":["true {LINT_FILES} > {LINT_SARIF_OUT}"]},閘用預設 block):
擋下:判不清:新增告警檢查有 1 條命令沒跑完:true {LINT_FILES} > {LINT_SARIF_OUT}——…
rc=1

同上,同一個提交多加 .lumos/config.json = {"lint_new":{"gate":"warn"}}:
提醒:這次推送把新增告警閘從 block 放寬成 warn,照放寬前的設定判;放寬從下一次推送起生效
✅ code-loop check: OK——可以推(… tier=standard)
rc=0
```
引句:「strict = strict and cfg["mode"] == "block"」
file: `scripts/lumos:116823`

- **原因**:`_codeloop_lint_new_step` 讀的是工作目錄的設定。`_lint_new_verdict` 則用 `_lint_new_relax` 把有效模式拉回起點那一版(block),並印出「照放寬前的設定判」。嚴格判定沒跟著用有效模式,所以 `strict` 變成 False。
- **失敗場景**:合併請求把閘改成 warn 或 off,同時讓檢查命令跑不出報告(或改壞 `lint.json`),線上就綠了。
- **違反**:S5,「那道設成會擋時,沒能檢查要擋」。畫面上還寫著照放寬前判,實際沒有。
- **修法方向**:用判定結果的 `lv["mode"]`,或用同一支放寬判定算出有效模式後再決定 `strict`。`_lint_decl_broken` 那一段也要用同一個值。
- **測試**:`t_codeloop_strict_lint_undecided` 沒有「同批放寬」這一列。

### 2. 命令用 `PATH=…` 前綴時,工具有裝、只是跑失敗,也會被判成「確定沒裝」而放行

severity: major
blocking: 是
依據: repro: 同一條 `--strict` 指令;`lint.json` 是 `{"py":["PATH=<bin>:$PATH mylinter {LINT_FILES} > {LINT_SARIF_OUT}"]}`,`<bin>/mylinter` 存在且可執行,內容是 `exit 2`
```
✅ code-loop check: OK——可以推(分支 feat,版本 8ce65fed,tier=standard):tier=standard(非 high)
  提醒:新增告警閘:沒能完整檢查(跑了 0 條檢查命令、… 自動放行並記帳(1 條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)))
rc=0
```
引句:「words = [w for w in words if not re.match(r"[A-Za-z_][A-Za-z0-9_]*=", w)]」
file: `scripts/lumos:54234`

- **原因**:判定時把 `PATH=` 這個指派整個丟掉,再用目前程序的 PATH 問 `command -v mylinter`。查不到就記 `absent`,`_lint_new_unjudged` 便把它排除。
- **失敗場景**:專案宣告 `PATH=./node_modules/.bin:$PATH eslint …`。eslint 裝了,但設定壞掉或逾時。線上嚴格模式照樣綠,訊息還會說「沒裝 eslint」。
- **違反**:計劃寫的「確定沒裝才算沒裝,其他都是判不清」。實作符合「跳過環境變數設定」的字面,但這個前提在 `PATH=` 上不成立。
- **修法方向**:指派裡有 `PATH=`(或任何會改變查找的變數)時,回 None,當判不清。

### 3. 分不進五類的表態擋下,仍印合併提交範圍與 `--branch main`

severity: major
blocking: 是
依據: repro: 臨時 repo 分支上記好表態(evidence 填不存在的 `nofile.py:99`),造合併提交後跑 `code-loop check --strict --diff <p1>..<M> --at-sha <M> --branch main`
```
擋下:這次改動有 2 題效能檢核適用,但表態不完整(2 處)——分支 HEAD,版本 8f8b72af。
  - py-eventloop 證據對不上:nofile.py:99 在推送版本 8f8b72af 的樹不存在(未追蹤/未提交?)
  …
接下來(適用題算在 99493d63…..8f8b72af…,樣板用同一個範圍):
    lumos pitfalls --diff 99493d63…..8f8b72af… --dispositions-template --carry > /tmp/disp.json   # 填完:
    lumos code-loop dispositions /tmp/disp.json --branch main
rc=1
```
引句:「if case["case"] == "other":」
file: `scripts/lumos:104256`(分類回 None),`scripts/lumos:118039`、`scripts/lumos:118048`(舊訊息組指令的兩行)

- **觸發條件**:紀錄有效、分支跟上主線、程式沒再改,但某題沒答或證據路徑寫錯。這是很平常的情況。
- **照著做會怎樣**:`8f8b72af` 是 GitHub 產生的合併提交,使用者機器上沒有,第一條指令直接失敗。第二條會叫人把表態記在 `main` 名下。開頭還寫「分支 HEAD」。
- **違反**:計劃〈紅燈訊息〉明列的兩個要修掉的現況(「不印合併提交的編號」「補表態的指令也會寫成記在主線上」)。表格的「其他:照印原本的原因」只講原因,不該連舊指令一起帶出來。
- **修法方向**:嚴格模式下的合併提交,「其他」類也走佔位寫法(`<遠端>/main..HEAD`、不帶 `--branch`),原因清單照印。
- **測試**:沒有一支測試驗「其他」類印出的指令。

## 證據包逐筆

- 誤報: E7a5880c5d95d 理由:`governance/eval/pr-gate-replay/replay.py` 的寫檔用 `with Path(OUT).open(...)`,離開區塊就關。
- E `Efd5da2dd1c6e`(py-eventloop):表態記 na 成立。改到的都是跑完就結束的指令列程式,測試裡的 async 字串只寫進暫存專案。

## 固定席筆記

| 節點 | 判定 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不破壞。這次讓合併請求也查,推主線照舊查,範圍由 `ci-range` 給。 |
| `Systems/bound-tests-gate` ★INVARIANT★ | 不破壞。合約測試那一步沒改;線上照舊帶 `LUMOS_SKIP_BOUND_TESTS`,嚴格旗標沒動它「沒 run_cmd 就不擋」的行為。新增的「線上判不出就紅」段落與發現 1、2 不符。 |
| `Systems/測試假綠形態` ★INVARIANT★ | 不破壞。新測試多數先驗現場成立。發現 1、2、3 的形狀沒有測試覆蓋。 |
| `Systems/design-loop` ★INVARIANT★ | 不影響。設計審處置閘沒改。 |
| `Systems/lumos-cli-read` ★INVARIANT★ | 不影響。search 與讀取路徑沒改。 |
| `Systems/pitfalls-code-loop` ★RISK★ | 分級判法沒改,只在嚴格時把分級失敗改成擋。「檢查工具沒裝不算判不清」那段有發現 2 的缺口。 |
| `Systems/lumos-cli-lifecycle` ★INVARIANT★ | 不影響。re-inject 沒改。 |
| `Systems/guard-kill` ★INVARIANT★ | 不影響。guard kill 的離開碼與 `--json` 沒改。 |
| 其餘只列名的節點 | 改動沒碰它們管的行為;我沒逐篇開檔讀。 |

固定席沒有帶「⚠帶殘留」的合約,尾端也沒有「這次新增的殘留」段。

## 其他

- **表態記錄**:`py-eventloop na` 我同意。
- **我跑過的測試**:只跑了 `-k t_pr_gate_review_record_by_tier`,5 過 0 敗。其他測試沒自己重跑。
- **多留的一個檔**:我有一條指令把輸出導到 `/tmp/x_unused`,在我的臨時目錄之外。派工詞只准刪自己那一層,所以沒刪,請編排者處理。

總結:最高等級是 major。

實際型號:Claude Sonnet 5.6(`claude-sonnet-5-6`)
