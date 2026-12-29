severity: major
以下是外部審稿結果。我沒跑任何測試，只做了一個小 git 實驗（確認第 1 條），臨時目錄已刪。

## 發現

**1. 分段審查的分支永遠記不了通過**
severity: major
blocking: 是，照字面實作會讓現有支援的走法永遠判不出。
引句:「材料的分岔點要是現在分岔點的祖先(或同一個)。」
- 手冊允許分段審查，凍結材料用分段範圍，起點可以是功能分支上的提交。file: `skills/lumos-code-loop/freeze.md:5`
- 這時材料的分岔點是分支上的提交，不是主線分岔點的祖先。實驗中 `merge-base --is-ancestor` 回 rc=1，所以判不出。
- 補看輪若照手冊再分段，結果一樣。就算放寬祖先檢查，只看最後一輪材料也蓋不到前面幾段。
- 計劃沒提分段審查。要嘛明文廢掉這個走法，要嘛讓判定認得多段。

**2. 工具印的記帳範本叫人把 `--spec` 填成計劃筆記**
severity: major
blocking: 是，照範本做會記進一份沒有第一行的「材料」。
引句:「生效日後,代碼審的 `lumos canary record` 沒帶 `--spec` 就擋」
- 代碼審迴圈的 `record_cmd`、處置範本、`disposal_gate` 都印 `--spec <計劃節點.md>`。file: `scripts/lumos:32430`、`scripts/lumos:32469`、`scripts/lumos:32477`
- 照抄的話，記帳只提醒不擋。到 `code-loop pass` 讀不到第一行，回判不出；這時帳上那輪已改不了，只能多開一輪。
- 計劃只要求範本帶 `--tokens`。代碼審的範本要改成 `--spec <凍結材料>`。

**3. 補看輪的派工詞只叫審查員看「重大問題的修補」**
severity: major
blocking: 是，沒人看過的檔會被派工詞排除在外。
引句:「派誰、超過上限時怎麼辦照末輪修補複看的規則,並點名沒人看過的檔。」
- 現行專用段寫死「上一輪找到的重大問題已經修了」「只判那次修補」。file: `skills/lumos-design-loop/templates.md:266`
- 它接在 §3.1 後面。§3.1 要求修前提交、`rN-repair.patch`、修補前後案例。
- 新的觸發情境是只有小問題、接主線撞到、事後加檔，根本沒有重大問題。審查員照字面只看修補，回報乾淨。工具看帳與快照涵蓋完整，判「看過」放行。
- `templates.md` 不在 S24 或範圍 9 點名的改動裡。需要另寫「內容又變」版的派工段。

**4. 補看輪沒有停損**
severity: major
blocking: 是，無人值守時會一直開輪。
引句:「超過上限的補看輪不用先問人;補看又找到重大問題而且修了,才照既有規則交給人。」
- 第 3 輪只有小問題、折了 → 補看第 4 輪又有小問題、折了 → 內容又變 → 第 5 輪，依此類推。
- 上限與人裁只在重大問題時生效。file: `scripts/lumos:25624`
- 唯一出口是編排者自己決定改用「接受」。擋下訊息沒講這條，只給開補看輪與不審。
- 需要定連續幾輪後交給人，或在擋下訊息與 `loop next` 寫明「小問題接受、別改」。

**5. 只有小問題時，人裁接受風險不起作用**
severity: major
blocking: 是，人裁了還是被擋。
引句:「不用、不適用(每筆都帶輪次的代碼審) | 有沒人看過的、判不出」
- 決定函式在最後一輪沒有重大問題時直接回「不用」，根本不讀人裁。file: `scripts/lumos:25624`
- 依新表，「不用」加內容變了就是「要複看」。
- 失敗情境：到上限，最後一輪只有小問題、折了，使用者記 `accept-risk`（到上限才記得了），`pass` 仍然擋。
- S13 的「人裁接受風險之後沒再改應記得過」在這條路上不成立。

**6. 「回退」寫的關閉開關，在線上檢查會變紅**
severity: major
blocking: 是，照文件關掉後主線 CI 會擋。
引句:「只想先關掉時,把生效日的環境變數設成遠期(會印提醒並留一筆紀錄)。」
- 本機設了環境變數，`pass` 寫出 `by: not-judged`，`at` 是現在，晚於常數生效日。
- 推送檢查要求 `not-judged` 的 `at` 早於生效日。
- CI 跑 `code-loop check --strict` 時沒有你的環境變數，高風險合併因此被擋。file: `.github/workflows/ci.yml:283`
- 「生效日」要講清楚是常數還是覆寫值。開關得是版控內的設定，CI 才讀得到。
- 另外 S20 要求推遲時一律「印提醒、留一筆」，但依據的那支先例只在推遲改變了結果時才記。

