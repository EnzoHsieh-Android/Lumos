severity: minor

一則 minor。「審查員沒看到某處改動、材料沒有任何一行說明、工具卻當成看過」的輸入,我沒有造出來。

## F1
severity: minor
blocking: 否
(推論:沒有找到非刻意、又能讓程式真的跑起來的攻擊路徑)

引句:「不是圖檔、影片這類的」

依據:`scripts/lumos` 的 `_review_cover_notes` 與 `_review_cover_pass_say`。

- 這次修補讓材料對沒印的內容一律寫「直接打開看,看過才算數」,圖檔也寫。
- 計劃也寫明圖檔不開例外,因為文字檔開頭放圖檔記號就能讓新內容不見。
- 但凍結成功與記通過時印給編排者的提示仍說「不是圖檔、影片這類的,請席直接打開看」,等於在提示端保留了同一個例外。

失敗情境(四件):

- **誰:** 照常操作的 AI 編排者。
- **從哪:** `lumos code-loop freeze` 印出的提醒。
- **送什麼:** 沒有副檔名、沒有 `#!`、開頭是 `RIFF` 等記號、夾解不開的位元組的檔。
- **拿到什麼:** 編排者照提示把它當圖檔,不叫席打開,工具仍算看過。

材料裡那一行還在,席讀到會照做,所以只算 minor。「這種檔非刻意出現、而且會被執行」我舉不出實例。

重現:臨時 repo 裡把 `tool` 改成 `RIFF\nrm_something\n\xa4\xa4\0\n` 再凍結。

| 版本 | 材料 | 指令提示 |
|---|---|---|
| 3635fc65 | 有「沒有印全:"tool" 的這一版」 | 「不是圖檔、影片這類的,請席直接打開看」 |
| c3cbc3a5 | 只有 `Binary files … differ`,沒有說明行 | 同一句 |

歸因:有證據的原有漏查。提示文字在 c3cbc3a5 已經一樣;修補補上了材料那一行,沒同步改提示。建議把兩處提示裡「不是圖檔、影片這類的」拿掉。

## 三類鏡頭
- **①提示注入:** 材料新增的兩種說明行,檔名都經 `_quoted` 跳脫換行與看不見的字元,不能自成一行。指令提示裡的檔名走 `_out_clean`。沒有新增可利用的路徑。
- **②讀寫與執行越界:** 這次修補只多了幾個寫死的 `git -c` 值,沒有外來字串進指令、沒有新的寫檔路徑。沒看到新的密鑰或信箱。測試裡的 `curl evil.example` 只是檔案內容,不會執行。
- **③一步走過的守衛:** 除 F1 外沒找到。判定邏輯 `since` 這次沒改。本機 `.git/info/attributes` 釘不了,計劃與程式註解已寫明。
- **併發類檢核題:** 範圍外,標誤報。
- **表態記錄:** 只核到 `py-hotpath` 那類寫法與資安無關,其餘表態沒有逐條驗。

## 三問
我跑測試用的是 3635fc65 的複本,以及 c3cbc3a5 的複本加上修後的測試檔。一次跑一支。

**① 原問題修好了嗎?**

| 組 | 測試 | 修前 | 修後 |
|---|---|---|---|
| 圖檔開頭的例外 | `t_cover_freeze_every_kind_accounted` | 3 條紅(197 組中 150 支沒交代) | 10/0 |
| 同上 | `t_cover_freeze_mixed_sides` | 1 條紅 | 19/0 |
| git 設定改變材料 | `t_cover_freeze_ignores_git_settings` | 多組設定紅 | 14/0 |
| 撞到的檔 | `t_cover_freeze_clash_accounted` | 超過 180 秒逾時,內容對錯**未判定** | 2/0(460 種組合) |
| 撞到的檔跑得慢 | `t_cover_freeze_clash_batch` | 沒跑 | 2/0 |

- 前兩組有修復的行為證據。
- 「分岔點不只一個時漏掉一邊」那條,`t_cover_two_fork_points` 與 `t_cover_freeze_no_auto_merge` 我沒跑,**未判定**。程式上 `len(bases) == 1` 才看衝突記號,讀起來方向正確。

**② 正常、錯誤與相鄰路徑還成立嗎?**

修後以下幾支全過:

| 測試 | 結果 |
|---|---|
| `t_cover_freeze_against_auto_merge` | 15/0 |
| `t_cover_freeze_file_becomes_folder` | 8/0 |
| `t_cover_freeze_odd_index_settings` | 8/0 |
| `t_cover_freeze_prints_every_judged_file` | 8/0 |
| `t_cover_freeze_skips_records` | 10/0 |

這些沒在修前對跑。整套測試沒跑,掛鉤與推送端的路徑沒驗,不保證整體沒有回歸。

**③ 新發現在修前、修後的結果?** 只有 F1,見上表。

我沒看到這次修補夾帶跟修正無關的改動(只比 `scripts/` 的 c3cbc3a5..3635fc65)。新檔與同類檔的做法一致性不屬資安面,沒另外比。

## 固定席筆記逐條
下面的「沒碰」指 r7 材料:它只改 `scripts/lumos`、`scripts/review_cover.py`、測試、兩篇筆記與錨點檔。整個分支範圍裡的掛鉤與 CI 改動不在我的材料內,我沒審。

| 筆記 | 回答 |
|---|---|
| canary-record 未落盤事件 | 牽連的 C# 慣例測試檔沒碰 |
| vendored 測試套件在消費端假紅 | `pre-commit` 沒碰;新測試在消費端的行為沒驗 |
| loop-convergence-recording ★RISK★ | 記帳路徑沒碰 |
| design-loop ★INVARIANT★(處置閘第五步) | 沒碰 |
| lumos-cli-read ★INVARIANT★(search 排除 superseded) | 沒碰 |
| pitfalls-code-loop ★RISK★ | 只改材料產生用的 git 參數與指紋常數,分級邏輯沒碰 |
| 測試執行器 | 新測試在負載下最慢 37.7 秒,上限 180 秒 |
| 測試假綠形態 ★INVARIANT★(還原翻紅要配前置斷言) | 上表三支在修前確實紅;其餘未做還原驗證 |
| 其餘只列名的節點 | 沒逐篇打開,材料沒改到它們的內容,不下結論 |

我自己那層臨時目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已刪。原 worktree 只讀,`git status` 裡的未追蹤檔不是我產生的。
