severity: major

## F1 推送閘不掃的檔,提示仍說「由新增告警閘另外判」,測試還把這句錯話釘成斷言
severity: major
blocking: 是
引句:「        tail = f";這次新帶進的告警由推送前的新增告警閘另外判,先跑 lumos lint-new --diff {rng} 看"」
file: `scripts/lumos:70469`(降級只看命令有沒有佔位,沒看檔案推送閘掃不掃)
失敗場景:
- `_lint_gate_covers(cmd)` 只判命令。推送閘還會用 `_stack_changed_ok` 濾檔,測試檔、`governance/review-reports/`、簿記檔、`.md/.txt/.rst` 都不掃。
- pitfalls 餵給檢查工具的 `added` 沒經過這個濾網。
- 所以測試檔上的告警會被算成「推送閘接得住」而不進分級。人讀提示卻說閘會另外判,實際上 `lint-new` 回 no-files(沒要掃的檔)。
- 測試 ②測試檔 的斷言 `"另外判" in out` 把這句錯話釘住了。
- 這正是 repair-1 要消掉的那種話:提示說有人判,實際沒人判。repair 只補了閘的模式(warn/off/環境變數),沒補閘不掃的檔。
- 議題的〈代價〉只寫了測試檔,沒提 review-reports 與 `.md/.txt` 這幾類。
重現(臨時 repo,`.lumos/lint.json` 的 py 宣告帶 `{LINT_FILES}`,只改 `tests/test_a.py`):
```
pitfalls --diff HEAD~1..HEAD --json:
  base(2263c81): tier=high
  old(2140b54):  tier=light
  new(5b76205):  tier=light, lint_not_in_tier=1
人讀輸出:  檢查工具報的 1 條不算進分級...;這次新帶進的告警由推送前的新增告警閘另外判...
code-loop check:  tier=light blocked=False
lint-new --diff HEAD~1..HEAD:  這次沒有檢查,是刻意的:這次改動沒有要掃的程式碼檔或依賴宣告檔(狀態 no-files)
```
`governance/review-reports/x/a.py` 的結果相同:base=high,old=new=light,lint-new 回 no-files。

歸因:有證據的原有漏查。修前版(2140b54)的提示是寫死的「另外判」,輸出相同,repair 沒改變也沒補到這個情境。分級掉到 light 是主修補(2263c81 到 2140b54)的結果,兩版一致。
未判定:`.md` 的情境我只讀程式推論(`_stack_changed_ok` 排除 `.md`),沒有實跑出命中。我的假檢查工具報在第 2 行,而 README 新增的是第 4 行,所以沒命中。

## F2 提示讀閘模式的方式漏掉 `_lint_new_relax`,放寬閘門的那次推送會說反話
severity: minor
blocking: 否
引句:「    mode = _lint_new_config(repo_root)["mode"]」
file: `scripts/lumos:47688`(`_lint_new_relax`:這次推送把閘從 block 放寬時,閘照放寬前的值判)
失敗場景:
- 這個函式的 docstring 寫「讀法同 `_lint_new_verdict`」,但只讀工作目錄的 `.lumos/config.json`。
- 閘實際在這次推送放寬時照起點版的 block 判,提示卻讀到新值 off,印「沒有人判」。
重現:提交 1 的 gate=block,提交 2 把 gate 改成 off 並新增一條告警。
```
pitfalls --diff HEAD~1..HEAD:  ...新增告警閘已關掉(設定 off 或 LUMOS_SKIP_LINT_NEW=1),這些告警推送時沒有人判
code-loop check:  blocked=true,reason_kind=lint_new,mode=block,並印「放寬從下一次推送起生效」
```
歸因:有證據的修復回歸。修前版(2140b54)同一現場印的是「另外判」,在這個現場是對的。新函式才把它改錯。
範圍窄(只在放寬閘門的那一次推送),而且閘本身仍會擋,所以標 minor。

## F3 提示裡的 `lumos lint-new --diff <範圍>` 沒有測試守
severity: minor
blocking: 否
引句:「        tail = f";新增告警閘設成 warn,推送時只提醒不擋,先跑 lumos lint-new --diff {rng} 看"」
file: `scripts/test_lumos.py:17216`(只斷言「只提醒不擋」「沒有人判」「另外判」,沒斷言指令字樣)
失敗場景:
- 把 warn 分支和預設 block 分支裡的 `,先跑 lumos lint-new --diff {rng} 看` 拿掉,測試照綠。
- preserve-2 要的就是 block 時提示照舊指向 `lumos lint-new --diff <範圍>`。
- 實測 block 分支拿掉指令後 21 條全過;warn 分支拿掉指令後只剩逾時的紅(見 F4),斷言本身沒紅。
- 提示裡的指令照抄可以跑(實跑 `lint-new --diff HEAD~1..HEAD` 有輸出)。

