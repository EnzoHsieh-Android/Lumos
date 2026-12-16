severity: major

(2)(4) 兩項沒有找到問題。(2) 升級方向:repo 與設定裡沒有任何既有的 `module_cmds`,沒寫表的專案載入結果不變。(4) 殺傷力帳本多一欄:讀者分組與去重都用 `recipe_id`、`ts` 或 `invariant`,沒有人拿整列鍵集合或雜湊比對;`_kill_log_latest` 與 `_backing_judge_groups` 都只按 `recipe_id` 分組,新舊列不會分成兩組。這兩項不另列發現。

## F1 〈回退〉「不會變成沒跑卻放行」在 `run_cmd` 沒有 `{method}` 時與程式行為相反

severity: major
blocking: 是——回退節的說法與舊版實際行為相反,退版後會留下「沒跑卻綠」的守衛。

- spec 段落:〈回退〉第一條「設定」。
引句:「因為有表就一定有 `run_cmd`,舊版仍有指令可跑,有表的專案回到」
- 問題:這句只對 `run_cmd` 帶 `{method}` 的設定成立。〈設定與載入〉明文允許 `run_cmd` 不帶 `{method}`(整套跑),而且表裡的指令可以帶、平台的不帶。
- 重現:
  1. 設定 `run_cmd: ./gradlew :app:testDebugUnitTest`(沒有 `{method}`),`module_cmds` 的 `core/money` 帶 `{method}`。
  2. 上線期間 `moneyOnly` 用表裡的指令跑,結果可信。
  3. 退版後舊版對 `moneyOnly` 跑 app 的整套測試,結束碼為 0,判成綠且說明是 `whole-suite`;`moneyOnly` 其實沒被跑到。
- 驗證到的程式路徑:
  - `_run_bound_tests`:`whole = "{method}" not in run_cmd`,整套跑時只看輸出證據。
  - Kotlin 不在 `_RAN_EVIDENCE` 裡,`_ran_evidence_check` 回 `(None, "")`,所以走綠的分支,不會判證不出。
  - 過濾探針 `_bound_tests_filter_probe` 對沒有 `{method}` 的指令直接回 `True, "整套跑,不靠過濾"`。
  - 規格閘推送前的重跑 `_spec_gate_push_one` 沒有「能不能鎖單支」的檢查;`n` 為 None 時 `_spec_gate_verdict` 照 rc 判綠。
- 範圍:只有 `_spec_gate_runnable` 與修正關卡(`cmd_loop_fix_check` 的 `tests-green` 失敗)會因沒有 `{method}` 而不跑或記失敗。合約測試閘高風險推送與規格閘推送前重跑不會。
- 既有或退版造成:這個狀態在功能上線前本來就存在。但〈回退〉把它寫成「不會發生」,退版後會把已經靠表跑對的專案推回這個狀態,卻沒有任何提醒。
- 佐證:
  - file: `scripts/lumos:87713` 與 `scripts/lumos:87808`(整套跑回綠)
  - file: `scripts/lumos:87472`
  - file: `scripts/lumos:87286`(Kotlin 不在證據表)
  - file: `scripts/lumos:18488` 前後(推送前重跑的路徑)

## F2 〈不做〉「背書只提醒不擋」漏了資安背書這條會擋的讀者

severity: major
blocking: 是——上線前留下的舊 `killed` 列會流進會擋推送的資安證據閘,把舊紀錄當成有效佐證放行。

- spec 段落:〈不做〉最後一條。
引句:「背書只提醒不擋,而且舊列無從補模組,接受這個殘留。」
- 問題:這句只對表態背書成立。
  - 表態背書:`_contract_backing_one` 與 `_backing_warn` 只往 `warnings` 加字,沒有任何地方因此擋推送。
  - 資安背書:`_backing_kill_rows` 還有另一個讀者 `cmd_codeloop_security_backing`。它用同一份只比 `recipe_id` 與版本有效性的列,把 `verdict`、`weak`、`head_sha` 抄進 `docs/.security-backing.jsonl`。
  - 資安證據閘 `_secev_gk_group` 與 `_secev_judge_guard_kill` 讀這支檔,有 `survived` 或沒有強殺就擋。
