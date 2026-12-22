severity: major

## F1 停用指令那支測試的放行字放太寬,停用指令能混過去
severity: major
blocking: 是
引句:「and not any(k in ln for k in ("~~", "⛔", "作廢", "停用", "舊", "回放"))]」
file: `scripts/test_lumos.py:81281`

- **改了什麼**:這次修補前,`canary record caught|missed`、植 bug canary、`--need 2` 沒有任何放行,只有 `--gate --panel` 認「舊」「回放」。修補後,四種停用指令只要同一行出現六個放行字之一就全部放過。
- **失敗情境**:手冊裡常見「照舊」(我只數代碼審參考檔加派工範本,含「照舊」的行就有 16 行)。有人寫一行「首輪照舊植 bug canary,收完跑 `canary record caught`」,這是明確在教停用流程,測試照綠。「舊資料」「舊版副本」這類字也一樣會放行。
- **和說明不符**:簽章備註寫「放行寫法改成跟鄰居測試一致」。鄰居 `t_templates_no_stopped_canary_phrases` 只認四個字,沒有「舊」「回放」。
- **建議**:「舊」「回放」只保留給 `--gate --panel`;其他三種指令只認劃線、⛔、作廢、停用。連「停用」是否該放行也值得再看一次。

依據: repro: 在臨時 clone 的 `skills/lumos-code-loop/reference.md` 末尾加下面第一行,再跑 `python3.14 scripts/test_lumos.py -k t_loop_skill_reference_no_stopped_flow`
```
加入的行:首輪照舊植 bug canary,收完跑 `lumos canary record caught --loop <id>`。

修補後的測試:
11 passed, 0 failed

另一次對照,加入的行:收貨後跑 `lumos canary record caught --loop <id>`;舊版副本照樣植 bug canary 再問 `loop status --gate --need 2`。
修補後的測試:            11 passed, 0 failed
換回 57226ef12 的測試檔:  10 passed, 1 failed (✗ FAILED t_loop_skill_reference_no_stopped_flow)
```

## F2 節點還原第 2 步不再產出 FLOW,第 4 步仍叫人從 FLOW/DEP 推落節點順序
severity: minor
blocking: 否
引句:「產出:共用清單(步驟 4 寫成 RULE);輸入輸出的流向只在追的當下用,程式碼看得出來的不寫進節點。」
file: `skills/lumos-project-notes/reference.md:1190`

- **矛盾**:第 4 步還寫著「多節點同批落按**依賴拓撲序**(從 FLOW/DEP 推,先底層後上層)」。
- **失敗情境**:照新的第 2 步做,程式碼看得出的流向與依賴不寫進節點;同段第 4 步也說只放連結的 DEP/FLOW 改寫成 SEE。走到落節點時,就沒有 FLOW/DEP 可以推順序。
- **建議**:改成「從第 2 步追到的流向推」。

依據: file: `skills/lumos-project-notes/reference.md:1190`

## 其他查過、沒發現問題的地方
- **輕量檔記帳**:照 `skills/lumos-design-loop/reference.md` 新寫法(拿掉 `--round`、不記彙總、不帶處置清單)在臨時 clone 實跑,`canary record none ... --tier light` 記得進去,`loop status zz-light --light --gate` 通過。這和 `SKILL.md` 第 7 步的輕量審那條一致。
- **歷史檔改名**:目錄五項和 `## ` 標題對得上。`SKILL.md` 改指的〈panel 模式與收斂判準〉節存在。在 `skills/` 與 `scripts/` 裡搜「舊多席制」,沒有指向舊節名的地方。
- **步驟總覽那句**:「步驟號碼以 SKILL.md 為準、本檔寫節名」沒看到矛盾。
- **鏡頭改名**:測試的比對字串跟著換成「high 的五席才有」,斷言條數不變,原本守的「只限代碼審改資源鏡頭」那句仍在比對內。歷史檔裡殘留的 `(W>3)` 是舊文,不用改。
- **沒做的部分**:派工附的參考資料沒有固定席節點(鏡頭計算超時),所以沒有逐節點可答;pitfalls 清單為 0 條。沒有重跑整批 292 支測試。

我的臨時目錄 `/tmp/lumos-seat-work/code-技能檔矛盾清理/正確性-sonnet` 已刪。
