# r4 收貨紀錄(2026-12-04)

材料:`r4-snapshot.patch`(2557 行,範圍 afa167a5..e75cfe31,排除卷證目錄、兩本帳與設計審凍結判定;sha256 2333c7f843c0d5ae2baacb56ed2a8f032158509839cb27bb6f2e42fc1087f3e7)、修補鏡頭 `r4-repair.patch`(1085 行,40a011ec → e75cfe31;sha256 e32f26bb6fd2a0f0135d0bcd91c9dc3493f89d0cf31985d4802596a68fe7466c)與 `r4-repair-binding.json`。修正關卡 r3 通過(`r3-fixcheck.txt`)。本輪是到上限後人裁加開的一輪(`loop cap-decision --decision extra-round`,無人值守代裁;跑滿回顧已記)。

七席(皆 sonnet):正確性、邊界、資源、整合、通才五席讀修補差異,架構對齊與資安兩席讀完整快照(資安 scope-lines 2557)。報告數:正確性 1、邊界 1、資源 0(clean)、整合 1、通才 2、架構對齊 4、資安 0(clean)。資源席逐字稿有兩則含等級宣告:第一則是完整報告,第二則只補一句「背景 `-k honest` 101 通過」、結論不變;存檔取完整那則。

編號:正確性 c1、邊界 b1、整合 i1、通才 g1–g2、架構對齊 a1–a4(照報告內出現順序)。

## 機械三道

- report-normalize:七份都已是正規化格式。
- quote-check:有發現的五份引句全錨;資源、資安 clean、0 條,沒有引句可抽。
- refcheck:0 out_of_range;`governance/residual-index.json` 列成 missing,是邊界、資源、整合席在「未驗範圍」寫「沒去翻這支檔」時帶到的路徑,不是發現的佐證,不影響採信。

## 重現表

| id | 觀察 | 重現指令/讀法 | 結果 |
|---|---|---|---|
| c1 b1 i1 g1 a1 | `_json_at_ref` 沒給截止時間時,單次 git 上限從 20 秒(`_lens_git` 預設;修前 `timeout=10` 是沒傳下去的死參數)變成 10 秒,違反「None 時行為不變」 | 新案例把 `_lens_git` 換成記錄 `timeout` 的替身,各呼叫一次沒給與有給截止時間:修前(e75cfe31 的寫法)記到 `[10, 10]` 翻紅;席位以兩版替身實測 40a011ec 是 `['default20']`、e75cfe31 是 `[10]` | HIT |
| g2 | 沒看提醒那步先呼叫 `_codeloop_disp_range`,裡頭 `merge-base` 沒設上限、`_mainline_ref` 沒傳截止時間 | 讀 `_codeloop_unseen_step` 與 `_codeloop_disp_range`;同一支在推送判定的表態步驟已用同一組參數先呼叫過 | HIT(放行,見處置) |
| a2 | 沒看提醒那格讀可信版本 skip_dirs 前多一道「工作目錄原文提到 skip_dirs」的條件,選擇點本身無條件讀 | 讀 `_unseen_prep` 與 `_choice_changed` | HIT(放行,見處置) |
| a3 | 三格共用的選填 dict 叫 `memo`,鄰居同類叫 `cache` | 讀 `_choice_changed_cached`、`_choice_spec_calc` | HIT(放行,見處置) |
| a4 | `_diff_range_ends` 遇 `A...B` 的 `merge-base` 用固定 `_disp_git_timeout()`,不吃截止時間 | 讀 `_diff_range_ends`;`_codeloop_disp_range` 產出的範圍是 `..` 形狀,走不到那段 | HIT(放行,見處置) |

## 根因分組

- G1 選填截止時間參數改變了沒給時的既有行為:c1 b1 i1 g1 a1
- 放行:g2 a4(算範圍那步不吃共用截止時間,既有函式)、a2(觸發條件取捨)、a3(命名)

## 先查世界

- G1:PRIOR-ART: Go context 沒有期限的 `context.Background()` 衍生出來的呼叫不會被加上期限,只有帶 deadline 的 context 才縮短下游(https://go.dev/src/context/context.go);gRPC 沒設 deadline 的呼叫照預設行為、設了才把剩餘時間傳給下游(https://grpc.io/docs/guides/deadlines/)。採用:本檔既有 `_git_timeout(deadline, cap=…)` 寫法(沒截止時間回 cap、有就取較小者;鄰居 `_lens_git_dl` 同),在 `_json_at_ref` 只在有截止時間時才把上限傳給 `_lens_git`,沒給時不傳、照舊吃 `_lens_git` 的預設 20 秒。這組與 r3 的 G1(截止時間沒傳到每一層)同屬截止時間傳遞,但本輪那組沒有 major,不加方向行。

## 新機制的最小解理由

- 沒有新機制:改回「沒給就不傳」,有給才用既有 `_git_timeout(cap=)`。

## 修補後變異表(以最後一次程式改動之後為準)

對 `_json_at_ref` 這次改的判斷逐一改壞,跑 `-k t_honest_unseen_prep_deadline`:沒給截止時間也傳上限、上限不夾 timeout 參數、有截止時間也不換算、沒時間照跑,共 4 道全部殺掉,0 存活。新案例在修前寫法上翻紅(記到 `[10, 10]`)。相關子集 honest 102、vendored 141、json_at 2、trusted 76、skip_dirs 31、arch_target 181、role_card 22 全綠。

## 歸因(修補鏡頭)

- 有證據的修復回歸(上一輪修補造成):c1 b1 i1 g1 a1(40a011ec 的 `_json_at_ref` 沒把 `timeout` 傳給 `_lens_git`,e75cfe31 起傳;席位兩版替身實測 20 對 10)、a2(`_choice_skip_dirs_at(rr, rng, deadline=deadline)[0] if _choice_skip_dirs_in_worktree(rr)` 在 40a011ec 出現 0 次、e75cfe31 出現 1 次;屬刻意取捨,不是缺陷)。
- 有證據的原有漏查:g2、a4(`_codeloop_disp_range` 那行無上限 `merge-base` 與 `_diff_range_ends` 的 `merge-base` 在分支起點 afa167a5 已各出現 1 次)、a3(`memo = {"decl": decl}` 在 afa167a5 出現 0 次、dc25635b 起出現 1 次,r1 修補引入)。
- 未判定:無。

## 處置

- 折入(G1):c1 b1 i1 g1 a1
- 放行:
  - g2(不修:`_codeloop_disp_range` 是表態與盲判共用的既有函式,推送判定在表態步驟已用同一組參數先呼叫一次,git 真卡住時在那一步就卡住,提醒這格沒有多出新的卡住機會;改它要動表態與盲判共用的簽名,超出這條分支的範圍。計劃依據表已把「一路傳到每一層」收窄成實際涵蓋的兩條鏈)
  - a4(不修:`_diff_range_ends` 的 `merge-base` 有固定 8 秒上限,不會無限卡;只在範圍是 `A...B` 時才跑,提醒這格拿到的範圍一律是 `_codeloop_disp_range` 產出的 `..` 形狀)
  - a2(不修:為了只在工作目錄提到 skip_dirs 時才多跑讀可信版本那幾支 git;可信版本有、工作目錄刪掉時少扣、多唸,方向安全,`_unseen_prep` 說明與計劃已寫明,席位自判是取捨)
  - a3(不修:席位自判 ⚠、專案 `cache` 的鍵形狀本身也不統一;三格共用的 dict 只在 `_codeloop_unseen_step` 一個呼叫端內部傳,不跨範圍,改名只是字面)
- refuted:none
