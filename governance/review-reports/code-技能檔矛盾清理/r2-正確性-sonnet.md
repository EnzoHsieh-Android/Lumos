severity: major

## F1 改了 templates.md 的鏡頭名,綁定測試沒跟著改,整支翻紅
severity: major
blocking: 是
引句:「| 資源併發(high 的五席才有) | 你是**最壞時序**的安排者 |」
file: `skills/lumos-design-loop/templates.md:412`

`scripts/test_lumos.py:122010` 仍用 `資源併發\(W>3\)` 找立場表那一列。`scripts/test_lumos.py:122018` 仍要求 §7 有「(W>3)資源併發(工具鏈本 repo 的代碼審改資源…」。這次修補把兩處都改名了,測試沒改,所以 `t_templates_toolchain_resource_lens` 的 12 條斷言全紅,推送前的閘和 CI 會擋下。

改前的提交 6b97a55e1 跑同一支是 `12 passed, 0 failed`,可確定是這次修補造成的。

修法要改測試的兩處字串(或把名稱改回),改測試檔後還要重新簽章。改名時建議全 repo 搜一次舊字串 `W>3`。

依據: repro: `python3.14 scripts/test_lumos.py -k t_templates_toolchain`(在 57226ef12 的 clone 上跑)
```
  ✗ ★前置★ 找得到資源併發那列
  ✗ ①§7.7 資源併發列含「工具鏈本 repo 的代碼審」
  …(①②其餘各條同樣紅)
  ✗ ③§7 鏡頭各異那行補只限代碼審的一句
  ✗ FAILED t_templates_toolchain_resource_lens(12 條斷言)
60 passed, 12 failed
```

## F2 設計審記帳範本的說明對輕量審自相矛盾
severity: minor
blocking: 否
引句:「light 檔不帶 `--round`;同輪另由一筆彙總帶處置清單」
file: `skills/lumos-design-loop/reference.md:129`

同一句前半講輕量審不帶 `--round`,後半講同輪另記一筆帶處置清單,下面的指令又寫死 `--round rN`。`SKILL.md` 第 7 步寫的是輕量審「不記處置帳」。

失敗情境:輕量審編排者照抄範本,第一筆帶了 `--round r1`。帳撤不掉,之後 `loop status --light` 會拒讀,只能換編號。若第一筆沒帶、第二筆帶了,工具會當場擋下(我實跑過,有擋)。

建議寫成:「light 檔:拿掉 `--round`,也不記彙總處置帳」。

依據: file: `skills/lumos-design-loop/SKILL.md:55`

## F3 節點還原第 2 步仍叫人產出 FLOW 行
severity: minor
blocking: 否
引句:「產出:FLOW 一行+共用清單。」
file: `skills/lumos-project-notes/reference.md:1188`

這次改寫的第 4 步說共用清單寫成 RULE,程式碼推得出的流程描述不寫。第 2 步的產出仍是「FLOW 一行」。照第 2 步寫一行沒帶來源的 `FLOW:`,提交時會被筆記形狀檢查擋下(依紀律範本的規定,這一點我沒有實跑)。這行是修補差異裡的上下文行,本身沒被改到。

依據: file: `skills/lumos-project-notes/reference.md:1190`

## 查過、沒發現問題的部分
- **輕量審帳上限**:在臨時 repo 記兩筆輕量帳,改計劃後 `loop next` 回 `cap-reached`、第 3 輪,跟新 Issue 與手冊的說法一致。混用帶輪次與不帶輪次的記帳會被擋。
- **新測試 `t_loop_skill_reference_no_stopped_flow`**:現況 11 條全過。把歷史檔的〈步驟 5〉貼回 `reference.md`,「長行重複」與「停用指令」兩道都翻紅,跟宣稱一致。缺 `history.md` 時走 `_need_src` 略過,這點只讀了程式,沒有實跑消費專案情境。
- **節點還原新範例**:`summary-add --dry-run` 收得下新寫的 `RULE:` 行和 `DECISION:推測:` 行。
- **history.md 改成指路的句子**:跨家族、五問只留正確性席、機檢標記,現行檔都找得到。
- **節名**:`reference.md〈派乾淨 reviewer〉`、〈判讀 + 辯方〉、〈舊多席制(panel)與收斂判準〉都對得上。
- **其他子集測試**:`t_skill`、`t_toolchain`、`t_data_state`、`t_loop_skill`、`t_role_card`、`t_codex`、`t_security_seat`、`t_design_loop`、`t_doc_sync`、`t_finding_rules`、`t_code_loop_freeze_cmd` 都沒有紅。`t_templates` 只紅 F1 那一支。
- **沒跑完的子集**:`t_choice`、`t_codeloop`、`t_lens` 超過時限,我停掉了,沒有結果;後面排的子集也沒跑到。
- **簽章基準**:`anchor-baseline.json` 的 `test_lumos.py` 指紋與現檔相符;修 F1 後需重簽。
- **圖譜固定席**:鏡頭計算超時,沒有附節點。差異裡改到的 `Systems/pitfalls-code-loop` 兩條新 `WHY:` 行,所綁的兩支測試實跑都是綠的。

## 暫存
我的那一層 `/tmp/lumos-seat-work/code-技能檔矛盾清理/正確性-sonnet` 已刪。

第一次跑紅測試時還沒指定 `TMPDIR`,留下一個現場目錄在我那一層之外。派工詞只准刪自己那一層,所以我沒動,請編排者清掉:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-wege6uz_`
