severity: minor

## 發現

### F1〈be-api-compat〉嚴格模式下,新增告警那道設成 off 或 warn,只要判定出例外也會擋
severity: minor
blocking: 否
引句:「return None, f"新增告警檢查出例外({e.__class__.__name__}:{str(e)[:120]})"」
file: `scripts/lumos:116838`

- **原因**:修補前先看設定檔,只有 `gate=block` 才算嚴格。修補後改看判定結果裡的 `mode`,但出例外時沒有判定結果,`except` 分支只看 `--strict`。
- **失敗場景**:專案寫了 `{"lint_new":{"gate":"off"}}`(或 `warn`),線上帶 `--strict`,`_lint_new_verdict` 丟出例外。修前放行,修後回「判不清」並擋下。
- **合約對照**:計劃〈嚴格旗標〉把「整段出例外也算」寫在「新增告警那道設成會擋時」底下。這支函式自己的說明也寫「嚴格只管設成會擋的」。
- **測試缺口**:⑦c、⑦d 沒有「設成 off/warn 又出例外」這一格。
- **限制**:我只用替換函式的方式造出例外,沒找到會自然丟例外的輸入。

依據: repro: 同一個臨時 repo,把 `_lint_new_verdict_or_exit` 換成丟 `OSError` 的函式,分別載入修前 2f2764124 與修後 95b8cd569 的 `scripts/lumos`,呼叫 `_codeloop_lint_new_step(d, rng, "standard", True)`
```
off before raise -> None
off after raise -> 判不清:新增告警檢查出例外(OSError:故意)
warn before raise -> None
warn after raise -> 判不清:新增告警檢查出例外(OSError:故意)
block before raise -> 判不清:新增告警檢查出例外(OSError:故意)
block after raise -> 判不清:新增告警檢查出例外(OSError:故意)
```
歸因:有證據的修復回歸(上面兩版同一案例)。

### F2 高風險、表態擋下、其實沒有審查留痕時,紅燈的步驟清單漏掉「審查並記通過」
severity: minor
blocking: 否
引句:「and not (case["case"] == "other" and kind == "dispositions"))」
file: `scripts/lumos:104284`

- **失敗場景**:高風險分支做了表態,但有一題證據指到不存在的檔,而且從沒跑過 `code-loop pass`。表態那道先擋,分類落在「其他」,`need_review` 被強制設成否。
- **結果**:訊息印「照順序做」,只有「做表態」和「提交帳本再推」。使用者照做後再跑一次,會因為沒有審查留痕再紅一輪。
- **同型情況**:審查留痕比表態紀錄舊(記通過之後改過程式,再重做表態)時,依程式路徑一樣會漏,這一型我沒有實跑。
- **為什麼會漏**:分類只看表態紀錄,沒有去看審查紀錄在不在。測試 ③ 的前置是兩種紀錄都齊,所以沒碰到。

依據: repro: 臨時 repo 建高風險分支,`code-loop dispositions` 填 `nofile.py:99`、不跑 pass,做合併提交後跑 `code-loop check --strict --diff <p1>..<m> --at-sha <m> --branch main`(修後版)
```
擋下:紀錄在,但這一道沒過:有 2 題適用,表態不完整(2 處)。
...
接下來(在自己的分支上照順序做;<遠端> 用 git remote -v 查):
  1. 做表態(舊答案會帶進來,逐題看過):
  2. 提交帳本再推(只看分支上的帳,沒提交等於沒記):
```
歸因:有證據的原有漏查。修前版同一案例印的是舊的表態擋下訊息,也沒提審查。差別是修後的訊息以完整步驟清單的樣子出現。

## 機械證據逐筆
- 誤報: E7a5880c5d95d 理由:`replay.py:70` 用 `with` 開檔,離開區塊一定關;這支也不在修補差異裡。
- Efd5da2dd1c6e(py-eventloop 表態不適用):同意。修補動到的是一次跑完的指令列程式與測試,沒有事件迴圈。
- 秘密掃描是「沒檢查」,我也沒有另外掃。

## 固定席筆記
- **bound-tests-gate**:不影響。修補沒動合約測試的判定。
- **pitfalls-code-loop**:筆記補寫了「放寬時照放寬前判」,跟程式一致。F1 的例外路徑超出它講的「設成會擋」範圍。
- **測試假綠形態**:沒看到新增斷言缺現場前置。F1、F2 是少了一格案例。
- **design-loop、lumos-cli-read、guard-kill、lumos-cli-lifecycle**:不影響。修補沒碰處置閘、search、guard kill 或 CLAUDE.md 重注入。
- **code-loop 守衛 main-direct 盲區**:不影響。推主線的範圍算法沒改,只是把「在不在遠端主線」抽成共用函式。
- **只列名的固定席**:沒逐篇讀。
- **殘留**:附加段沒有殘留徽章,也沒有「這次新增的殘留」段,所以沒有要逐條答的。

## 角色卡
- **be-api-compat**:指令列參數沒變,`cmd_ci_range` 改簽名只影響內部呼叫。`--strict` 加 `--json` 時,「其他」類現在會多出 `merge_case` 鍵,是新增不是改名。行為面的變化見 F1。
- **be-authz**:沒有端點或資料權限的改動。

## 三問

**① 原問題有沒有修好(以下是有行為證據的部分)**

| 組 | 同一案例的結果 | 判定 |
|---|---|---|
| 工具沒裝的判法 | `PATH=/x no-such-x` 修前回 `no-such-x`(當成沒裝),修後回 `None`(判不清) | 修好 |
| 工具沒裝的判法(保留) | `no-such-x a.py \|\| true`、`\|\| :`、`;true` 兩版都回 `no-such-x`;`cd web && …` 兩版都回 `None` | 仍成立 |
| 同批放寬、設定檔開頭記號 | 修後 `t_codeloop_strict_lint_undecided` 60 過 0 敗(含 ⑦d、BOM 列);這兩組沒跑修前 | 修後成立 |
| 分不進幾類的擋下 | 修後 `t_pr_gate_other_reason_commands` 5 過 0 敗;修前同型情境印舊訊息(見 F2 的修前輸出說明) | 修後成立 |
| 三母以上合併 | 修後 `t_pr_gate_case_picks_latest_of_kind` 7 過 0 敗;沒跑修前 | 修後成立 |
| 遠端主線抽成共用函式 | 只讀過程式,沒跑 `t_pr_gate_range_unresolved`、`t_pr_gate_behind_mainline` | 未判定 |

`no-such-x a.py || true;`(結尾多一個分號)修後從「沒裝」變成判不清。方向是偏嚴,我沒有列為發現。

**② 正常、錯誤與相鄰路徑**:嚴格模式設成 block 的例外路徑兩版一致。off/warn 的例外路徑變了,見 F1。

**③ 新發現在兩版的結果**:F1 修前放行、修後擋下。F2 兩版都沒提審查。

**未驗範圍**:本機推送的保留案例(`-k t_prepush`、`-k t_code_loop`)、整套測試、31 個合併請求的重放、線上實跑都沒做。我不對整體有沒有回歸下保證。

臨時目錄 `/tmp/lumos-seat-work/code-review-record-gate/正確性-sonnet` 已刪。repo 內沒有改任何檔,`git status` 仍只有原本那五個未追蹤檔。
