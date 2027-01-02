severity: major

## 四問

1. **有沒有照既有模組邊界**:大致有。`scripts/choice_ai.py` 放純函式、主程式用 `_sibling_module` 核指紋載入,跟 `ef_guard`、`review_cover` 同一種做法(`scripts/lumos:124978`、`scripts/lumos:76740`)。答案資料夾登記進 `_BOOKKEEPING_DIRS`,比照選擇點判讀檔(`scripts/lumos:54978`)。
2. **有沒有為同一件事開第二套**:答案檔、跑法、分份材料的分開理由說得通,判結果另寫一支也有交代。偏離在放行與互斥兩處,見 F1、F2。
3. **命名與指令形狀跟鄰居一不一致**:一致。`choice-ai` 接在 `choice-points`、`choice-kill`、`choice-layer` 旁邊,`<結果.json> --list` 同 `choice-layer`。開關 `choice_ai.gate` 的 on/off、寫錯當 on 並提醒,同 `review_basis.gate` 與 `evidence_pack.gate`(`scripts/lumos:27256`、`scripts/lumos:104349`)。
4. **有沒有違反既有決策**:沒看到。`decisions Systems/規格閘` 回「無 decisions」。`guard-kill` 的 d1 到 d3 只管背書與歸因,本案不碰。`細節出處檢查` 的 d1 到 d3 管人沒回答與「交給AI」,本案不改。

## 發現

### F1 `choice-ai:` 放行會落進新增告警那一類,跟「同一套」不符
severity: major
blocking: 是(照字面實作,放行會記到別道閘的帳上,處置數也會漏)
引句:「AI 放的會標出來,人看得到、可以退回,跟機械換法同一套。」
敘述:
- 輸入:`lumos lint-waive choice-ai:<編號> --note "…"`。
- `_lint_waivers_split` 只按前綴分類。`choice-ai:` 不符合 `choice:`、`choice-file:` 或其他任何一個,所以落進最後的 `lint`,也就是「新增告警」。
- 結果:doctor 與推送前小結把它算成「新增告警裡 AI 放的、還沒人看過」。確認時的提示字是「這條新增告警」,事件記成 `lint-new` waived 且不帶 scope。`--ack --all` 也當新增告警整批標掉。
- 機械換法那套是專屬前綴、專屬分類、專屬理由解析(`_choice_waive_target`)加上 scope。這些 `choice-ai:` 一樣都不會自動得到。計劃只說「走現有的放行指令」,沒寫要加哪一類。`_lint_waivers_split` 的說明記著,選擇點放行以前就是這樣混進新增告警的。
- 治理帳來源 `choice-ai` 的「處置」事件,計劃沒說放行指令要寫。照字面接現有指令,「不用管」不會進 `choice-ai` 的帳,S13 那列「處置 3」湊不出來。
- `<類別>` 可以填哪些沒有定義;現有的「等價、不是需求、不適用」只對 `choice:` 生效。編號不存在也不會被擋。
- 要補:新前綴自成一類、類別清單與編號查核、放行時同時記一筆 `choice-ai` 處置。「可以退回」目前沒有退回指令,只有 `--ack`,要講清楚指的是什麼。

file: `scripts/lumos:58355`
file: `scripts/lumos:58459`
file: `scripts/lumos:58319`

### F2 「跟 choice-kill 互斥」沒有現成零件,做它就得改機械那份
severity: major
blocking: 是(照計劃「現有零件、機械那份不動」做不出這個行為)
引句:「同一個專案已經有一個在跑(這個或」
敘述:
- 這句要求 `choice-kill` 在跑時,`choice-ai --run` 不開第二個,並講出誰在跑。
- `choice-kill` 現在沒有任何跨程序的鎖或在跑標記。[[Projects/選擇點變異加速_計劃]] 明寫不支援兩個同時跑,並沒有擋。`cmd_guard_kill` 唯一會排隊的 `_TestSlot` 只在工具鏈本 repo 有效,消費專案(Kotlin、C#)是空操作。
- 所以只改 `choice-ai` 的話,偵測不到正在跑的 `choice-kill`;反方向(`choice-ai` 在跑時又開 `choice-kill`)也擋不住。
- 要做到就得改 `choice-kill`,跟〈白話〉「原本那份照跑、照擋,一個字都不變」衝突。`choice_kill.parallel` 開出的子 `choice-kill` 還得認得父程序持有的鎖。
- 驗收條款沒有任何一條守這句,漏做不會紅。
- 要嘛寫明 `choice-kill` 也拿這把新鎖(含子程序的處理,加一條條款),要嘛收窄成只擋兩個 `choice-ai`。

file: `scripts/lumos:38251`
file: `scripts/lumos:107275`
file: `scripts/lumos:119050`

最嚴重是 major,blocking 共 2 條(F1、F2)。