- 重現:
  1. 同名測試 `zeroIsRejected` 在兩個模組,配方綁它。上線前在平台指令指的那個模組留下一列 `killed`。
  2. 上線後新版對這條配方拒跑(同名多模組),不再產生新列。
  3. 該護欄在證據圍欄登記了這條配方,只要程式沒變、舊列在該版本仍有效,跑 `lumos code-loop security-backing <id>` 就會把舊的強 `killed` 抄進資安背書檔。
  4. 閘門因此放行,而 spec 自己認定這條配方不該背書。
- 條件:只有登記了資安護欄、且證據圍欄含這條 `guard_kill` 配方的專案才受影響。
- 〈回退〉末段有提到「已複製進資安背書檔的列同樣留著」,但〈不做〉的接受理由沒有把它算進去,殘留範圍被低估。
- 佐證:
  - file: `scripts/lumos:100054`(`_backing_kill_rows`)
  - file: `scripts/lumos:12844`(資安背書讀同一份列)
  - file: `scripts/lumos:10368`(`_secev_gk_group`,有 `survived` 或無強殺就擋)
  - file: `scripts/lumos:98808`(`_backing_warn` 只是提醒)

## F3 〈回退〉撤回與修正關卡的說法對不上程式

severity: minor
blocking: 否——指令存在、撤得掉自動記的那種,只是說法不完整,不會留下收拾不了的東西。

- spec 段落:〈回退〉「規格閘留痕」與「修正關卡」兩條。
引句:「同一個道理,退版後對紀錄裡表內模組的測試重跑會紅;處理同上。」
- 規格閘那條本身成立:
  - `--withdraw` 存在(`_escape_withdraw`),對自動記的 `push-gate` 列(`source="spec-gate-push"`)撤得掉。
  - Kotlin 的 `_run_no_result` 回 False,不會被改判弱證據,所以 Gradle 的非 0 結束碼確實判紅並觸發自動記。
- 問題一:`--withdraw` 要帶 token、`--reason`(有字數下限)、`--withdrawn-by`,spec 只寫了指令名。
- 問題二:修正關卡(`cmd_loop_fix_check`)只做 `fail()`,沒有 `_auto_escape`,沒有可撤的紀錄,「處理同上」對它不適用。
- 問題三:「退版前先列出這類進行中的計劃」沒有指令或步驟,誰來列、怎麼列沒寫。
- 佐證:
  - file: `scripts/lumos:24396`(`_escape_withdraw`,必填參數)
  - file: `scripts/lumos:26214` 起的 `cmd_loop_fix_check`(只有 `fail()`,沒有 `_auto_escape`)
  - file: `scripts/lumos:87409`

## F4 半套狀態的收尾條件不是機器查得到的寫法,而且兩處講法不一致

severity: minor
blocking: 否——有 REVISIT 兜著、不會讓上線後的行為出錯,只是沒人負責、措辭矛盾。

- spec 段落:〈回退〉最後一條與第二行 REVISIT。
引句:「後半計劃(選擇點與人裁依模組換指令)開案了沒;沒開就在總路線記原因,並把空窗期提示改寫成長期說明。」
- 問題:
  - 日期型 REVISIT 到期只會「唸」,「開案了沒」要靠人讀,沒有 `when-status` 之類的機器式條件。
  - 〈回退〉末條寫的是改成「不支援」的固定說明,REVISIT 寫的是「長期說明」。
  - 空窗期提示是 S6 釘住的常數,改寫時要連測試一起改,spec 沒指定由誰改。
  - 第一行 REVISIT 的 `when-status:…總路線=done` 綁的是整份總路線,不是後半計劃,跟半套狀態無關。
- 實際後果:有表的專案在選擇點那道推送閘不只是「多一句提示」。`_choice_push_judge` 把 `no_result`(基準不綠)當成擋下的原因。表內模組的行要等後半才依模組換指令,此前只會多一句提示,擋推送的是舊有的 `no_result`。這跟上線前一樣,不是新增的問題,但〈實務隱患〉只寫「靠空窗期提示讓人知道原因」,沒講這是擋推送的。
- 佐證:
  - file: `scripts/lumos:97753`(`_choice_push_judge`)
  - file: `scripts/lumos:93631`(`_choice_guard`)

最嚴重等級:major;blocking 共 2 條(F1、F2)。
