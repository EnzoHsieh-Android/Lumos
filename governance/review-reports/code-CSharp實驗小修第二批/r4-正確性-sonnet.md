severity: clean

這一輪我只做了集中查證,沒有逐 hunk 重審前三輪的範圍,也沒有跑 `-k pitfalls` 與 `-k roster` 的完整子集(超時,已停掉)。下面沒有 finding。

**已驗的主張與證據**

主張 1:新標籤「必派;缺席會提醒,處置閘不擋」沒有踩到禁用詞。
- 輸入:`scripts/lumos:41616` 的 `_REQUIREMENT_LABEL` 三個值。
- 預期:都不含「另外判」「只提醒」「沒有人判」「原有的告警」。
- case_source:`scripts/test_lumos.py:17250` 的禁用詞斷言。
- 命令與結果:
  - `python3.14 scripts/test_lumos.py -k t_tier_lint_only` 得 17 passed、0 failed(含原本紅的 `t_tier_lint_only_matches_codeloop_check`)。
  - `-k t_csharp_lab_fixes2_requirement` 得 5 passed。
- 歸因:修補有效。修前字串含「只提醒」,正是 CI 紅的原因。

主張 2:沒有別處寫死舊字串或新字串。
- 命令:全 repo `grep -rn "必派;\|缺席只\|缺席會"`,排除 `governance/review-reports`。
- 結果:
  - `scripts/test_lumos.py:73406-73407` 比對的是「必派;問閘會擋」(required-gated),不受影響。
  - `docs/lumos-toolchain-knowledge/Projects/代碼審資安席_計劃.md:51` 和 `:126` 寫的也是「必派;問閘會擋」,不受影響。
  - `scripts/lumos:72303` 與 `:26970` 兩個呼叫端都查 `_REQUIREMENT_LABEL`,沒有寫死字面。
  - 其餘「只提醒」是文件裡對鏡頭席缺席的敘述,不是標籤字串。
  - `~/.claude/skills` 裡沒有「必派;缺席」。

主張 3:合併主線後沒有衝突。
- 命令:`python3.14 scripts/test_lumos.py -k csharp_lab_fixes2`,得 43 passed、0 failed。
- 命令:在 `scripts` 目錄跑 `python3.14 -m unittest test_test_quality_scan`,得 32 tests OK。

主張 4:圖譜筆記 `Systems/派工鏡頭.md` 的新 WHY 行格式沒問題。
- 命令:`python3.14 scripts/lumos lint Systems/派工鏡頭`,得 0 問題。
- 筆記裡引號內的「只提醒」不是標籤本身,也沒有被當成禁用詞。

主張 5:本輪修補沒有放寬或收緊任何擋放行判定。
- 這輪的修補差異只有標籤字串、一行測試斷言和一行筆記,沒有碰判定邏輯。

**固定席筆記**:這次鏡頭計算超時,沒有附固定席節點,沒有逐條可答。

**三問**
1. 原問題(CI 紅)的修復效果:上面主張 1 有行為證據,紅的測試現在綠。
2. 修補處的相鄰呼叫路徑:`loop next` 與 pitfalls 分級說明兩個呼叫端都經 `_REQUIREMENT_LABEL`,字串一致。標籤沒有括號,斷言仍成立。
3. 新發現:沒有。

**未驗範圍**
- `-k pitfalls`、`-k roster` 的完整子集沒有跑完。
- 前三輪已審範圍(bin/obj 判斷、keeps、spec-gate 執行筆數等)未重審。
- 全套測試未跑,依規定留給推送閘與 CI。

總結:最高等級 clean