歸因:有證據的原有漏查。r1 版的提示也沒有斷言指令字樣。

## F4 這支測試的時間比修前多一倍以上,餘裕剩 2 倍
severity: minor
blocking: 否
引句:「        r1 = one("①產品碼", "app.py", "{LINT_FILES}")」
file: `scripts/test_lumos.py:17197`(`t_tier_lint_only_matches_codeloop_check` 有 3 個 `one()` 外加 warn、off、環境變數、對不齊四段,每段都開一次 lumos 子程序)
失敗場景:
- 同一台機器上單跑,修前版 38.0s(餘裕 5x),修後 83.4s 與 86.4s(餘裕 2x,測試器自己印「⚠ 餘裕不足 3 倍」)。
- 超時上限是 180s。我同時開 9 支同一個測試,多支吃到 `TIMEOUT: 超過 180s 未結束`,這是我造的極端負載。
- 切片全套在負載下有可能出現假紅,但我沒有量到實際的切片並行度。

歸因:有證據的修復回歸。修前 38s,修後 83-86s,兩版用同一台機器、同樣單跑量的。

## 三問
1. **原問題的修復效果有何行為證據?** 手跑與 check 的分級現在一致。
   - 修前(2263c81)同現場是 high 對 standard,修後(5b76205)都是 standard。
   - 實測多提交範圍、`...` 三點、有內建型樣命中(high 對 high)、`--json` 恰一行,都一致。
   - 三種佔位形狀、閘 warn/off/環境變數、對不齊的人讀提示,測試都有覆蓋。
   - 起點為空樹的範圍,手跑在三版都是 None(rc2),與議題裡「那種範圍手跑直接回 rc2」的說法一致。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 正常路徑成立。`lint_not_in_tier` 是新增 JSON 欄位,`loop capture-counts --from-pitfalls` 讀的是 `claims`,不受影響。
   - 檢查工具沒裝時 `lint_not_in_tier=0`、`lint_skipped` 有值,提示不印。
   - 設定檔壞掉、`lint_new` 不是 dict、`gate` 值不合法(如 `"OFF"`),提示與閘都回預設 block,一致。
   - 相鄰路徑有 F1 與 F2 兩個破口。
3. **新發現的同一案例在修前、修後各是什麼結果?** F1 的測試檔現場,修前版(2140b54)與修後版輸出相同。F2 的放寬現場,修前版說「另外判」,修後版說「沒有人判」。F4 的修前 38s、修後 83-86s。F3 在 r1 版就沒有指令字樣斷言。

## 配對案例
**repair 案例**

| 案例 | 結果 |
|---|---|
| repair-1(warn、off、環境變數) | 提示照實講,通過;mutation m3、m4、m8 會紅 |
| repair-2(`{LINT_FILES_CSV}`) | 通過;mutation m2(只認 `{LINT_FILES}`)會紅 |
| repair-3(對不齊) | 通過;mutation m5(拿掉對不齊分支)、m9(計數改壞)會紅 |

**preserve 案例**

| 案例 | 結果 |
|---|---|
| preserve-1(沒帶佔位的宣告) | 對齊時照舊 high,`lint_not_in_tier=0` |
| preserve-2(block 預設) | 提示照舊指向 `lumos lint-new`,但 F3 沒測試守;手跑、`--no-lint`、check 三者分級一致 |
| preserve-3(`--json`) | 恰一行,可解析 |

主修補的 mutation m1(分級改回連推送閘接得住的命中也算)測試會紅。

## 沒驗到的範圍
- 沒量切片並行度,也沒實跑 `.md` 命中。
- 沒跑不帶 `-k` 的全套。
- 沒驗 lint 工具在隔離快照裡跑不起來、閘自動放行但手跑能跑的情境。這是 d7 已知取捨。

## git 與清理
- 我沒有在任何工作樹動過 git。對 `/Users/enzo/harness/lumos-tier-sync` 只做了唯讀的 `git show`(取修前版)和 `git diff` 類查詢。
- 所有實驗 repo 都建在臨時目錄裡,用 `git -C` 或在臨時目錄內操作。
- 已照字面指令 `rm -rf /tmp/lumos-seat-work/code-手跑分級跟推送閘一致/正確性-sonnet` 清掉我那一層,上層沒動。

總結:最高等級 major,共 4 條
