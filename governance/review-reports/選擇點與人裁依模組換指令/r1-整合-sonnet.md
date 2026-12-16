severity: minor

我的查證結果:第 (2) 項沒有發現嚴格比對的讀者。`kill-add --try` 與人裁只取 `verdict`、`weak`、`detail`、`fail_excerpt` 這幾欄,`--json` 輸出的列本來就會帶 `module`。測試裡也找不到對 `result_out` 欄位集合的比對。第 (7) 項也不成立:C# 沒有 `module_cmds`,`_kill_module_group` 一開頭就回 `(None, None)`,組鍵仍是平台名字串。

附加節點:`Systems/guard-kill` 的兩條 INVARIANT 不受影響。
- rc 優先序(`t_guard_kill_rc_precedence`):設計沒碰 `survived`、`abort`、`error` 的判定與 rc 計算,只多了臨時配方的 error 列。選擇點與人裁不看引擎的 rc,看的是逐列結果。
- `--json` 純度(`t_guard_kill_json_purity`):設計只在結果列多一個 `module` 鍵,不動 stdout 的形狀。

其餘附加節點(`規格閘`、`棧別提問表態閘`、`test-profile-multiplatform`、`reversibility-governance-ledger` 等)沒有列出合約行,所以沒有可判的合約。

## F1 組鍵載入函式與引擎的載入函式不同源
severity: minor
blocking: 否
判準:只在設定檔壞掉這個角落才出現差異,實際上多半在更早的地方就被擋下。

- spec 位置:〈選擇點端〉的 `_choice_gkeys` 取設定那一條。
- 引句:「引擎本來也會在同一件事上擋」
- 問題:spec 說用 `_kill_cfg_load` 載入失敗就擋下,理由是「引擎本來也會擋」。但引擎用的是 `_guard_kill_cfg`,它呼叫 `load_platforms(repo_root)`,只接 `ValueError`。`config.json` 是壞 JSON 或最外層不是物件時,`load_platforms` 只印警告就退回預設單一設定,不會擋。`_kill_cfg_load` 則自己解析 JSON,壞了就回「解析不了」。
- 後果:`_choice_gkeys` 會在沒寫 `module_cmds` 的專案上多出一條新的 rc 2 擋下路徑,與 S6「沒有表一切跟改之前相同」不符。同一份設定被兩支載入器解讀,也正是這份設計想避免的「兩邊分組不同源」。
- 佐證:
  - file: `scripts/lumos:36067` `_guard_kill_cfg` 只 catch `ValueError`
  - file: `scripts/lumos:31414` `_kill_cfg_load` 自己 `json.loads` 並回錯誤
  - file: `scripts/lumos:57`(`load_platforms` 內)壞 JSON 時印「先用預設的單一設定跑」並繼續

## F2 平行時的「分組說明」那一行沒有地方印
severity: minor
blocking: 否
判準:是輸出一行說明的缺口,不影響判定,但 S4 那一列的預期無法照設計達成。

- spec 位置:〈選擇點端〉開跑的分組說明,與預期值表 S4 平行那一列。
- 引句:「待跑的行加進 `_ChoiceKillRun` 之後,這些行的 `plats` 裡只要有一個模組組」
- 引句:「分組說明那一行在平行時只出現一次」
- 問題:spec 把印出點放在 `_ChoiceKillRun` 建好之後,又說「平行時只由父程序印、子程序不印」。但平行時父程序在 `_choice_shard_parent` 就 return,根本不會建 `_ChoiceKillRun`。父程序「本身不建樹、不跑測試、不記判定」,子程序又被設計成不印。照字面實作,平行時一行都不印,S4 的「只出現一次」做不到。
- 佐證:
  - file: `scripts/lumos:99929` `_ChoiceKillRun(...)` 建構在 `_choice_shard_parent` 之後
  - file: `scripts/lumos:99912` 到 `scripts/lumos:99925` 父程序在 `rc is not None` 時直接 `return rc`
  - file: `scripts/lumos:99232` 註解:主程序本身不建樹、不跑測試、不記判定

## F3 治理帳讀端:「原樣帶過」不實,新原因也沒比照基準不綠被排除
severity: minor
blocking: 否
判準:只影響 `gov --stats` 的依列號統計,不影響推送閘的擋與放。

- spec 位置:〈治理帳〉讀端一段。
- 引句:「只原樣帶過這些欄位、沒有拿平台名當鍵去算東西」
- 問題一:`gov --stats` 讀每個壞法那筆的路徑是白名單,不是原樣帶過。`ck` 只收列舉出來的鍵,`killing_module`、`modules`、`module_merge_kind`、`module_groups` 不在其中,會被安靜丟掉。不會壞,但「略過」的描述不準。型別表是另一回事:它對有出現的鍵驗型別,spec 補四列是對的。
- 問題二:這是「不做讀端」變成統計偏差的點。`_gov_choice_count_verdict` 把 `no_result` 且原因冒號前段等於 `_CHOICE_BASE_RED` 的列排除在 `row_mut`(依列號統計)之外,理由是「不是壞法的錯」。新的 `模組指令表:` 原因(同名跨模組、分組前後不一致)同樣是設定問題、不是壞法的錯,卻會被算進「這個型錄列跑不出結果」。
- 佐證:
  - file: `scripts/lumos:22323` `ck` 白名單
  - file: `scripts/lumos:21463` 與 `scripts/lumos:21466` `nores` 與 `row_mut` 的排除條件只認 `_CHOICE_BASE_RED`
  - file: `scripts/lumos:21278` `_CHOICE_BASE_RED` 的註解

