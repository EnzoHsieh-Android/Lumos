severity: major

## F1 代碼審手冊刪掉「植入已停用」後,沒有一句叫人略過派席指令印的植入欄位
severity: major
blocking: 是
引句:「派席指令仍會印停用協議的字樣,改寫後沒有一句叫人略過 → 入口與參考檔都補回。」
file: `skills/lumos-code-loop/reference.md:25`

- 代碼審的 `SKILL.md` 與 `reference.md` 現在沒有任何一句講植入已停用,也沒叫人略過 `canary_type` 或 `plant-canary`。設計審那兩份有補上這句。
- 改前的 reference 在步驟 2 寫明「⛔ 已停用,直接進步驟 3」。這句現在只剩在 `history.md`,而 history 開頭寫「不要照這裡做」。入口頁表格只有一格指路「已停用的 canary 流程」,沒有指示。
- 失敗情境:編排者照入口頁先跑 `loop next`,看到現在階段是「植入」、還附植入型別,手冊沒說不用理,就可能往凍結快照植錯,污染審材。
- 驗證紀錄寫「都補回」,就代碼審這一支不屬實,計劃條款 S2 也沒達成。

依據: repro: `python3.14 scripts/lumos loop next code-zzz-probe --tier high --orchestrator codex --json; grep -n "植" skills/lumos-code-loop/SKILL.md skills/lumos-code-loop/reference.md`
```
{"phase": "plant-canary", "tier": "high", ... "canary_type": {"slot1": "b", "slot2": "d", "slot3": "c", "slot4": "a", "slot5": "b"}, ...
(grep 只中 reference.md:291/295/296/302,全是 mutation 冒煙那節;SKILL.md 0 筆)
```

## F2 舊制整段貼回參考檔,綁定測試全部照綠
severity: major
blocking: 是
引句:「兩支迴圈技能的歷史檔 應 是舊制全文唯一的存放處,參考檔不留第二份」
file: `scripts/test_lumos.py:81238`

- 條款 S1 綁的 `t_skill_entry_pages_no_dated_history` 只查一件事:參考檔沒有 `# 入口頁舊版全文(去時效前)` 這個一級標題,另外查入口頁的日期數。
- 我在臨時複本做了這個改壞:把 history 的整段舊 panel 制(含植入 bug、`canary record caught|missed`)貼回代碼審的 `reference.md`,另把設計審 history 開頭約 5000 字貼回它的 `reference.md`。相關測試全綠。
- `t_data_state_lens_doc_sync` 也只擋 `## 歷史與停用` 這一個標題。
- 同一個缺口讓 `Systems/pitfalls-code-loop` 新增的那條 WHY 掛的 `[test:]` 守不住它講的事。「凍結指令只在入口頁寫一處」實際是另一支 `t_code_loop_freeze_cmd_excludes_evidence_dir` 在查。

依據: repro: 在臨時 clone 照上述改壞(兩支 reference.md 共多 179 行)後逐組跑 `python3.14 scripts/test_lumos.py -k <組>`
```
t_skill_entry 6 passed, 0 failed
t_data_state_lens 12 passed, 0 failed
t_code_loop_freeze 12 passed, 0 failed
t_toolchain_lens_scope 11 passed, 0 failed
t_manuals_world 28 passed, 0 failed
t_templates 412 passed, 0 failed
t_skill_ 28 passed, 0 failed
```

## F3 入口頁把舊多席制指到沒有放它的那一節
severity: minor
blocking: 否
引句:「| 舊多席制(panel)、已停用的 canary 流程與全部歷史修正 | `history.md`〈歷史與停用〉 |」
file: `skills/lumos-code-loop/SKILL.md:121`

舊 panel 制的正文在 `history.md:78` 起的〈搬入(2026-12-23):panel 模式與收斂判準〉,位在〈歷史與停用〉(149 行起)之前。要回放舊 panel 帳的人只開〈歷史與停用〉會漏掉主段。`reference.md` 同一件事寫的是「〈歷史與停用〉與它前面的 panel 段」,兩處不一致。指標測試只查標題存在,抓不到。

依據: file: `skills/lumos-code-loop/history.md:78`

## F4 參考檔步驟總覽的編號跟下面各節標題對不上
severity: minor
blocking: 否
引句:「4. 記帳:`canary record none`,載體席帶處置清單。」
file: `skills/lumos-code-loop/reference.md:30`

總覽的 4、5、6 是記帳、問閘、mutation。同檔標題的 4、5、6 是判讀加辯方、記錄、問收斂,而且沒有第 2 節(總覽的 2 是派審查員,標題卻標 3)。照「第 4 步」「第 5 步」互相指路時會指錯。設計審參考檔有寫一句說明缺號,這份沒有。

依據: file: `skills/lumos-code-loop/reference.md:73`

## F5 系統筆記說事故經過只放歷史檔,參考檔其實還留著
severity: minor
blocking: 否
引句:「兩支迴圈技能的停用流程、事故經過與入口頁舊文只放各自的 history.md,參考檔只留現行規則」
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:146`

代碼審 `reference.md` 仍有「2026-08-01 實例:要驗 `rmdir`…」(117 行)、「實證:2026-08-04 T8 終審 r1 + 2026-08-14 Landmark…」(162 行),以及停用指令 `lumos mutate` 的退場說明(71 行)。下一個 session 會以為搬遷已經清乾淨。

依據: file: `skills/lumos-code-loop/reference.md:162`

## 其他查核結果

**五支改過的測試有沒有變弱**
- 照原樣跑相關各組全綠。
- 指標測試新的正則沒有讓現有 SKILL.md 漏掉應查的指標。
- `t_manuals_world_direction_sync` 拿掉的兩個點,對應的是搬走的舊版全文,合理。
- 具體抓不到的改壞就是 F2。

**圖譜固定席**
- 合約節點 design-loop、lumos-cli-read、測試假綠形態、bound-tests-gate、guard-kill、lumos-cli-lifecycle:這半包只改手冊文字、讀手冊的測試與 `scripts/lumos` 一行註解,沒碰它們宣稱的行為,不破壞。
- pitfalls-code-loop:凍結指令常數與入口頁仍逐字一致;新增那條 WHY 的問題見 F2、F5。
- loop-convergence-recording 與只列名的節點:沒看到受影響的行為;只列名的那些沒有逐篇開讀。

**計劃〈第一段修了什麼〉表**
- 查過屬實:Android 端到端會擋(`_e2e_gate_block`)、`_STATUS_ENUM` 沒有 fail 與 blocked、`lumos new` 只有四類、`summary-add` 與 `summary-line` 存在、輕量設計審是通才加架構對齊、空清單寫 `none`。
- 沒查:提交前擋幾項、d11 與 d13 的裁定出處、摘要範例與測試手冊讀法(後兩項屬另一半)。

臨時目錄 `/tmp/lumos-seat-work/code-技能檔矛盾清理/正確性甲-sonnet` 已刪;repo 我沒有改任何檔。