**7. ⚠ 消費專案更新那一刻，進行中的分支沒有過渡**
severity: major
blocking: 是，更新完當場全部被擋。
引句:「過渡只在三個條件都成立時給:迴圈在生效日前開始、現在(機器時鐘)還沒過生效日加 7 天、最後一輪的材料沒有第一行。」
- 生效日是工具鏈合併隔天的常數。消費專案兩週後才更新，過渡已經過期。
- 進行中迴圈的舊材料沒有第一行，一律判不出。
- 舊工具在生效日後記的通過紀錄沒有 `reviewed` 那一格。更新後推送檢查與合併側檢查都不認，要重記；重記又因舊材料被擋，得多派一輪。
- 〈天花板〉只寫了反方向（舊紀錄照算）。
- ⚠「過渡 7 天」是替使用者裁的，是否刻意不管消費專案我判不準。計劃至少要寫明。

**8. 換掉凍結指令會撞到現有測試，計劃沒列**
severity: minor
blocking: 否，CI 會抓到。
引句:「手冊與程式裡手打的凍結指令全部換成它。」
- `t_code_loop_freeze_cmd_excludes_evidence_dir` 斷言 `Systems/pitfalls-code-loop`、卷證壓縮計劃、`freeze.md` 都至少含一次舊指令常數，還斷言資安席與記帳訊息用那個常數。file: `scripts/lumos_tests/test_035_evidence_xz.py:1521`
- 這跟 S24 的「舊凍結指令 0 處」直接衝突。

**9. 新檔與新子指令要改的清單漏了幾份**
severity: minor
blocking: 否，多半有守衛會紅。
引句:「並登記進安裝清單、錨點清單。」
- `code-loop freeze` 要登記進 `EVIDENCE_NEEDS` 或 `EVIDENCE_FREE`，否則 `t_evsp_registry_guard` 紅；缺證據的工作樹上這支指令也會被擋。file: `docs/lumos-toolchain-knowledge/Systems/審查證據補取.md:48`
- `pre-commit` 與 `post-commit` 的工具檔白名單要加 `review_cover.py`。file: `scripts/hooks/pre-commit:320`、`scripts/hooks/post-commit:82`
- CI 的 ruff 清單逐檔列名，新檔不會被查。file: `.github/workflows/ci.yml:76`
- `test_lumos.py` 開頭要加 `LUMOS_REVIEW_COVER_SINCE=9999-12-31`，否則生效日一過，既有造帳測試大片紅。改這支檔還要重簽錨點。file: `scripts/test_lumos.py:268`

**10. 修正還沒提交就問閘，會印「可以收」並寫收斂記號**
severity: minor
blocking: 否，之後的 `pass` 仍會擋。
引句:「記通過與處置閘、`loop next` 三處都用同一份判定結果的算法,不各寫一份。」
- 判定只比 HEAD。手冊順序是折完就記帳、問閘，之後才併成功能提交。file: `skills/lumos-code-loop/finish.md:22`
- 這時 HEAD 等於看過的版本，判「都看過」，跟 S15 的用意相反，收斂統計被灌水。
- 處置閘與 `loop next` 遇到非簿記的未提交改動，應視為內容已變。

**11. 補看輪不派架構對齊的理由，對新內容不成立**
severity: minor
blocking: 否，席數是已裁定的取捨。
引句:「補看要省:標準一席、高風險兩席;派工詞點名沒人看過的檔」
- 現行例外的理由是「前面的輪次已經派過，這一輪只看那次修補」。file: `skills/lumos-code-loop/record.md:13`
- 事後新增整支檔時，架構對齊從沒看過它。這跟「每個分級都派架構對齊」打架，應在推翻舊裁定表寫明。

## 固定席逐條判
- **`Systems/pitfalls-code-loop`**：會影響。凍結指令那行有測試逐字釘住（第 8 條）。`pitfalls --diff` 排除卷證的行為不受影響。該節點沒有合約行。
- **`Systems/loop-convergence-recording`**：會影響收斂記號的寫入時機（第 10 條）。處置閘的通過與否、凍結判定內容照計劃不變。沒有合約行。
- **`Systems/審過的內容`**：是要新開的節點，沒有既有合約可破壞。

## 逐節與風險類
- **已讀，無 finding**：為什麼、PRIOR-ART、用詞、需求原話、不做、依據來源、驗收方式、審計修正紀錄。
- **看過的提交在壓提交後沒有分支指著**：我沒發現撞牆。分支的 reflog 還在，清掉了也能靠補看輪解開。
- **Codex 編排與拆席審**：除第 1 條外沒發現衝突。
- **效能**：約十次 git，推送檢查只多算一次指紋，無 finding。
- **資源釋放**：`merge-tree` 只留 git 會清的物件，無 finding。
- **回退**：第 6 條。
- **遷移**：第 7 條。
- **守衛面**：第 2–5 條。
- **金流、對外送出、不可逆**：同意計劃的排除。

**總結：最嚴重等級 major；blocking 共 7 條（第 1–7 條），minor 4 條。**

審稿檔案：`/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/governance/review-reports/記通過認看過的內容/r1-snapshot.md`
