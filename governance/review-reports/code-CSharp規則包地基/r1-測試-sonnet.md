severity: major

我讀完整份測試包,也對照了規則檔與技能文件。改壞實驗在臨時目錄的 scripts/、configs/、skills/、.lumos 複本上做,臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-CSharp規則包地基/測試-sonnet`),沒碰 repo。基線 `-k csharp_rulepack` 是 118 條全過。

## 發現

### t1 技能文件〈回合結束檢查〉的提醒,大半是整句拿掉或改錯數字測試也照綠
severity: major
blocking: 是
引句:「                     ("lint.json 要先提交", "提交" in sec),」
file: `skills/csharp-idioms/SKILL.md`(〈回合結束檢查〉節)、`scripts/test_lumos.py` 的 `t_csharp_idioms_stop_recipe_allowed`

這支測試的 docstring 寫「小節拿掉任一提醒 → 那條紅」,實際不是這樣。`提交`、`50` 這類短子字串在同一節的別處也出現,拿掉對應的提醒句子不會紅。

具體失敗場景(實測,`-k csharp_idioms` 25 條全過):
- L2:刪掉整條「`lint.json` 要先提交才會在回合結束自動跑……」。節首段落還有「還沒提交的檔」,`"提交" in sec` 仍成立,結果全綠。照這份文件做的人會以為宣告檔沒提交也能跑,實際回合結束整個不檢查。
- L:把「超過 50 支就不檢查」改成「超過 500 支」。`"50" in "500"`,全綠。`_LINT_WT_MAX_FILES` 實際是 50。
- L3:刪掉先決條件裡「下一條的 50 支上限被吃掉,整回合不檢查」這句後果說明,全綠。
- L4:刪掉「白名單只看目錄,接錯了不會被擋」這句警告,全綠。對應的 S25 只測閘本身,沒測文件有沒有警告這件事。

重現:在複本的 SKILL.md 做 `replace("超過 50 支就不檢查","超過 500 支就不檢查")`,再跑 `python3.14 scripts/test_lumos.py -k csharp_idioms`,輸出 `25 passed, 0 failed`。
改法建議:每條提醒用只會在那一句出現的字串,例如「先提交才會」、「超過 50 支就不檢查」整句。

### t2 S21「Kotlin 自檢輸出不變」改壞預設輸出照綠
severity: major
blocking: 是
引句:「    check("S21 Kotlin 整套自檢多塞 --alert-pack 專用參數 → 輸出與離開碼逐字相同", base == more, f"{base[1][-200:]} | {more[1][-200:]}")」
file: `configs/ast-grep/kotlin-android/check.py` 預設路徑(約 2655 行的 `print(f"規則 {len(rules)} 條,問題 {len(problems)} 個")`)、`scripts/test_lumos.py` 的 `t_kotlin_rulepack_check_unchanged_by_alert_pack`

這條拿「預設」跟「預設加新參數」互比,兩邊用的是同一份被改壞的程式,所以預設輸出本身變了它看不出來。唯一的絕對錨點是 `規則 \d+ 條,問題 0 個` 這個正規式。

具體失敗場景(實測):
- P:在 Kotlin 預設路徑多印一行 `print('extra')`。
- P2:把輸出改成永遠印「問題 0 個」,內容寫死。

兩種改壞下 `-k kotlin_rulepack_check_unchanged` 都是 17 passed、0 failed。我又跑了整個 `-k kotlin_rulepack`(530 條),也全綠,別的 Kotlin 測試沒補上這個洞。計劃寫的「輸出一個字都不變」沒有被機械守住。

建議:存一份改動前的 Kotlin 預設輸出快照(去掉隨規則數變動的數字),或至少釘住完整輸出的行數與格式。

### t3 規則檔、樣本、接閘級的改壞多半抓得住(已驗,沒有 finding)
severity: minor
blocking: 否
引句:「        check("★改壞★② 拿掉一條規則的壞例 → 報缺壞例、rc1", code == 1 and "cs-async-void: 缺壞例樣本" in tb, tb[:500])」
file: `scripts/test_lumos.py` 的 `t_csharp_rulepack_samples`

唯一要提的小缺口:`--catalog` 有帶,但「型錄那一列的規則 id 對不對」只靠代號檢查。這一點只是推測,我沒有具體失敗場景,所以只標 minor、不要求處理。

## 已驗改壞(全部翻紅)

- 拿掉 cs-async-void 的 `**/bin/**` ignore:紅(5 條)。
- 把 cs-empty-catch 的 `.g.cs` 改成 `.gen.cs`:紅(6 條)。
- 放寬 cs-empty-catch 型別限制成 `Exception$`:紅(9 條),`MyException` 被誤抓。
- 對調 cs-async-void 與 cs-task-result 的訊息代號:紅(S11)。
- cs-task-result 的正規式放寬成 `Result$`:紅(S26)。
- cs-async-void 拿掉 `EventArgs` 排除:紅(S5)。
- TransactionScope 規則拿掉 lambda 分支:紅(S18)。
- 接閘設定 sgconfig.yml 多載 rules-unwired:紅(18 條)。
- 覆核設定 sgconfig-review.yml 改載 `rules`:紅(9 條)。
- `_LINT_WT_MAX_FILES` 從 50 改 500:紅(S9,4 條)。
- `_lint_wt_cfg_inside` 恆放行:紅(S7,5 條)。

## 其他查證

- 跳過情形:本機沒裝 ast-grep 時,需要真工具的測試會印出略過原因。`_ktpack_sg` 在設了 `CI` 環境變數時會寫一條 `check(False)`,CI 缺工具會紅,不會綠得沒意義。
- 回合結束與新增告警閘:`t_lint_new_worktree_csharp` 和 `t_stop_lint_hook_csharp` 用真 ast-grep、真 C# 規則包,輸入是真的 lumos 與真的 Stop 鉤子,不是只驗白名單字串。S8、S9、S7 後半是用假 ast-grep,只驗「有沒有被叫」。這是合理的分工,而且有「再加一支 .cs 就會叫」的對照。
- 圖譜鏡頭的固定席節點,判斷如下:
  - `kotlin規則包`、`csharp規則包`:都會受 `check.py` 與測試影響。t2 就是 `check.py` 預設路徑的守衛缺口。
  - `測試假綠形態`(★INVARIANT★ 還原翻紅釘要有前置斷言):這批測試大多有前置斷言,例如 `前置:改壞的規則檔真的少了 **/obj/**`、`★前置★`。t1 屬於「斷言太鬆」,不是「現場走不到」。
  - `授權與歸屬`、`bound-tests-gate`:不影響。這批沒動授權檔和 `scripts/lumos`,也沒新增被合約綁定的測試名,我只憑 diff 與鏡頭判斷,沒另跑綁定測試。
  - `arch-alignment-lens`、`測試執行器`、`test-quality-handbook`:不影響。
  - 殘留與外部碼表那兩段:鏡頭自己標了算不出,我沒查殘留決策,未驗。

未驗範圍:沒有逐條跑 36 處 `check.py` 改壞(實作者已做)。沒有重跑 `-k choice`(依派工詞不跑)。圖譜筆記包(pack-D)和自檢程式包(pack-C)只當上下文看。
