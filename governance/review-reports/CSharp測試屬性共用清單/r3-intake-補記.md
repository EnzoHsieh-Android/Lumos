# r3 收貨紀錄補記(CSharp測試屬性共用清單)

r3-intake.md 的指紋已寫進帳,依工具提示另開這份補記,不改原檔。

- r3 折入未經全新設計席審,由代碼審接手;理由:閘已過、cap-hint 熔斷提醒折數未降,再審同份文件收斂機率低。(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。)
- 計劃已補兩行回頭條件(RETIRE-IF 下):實作後代碼審重量 r3 折入的效能條款;代碼審效能組再出 major 就另開計劃換線性掃描器。
- 編排者原指示寫 `when-file`,但實作會動的 `scripts/lumos` 與測試總檔現在就在樹上,`when-file` 判「檔在不在」、寫下那次推送就成立;改用 `when-symbol:scripts/lumos::_CS_TEST_ATTR_NAMES`(實作新增這個常數那次推送成立;repo 先例見 `Systems/派工鏡頭` 與 `Systems/loop-convergence-recording` 的同型寫法)。
- 〈先查世界〉組一「方向:判不準」照留;方向裁定:維持同形狀。
- 補兩行回頭條件之後,即時問閘(`loop status --disposal`)的 G3 判「spec 於審計後被改動」:即時問閘比的是整份計劃現在的雜湊。推送前規格閘的完整設計審出口(`scripts/lumos` 的 `_nogo_full_review_gate`)改比最後一筆記帳的 result、不比整份計劃現在的雜湊(程式說明寫明:實作後照鐵則把 lands_in、status 寫回計劃,整份雜湊一定對不上),所以這次收尾補行不影響後續推送判定。記帳當下的判定是 PASS(r3-record 之後即時問閘的輸出)。