## F4 組的執行順序:設計說依 `_kill_gkey_sort`,引擎實際不排序
severity: minor
blocking: 否
判準:是〈成本〉與〈實務隱患〉的推論前提寫錯,不影響判定正確性。

- spec 位置:〈成本〉。〈實務隱患〉也寫了「順序固定依組鍵排」,REVISIT 第一行的判讀也靠這個前提。
- 引句:「組的順序依 `_kill_gkey_sort`;時限到的時候排在後面的組還沒跑」
- 問題:`cmd_guard_kill` 是 `for (plat, gmod), plist in groups.items()`,依字典插入順序,也就是各組第一條配方出現的順序。〈狀態逐項去向〉沒有任何一列改這個迴圈的順序,四支小函式也只用在「對組鍵排序的地方」。實際順序取決於行與測試的挑法,不是組鍵。
- 後果:「後面的組可能每次都輪不到」的分析,以及 REVISIT 第一行「有沒有碰過後面的模組組每次都輪不到」的判讀,前提都不成立。
- 佐證:file: `scripts/lumos:33758` `groups.items()` 迴圈沒有 sorted。

## F5 〈筆記與說明同步清單〉:S10 的搜尋詞找不到實際要改的現況描述,還漏了一篇
severity: minor
blocking: 否
判準:是漏列與驗收手段不足,清單列出的各篇本身都找得到。

- spec 位置:同步清單最後一項與 S10。
- 引句:「設定範本或 init 骨架裡若有提到空窗期的字樣,一併拿掉」
- 引句:「選擇點與人裁那一項標已做到」
- 問題一:S10 的驗收靠搜「空窗期」與「還不會依模組換指令」兩個詞。實際現況描述用的是別的字,這兩個詞搜不到:
  - `README.md:361` 寫「仍只用平台那一條」與「這一半做完之前」,兩個詞都沒有。
  - `skills/lumos-project-notes/reference.md:583` 寫「還沒做到的(選擇點與人裁仍只用平台的 `run_cmd`)」。
  - `Systems/test-profile-multiplatform.md:175` 寫「只用平台的 `run_cmd`」。
  這幾處清單都列了,但 S10 的「沒有殘留」檢查抓不到它們。
- 問題二:清單漏了 `Verification/多模組依模組選測試指令實驗專案實跑.md:62`,現況寫「選擇點與人裁依模組換指令(第一批後半,還沒做)」。
- 問題三:`Issues/多模組專案只能設一條測試指令.md` 的〈什麼條件算修好〉至少有兩處講選擇點與人裁,清單只說「那一項」。
  - 第 58 行:「等後半(選擇點、人裁)」
  - 第 61 行:「選擇點與合約測試都跑得到、各自判對」
- 問題四:前半計劃〈實務隱患〉第 443 行的「前後半之間的不一致」現況沒被列入。清單只收了第 447 行那條回頭條件。
- 佐證:
  - file: `README.md:361`
  - file: `skills/lumos-project-notes/reference.md:583`
  - file: `docs/lumos-toolchain-knowledge/Verification/多模組依模組選測試指令實驗專案實跑.md:62`
  - file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md:58`

## F6 test-profile-multiplatform 清單引的句子不存在,真正該改的句子沒列
severity: minor
blocking: 否
判準:是同步清單對位置的描述不準,實作者仍可從回頭條件那行找到要改的段落。

- spec 位置:同步清單 `test-profile-multiplatform` 一項。它說要在摘要與正文裡講「四條路依模組換指令」的地方補兩條路。
- 問題:該篇沒有「四條路依模組換指令」這句。只有〈表寫錯會怎樣〉一節的「用到這個平台的四條路各自處理」,講的是表有錯時各路怎麼判,不是依模組換指令。補選擇點與人裁這兩條路的處理時,要同時處理它下一行的「別的平台照常」。因為選擇點在表有錯時是整次擋下,即使被擋的只是另一個平台的守衛測試也一樣,與「別的平台照常」不符。〈不做〉有明講這個決定,但清單沒要求改這一句。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:147` 與 `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:148`
  - file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:181` 回頭條件寫的是「上面講『四條路』的地方」

## 其他核對結果(不是 finding)
- 四行回頭條件(第 (5) 項):原文位置與 spec 說的一致,四行都綁 `t_choice_kill_module_cmd`,與 S1、S3 的綁定測試名對得上。
  - `Systems/guard-kill.md:231`
  - `Systems/棧別提問表態閘.md:103`
  - `Systems/test-profile-multiplatform.md:181`
  - `Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口.md:16`
- 拿掉的名字(第 (3) 項):`_SITUATION_RULE_MODULE_GAP_HINT`、`_SITUATION_RULE_MODULE_GAP_ADVICE`、`_situation_rule_module_gap`、`by_module` 在 `scripts/lumos` 與 `scripts/test_lumos.py` 的使用處,都落在〈既有測試要翻的清單〉的三支測試內。skills、手冊、README 沒有引用這些識別名。
- 前半接口(第 (6) 項):`_platform_module_entry(pdata, plat, module)`、`_ModuleCmdCache` 的 `index`/`dirs`、`_MODULE_CMDS_TAG`、`_platform_cmd_key(pdata, plat, module=None)` 的簽名與回傳,都跟 spec 的假設一致。
- 臨時配方的 `test` 欄是裸測試名,與 spec 的 `_choice_gkeys` 傳 `{"test": 測試名}` 一致。
- 引擎收尾本來就會 `res.pop("module")` 再蓋上分組結果(`scripts/lumos:33985`),所以「配方自帶的 module 不採」既有行為已涵蓋。

最嚴重等級 minor,blocking 共 0 條(6 條 finding 全為 minor)。
