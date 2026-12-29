severity: major

## F1
severity: major
blocking: 是
引句:「`root` 例外,它就是全部」
依據: repro: 在複本裡用測試檔的 `_Cov` 小專案跑腳本(生效日照測試的 `_cov_env` 設成昨天),輸出如下
```
A freeze rc 0
A 材料提到 test_app.py: False
A judge ('seen', {}, '')
A pass rc 0 ✅ code-loop passed:審查通過,已留痕(分支 feat,版本 56a524a7)——n
B freeze rc 0
B 材料提到 other.py: False
B judge ('seen', {}, '')
B pass rc 0 ✅ code-loop passed:審查通過,已留痕(分支 feat,版本 f46ab729)——n
```

**問題:沒人看過的刪檔或撤回修正會被放行,記通過照樣成功。**

整份材料是「起點到 HEAD」兩個版本的直接差異。起點不是分岔點時,相對起點「淨變化為零」的改動不會印出來。判定端卻把它當成整條分支都看過。

- **A. `--base root`(在有主線的功能分支上)**
  - 輸入:分支刪掉主線既有的 `test_app.py` 並提交,然後 `code-loop freeze --base root`,記一輪乾淨,再記通過。
  - 路徑:`scripts/review_cover.py:317` 的 `_start` 對 `root` 不做任何檢查;`scripts/review_cover.py:455` 的 `_based` 遇到空樹直接回「算數」,不看 `self.now`。主程式的 `_review_cover_late_base` 也排除空樹。
  - 結果:從空樹比,被刪的檔根本不存在於任何一邊,席看不到這次刪除,判定回 `seen`。
- **B. `--base` 給得比分岔點早**
  - 輸入:主線在 `old` 之後有一筆修正,分支接進來,再把那支檔改回舊內容並提交,然後 `freeze --base old`。
  - 路徑:`_given` 只要求起點是某個分岔點的祖先,所以收下。
  - 結果:`old..HEAD` 對那支檔沒有差異,材料沒印,判定回 `seen`。主線的修正被撤回,沒人看過。
- **同一成因的另一處(只讀程式,未重現)**:有多個分岔點時,`pick_base` 只挑一個。分支若把另一側帶來的內容改回挑中那一側的版本,第一輪整份材料同樣看不到。

兩個重現都要人明確下 `--base`。但 `root` 正是 `_start` 與 `_given` 的拒絕訊息會建議的值。

**修法方向**:有分岔點時,整份材料仍要印「各分岔點到 HEAD」的差異,或直接拒收比分岔點早的起點(含 `root`)。測試要覆蓋「刪主線檔加 `root`」與「撤回主線修正加舊起點」。

## F2
severity: minor
blocking: 否
引句:「名冊上不算人數的席位(架構對齊、資安、外家這些)用 `_auditor_matches_slot` 認出來,其餘都算」
依據: repro: 載入 `scripts/lumos` 後呼叫 `_review_cover_seat(<席名>, False)`
```
外家-codex review
外家codex review
外家備援-gemini review
外家否決-codex None
外家finder-codex None
```

`scripts/lumos` 的 `_review_cover_seat`(約第 102185–102189 行)只用名冊上的完整席名「外家否決」「外家finder」做開頭比對。帳上實際出現過的 `外家-codex`(7 筆)、`外家codex`(14 筆)、`外家備援-gemini`(3 筆)都被當成一般審查席。

失敗情境:補看輪只派了 `外家-codex`,判定仍算「看完整」,與計劃寫的「外家不算人數」不符。那一席確實看過材料,所以列 minor。

## 其他逐項判定(未列為發現)

**證據包**
- 誤報: Eb209a73e24f0 理由:`scripts/lumos:102278` 的 `open` 在 `with` 區塊裡,只讀前 4096 位元組,資源會釋放。
- 誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:沒有 async 或執行緒程式,併發類也屬本 repo 範圍外。
- E876b46d7022a:外呼只有 git,經 `Tree.git` 帶共同截止時間與單次上限,`None` 轉成 `Stop("timeout")`,沒看到問題。
- Ef346573f6e5f:索引迴圈的輪次數很少,不影響。
- Eec3e726527a6:表態引的 32 MiB 分批上限只管「判是不是文字」那一步;`git diff --text` 的輸出仍整份放在記憶體。我沒構造出實際出事的輸入,不列發現。

**圖譜固定席**
- `lumos-cli-read`(search 排除 superseded):這次沒動搜尋路徑,不影響。
- `design-loop`(處置閘第五步):第五步沒改。改的是資安步驟的檔名來源,以及收斂記號的寫入條件。
- `測試假綠形態`:我只負責第 1 包,測試檔本身沒逐行審。
- `canary-record未落盤事件`:記帳前多了一道拒收,拒收時回傳碼 2 並印原因,不是靜默不落盤。
- `vendored測試套件在消費端假紅`:兩支掛鉤的白名單都加了 `scripts/review_cover.py`,一致。
- `loop-convergence-recording`、`pitfalls-code-loop`:收斂記號在內容又變時不寫,跟筆記一致。
- 尾端只列名的節點:我沒有逐篇讀。
- 派工詞沒附殘留決策段。

**角色鏡頭**
- be-api-compat:`_cap_latest_decision_for` 改回三個值,三處以上呼叫端都已跟著改。`_dirty_non_bookkeeping` 預設行為不變。舊通過紀錄在生效日前照舊放行。
- be-authz:沒有端點,不適用。

**測試與範圍**
- 沒跑任何整套或單支 repo 測試,只跑了上述重現腳本。
- 第 2 到 4 包只讀了追查需要的部分。
- 自己的暫存目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/正確性-sonnet` 已刪。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos`

最高嚴重度:major
