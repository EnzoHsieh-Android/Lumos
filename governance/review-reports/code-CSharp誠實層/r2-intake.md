# r2 收貨紀錄(2026-12-04)

材料:`r2-snapshot.patch`(1733 行,範圍 afa167a5..dc25635b,排除卷證目錄、兩本帳與設計審凍結判定;sha256 4f40ff9b6a833bcfbb360050f07d4478eff81c403cca67e33bbea66cb218cfee)、修補鏡頭 `r2-repair.patch`(725 行,51c9ab21 → dc25635b)與 `r2-repair-binding.json`。修正關卡 r1 全部通過(`r1-fixcheck.txt`)。

七席(皆 sonnet):正確性、邊界、資源、整合、通才五席讀修補差異(完整改動只在要上下文時查),架構對齊與資安兩席讀完整快照(兩份加總超過每席 1800 行,照 §3.1 第 5 步分席)。報告數:正確性 2、邊界 2、資源 1、整合 3、通才 4、架構對齊 3、資安 0(clean)。

編號:正確性 c1–c2、邊界 b1–b2、資源 r1、整合 i1–i3、通才 g1–g4、架構對齊 a1–a3(照報告內出現順序)。

## 機械三道

- report-normalize:七份全過(邊界席第 21 行列表裡寫了「嚴重度:」被當殘留宣告,退回該席只改那一句重交)。
- quote-check:有發現的六份全錨;資安席 clean、0 條,沒有引句可抽。
- refcheck:整合席 `scripts/test_lumos.py:160386-160800` 判 out_of_range(檔長 160780 行,範圍尾端超出);機械重現:`grep -c skip_dirs` 對 t_honest 那段測試 0 筆,原文主張成立,採信。

## 重現表

| id | 觀察 | 重現指令/讀法 | 結果 |
|---|---|---|---|
| c1 | 分支頂端已在主線、帶明確範圍時的早退(`if on_ml: return None`)拿掉,測試照綠 | 變異「拿掉頂端在主線早退」跑 `-k t_honest_unseen_step_edges`(修前測試) | HIT;補案例⑤後同一變異翻紅(見變異表) |
| i1 | 選擇點那格的 skip_dirs 排除改成 `dirs = []`,測試照綠 | 變異「skip_dirs 不讀」 | HIT;補案例⑥後翻紅 |
| c2 b1 g4 | 剛好 20 支沒有案例;內嵌測試路徑副檔名檢查改回字面照綠 | 變異「上限判斷大於等於」「內嵌路徑改回字面」 | HIT;補案例後翻紅 |
| a1 | 剩餘秒數手算,既有 `_git_timeout(deadline, cap=20)` 未用 | 讀 `_sc_numstat`、`_unseen_prep` 與 `_git_timeout`、`_lens_git_dl` | HIT |
| a2 | 吞 `load_platforms` 警告、暫存還原 `_PLATFORM_ROOT_WARNED` | 讀 `_unseen_decl` | HIT(放行,見處置) |
| a3 | 掛勾設在 `arm_unseen`、取消卻直接 `kg.on_ok = None` | 讀 `_codeloop_guard_verdict` 與 `_CodeloopKg` | HIT |
| g1 | 計劃〈範圍〉4 寫 merge-base 等於 HEAD 照樣會算,與程式和新寫的段落矛盾 | 讀計劃「算在單一出口」那條 | HIT |
| g2 i2 | 計劃〈範圍〉1 簽名與回傳形狀、〈用詞〉`--name-only` 過時 | 讀計劃與 `_unseen_files`、`_unseen_prep` | HIT |
| g3 i3 | `_unseen_choice_lines(res, rr)` 的 rr 沒人用 | 讀函式本體 | HIT |
| b2 | 沒有 merge-base 時印「算不出來(git 讀不到)」 | 讀 `_codeloop_guard_verdict` 的 `not mb` 早退 | HIT(放行,見處置) |
| r1 | `_vendored_skip` 的 git 呼叫不吃截止時間 | 讀 `_vendored_state` | HIT(放行,見處置) |

## 根因分組

- G1 測試缺口(修補新加或搬動的判斷沒有案例守):c1 i1 c2 b1 g4
- G2 文件與修補不同步:g1 g2 i2
- G3 截止時間第二種算法:a1
- G4 修補留下的死參數與兩種設/取消寫法:g3 i3 a3
- 放行:b2 r1 a2

## 先查世界

- G1 測試缺口:PRIOR-ART: 對這次改動的行做變異、看測試會不會紅,是 Google 差異式變異測試(只挑改到的行,https://arxiv.org/pdf/2102.11378)與 cargo-mutants `--in-diff`(只測跟 diff 重疊的變異,https://mutants.rs/in-diff.html)的做法;cargo-mutants 文件同時寫明只測改到的區域會漏掉「改一處讓別處不再被測好」的情況,不能取代全量。採用:對本輪修補與上一輪修補新加的每道判斷逐一改壞(本輪 11 道),每道都要翻紅才交回。
  方向:對 — 這組在 r1(minor)與 r2(major)連兩輪出現,兩輪都是修補新加或搬動的判斷沒案例;差異式變異正是對「這次改到的行」找沒被測住的,Google 與 cargo-mutants 都這樣做(https://arxiv.org/pdf/2102.11378 、https://mutants.rs/in-diff.html)。本輪起修補後必跑變異表,統計以最後一次程式改動之後那次為準。
- G3 截止時間:PRIOR-ART: 本檔既有 `_git_timeout`(`_lens_git_dl`、`_secev_git_left` 建在它上面),不新寫;`deadline=None` 時 `_sc_numstat` 照舊不設逾時,維持既有兩個呼叫端的行為。
- G2 G4:讀程式即可裁,屬本工具內部,沒查外部。

## 新機制的最小解理由

- 沒有新機制:`disarm_unseen()` 只是把既有的取消動作搬進類別,跟 `arm_unseen` 成對。

## 歸因(修補鏡頭)

- 有證據的修復回歸(上一輪修補造成):g1 g2 i2(修補改了行為與簽名,計劃只同步一半;修前 51c9ab21 的計劃與程式一致)、g3 i3(修補把 skip_dirs 改從 res 取,rr 變死參數;修前 rr 有用)、c2 b1 g4(上限與內嵌路徑改讀常數都是修補新加,修前沒有這些行)、a3(`kg.on_ok = None` 是修補新加)。
- 有證據的原有漏查:c1(on_ml 早退在 51c9ab21 與 dc25635b 一字不差,兩版都沒有案例)、i1(修前 skip_dirs 也沒有案例)、a1(修前 `_sc_numstat` 與 `_unseen_lists` 就是手算剩餘秒數)、b2、r1(修前同樣)。
- 未判定:無。

## 處置

- 折入(G1):c1 i1 c2 b1 g4
- 折入(G2):g1 g2 i2
- 折入(G3):a1
- 折入(G4):g3 i3 a3
- 放行:b2(不修:沒有 merge-base 是真的算不出本分支範圍,印算不出來是誠實的;換更精確的原因字樣會多一種原因字串與一條轉印測試,只提醒不擋,不值得)、r1(不修:`_vendored_skip` 是推送前分級與角色鏡頭共用的函式,加截止時間要改共用簽名;只拖慢提醒出現的時間、不影響 rc,改動清單含工具檔名才會走到;修補已把三次降成一次)、a2(不修:席位自判 minor,專案沒有單一設定讀取器,手讀 `.lumos/config.json` 本來就多處;吞警告是為了不讓同一則警告印兩次)
- refuted:none
