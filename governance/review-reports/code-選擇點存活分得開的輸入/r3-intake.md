# code-選擇點存活分得開的輸入 代碼審 r3 收貨紀錄

## 收貨(2026-12-03)

八席全部交回後才一次存檔:正確性 1、邊界 3、資源 0、測試合約 5、通才 2、架構對齊 0、規格符合 1、資安 0,共 12 條,全部 minor、blocking 0。八份 report-normalize 都不用改。審查席臨時目錄 `/private/tmp/lumos-seat-work/code-選擇點存活分得開的輸入` 確認沒有程序開著後用字面路徑刪除。

審材:`r3-snapshot.patch`(merge-base → 1e219a35,排除審查卷證與治理帳,3816 行);分包 `r3-pack-code.patch`(1294 行)、`r3-pack-test.patch`(1186 行)、`r3-pack-notes.patch`(397 行);修補差異 `r3-repair.patch`(d9f43b1f → 3f823069c,425 行)與 `r3-repair-binding.json`。各席 `--reviewed` 一律填 `r3-snapshot.patch` 的指紋。

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| C1(正確性 #2) | 「`def _kt_sit_read_many`」不在凍結材料 | 既有程式 `scripts/lumos` 的 `_kt_sit_read_many` 定義行有原文;席位引既有程式當佐證 | HIT,採信 |
| B2(邊界 #3) | 「整組記「嫌疑太多」」短於 10 字下限 | 凍結材料計劃第 159、309 行有原文 | HIT,採信 |
| 資安 #1(對照紀錄,非發現) | 「target = os.path.realpath(os.path.join(wt, str(file or "")))」不在凍結材料 | 既有程式 `scripts/lumos` 的 `_kill_target` 內有原文 | HIT,採信 |

## 修補因果(regression)

- **C1、B2、G2——有證據的修復回歸(相對 r1 版)**:r2 撤回 `newline=""` 後,還原退路回到文字模式,CRLF 檔走退路會寫成 LF。原始功能提交 966aaaf7 就是文字模式,所以相對原始版是原有行為;只在 git checkout 失敗時才走。
- **B1——有證據的修復回歸(窄輸入)**:只用單獨 `\r` 換行的檔,r1 版套得上、r2 版套不上;`_kt_sit_read_many` 只正規化 `\r\n`。原始版同樣套不上。
- **B3、G1、T1、T2、T5——修復回歸(文件)**:r2 修補改了歸類與 PITFALL,測試說明、筆記措辭與 S15 條款沒跟上。
- **T3、T4——原有漏查**:圍欄 `.git` 側與讀不到 HEAD 的分支,修前就沒有測試。
- **S10——原有**:Kotlin 語意人工驗收紀錄本來就排在推送前。

## 根因分組與處置

| 組 | 條目 | 處置 |
|---|---|---|
| 文件沒跟上修補 | B3、G1、T1、T2、T5 | 折入:`t_choice_infect_too_many_suspects` 說明改成套不上類;guard-kill 的 CRLF PITFALL 改寫成現況描述、根因寫 `_kt_sit_read_many` 只正規化 `\r\n`、註明單獨 `\r` 不支援、輪次放進出處;計劃 S15 補 CRLF 多行、原樹對照組紅、圍欄擋下三件事並綁 `t_choice_infect_crlf_apply`、`t_choice_infect_control_red`、`t_choice_infect_target_fence` |
| 還原退路不保留位元組 | C1、B2、G2 | 放行:只在 git checkout 失敗時走,只寫隔離工作樹、跑完即丟;跟同族 `_kill_merge_apply` 慣例一致;要改得動程式,最後一輪後改程式會再開一輪。追蹤:Issues/感染觀測還原退路與覆蓋缺口 |
| 單獨 `\r` 換行 | B1 | 放行:舊 Mac 換行在 Kotlin 專案罕見,跟 `_kill_merge_apply` 一致;計劃〈寫檔、編譯與還原〉與 guard-kill PITFALL 已註明不支援、記套不上 |
| 測試覆蓋缺口 | T3、T4 | 放行:行為本身有共用函式測試(`t_kill_target_git_shared`)與程式守著,缺的是觀測路徑那一側的斷言;追蹤:Issues/感染觀測還原退路與覆蓋缺口 |
| 人工驗收 | S10 | 放行:Kotlin 語意只能人工驗,排進推送前待辦,沒做就在推送說明照實記後補 |

## 先查世界

PRIOR-ART:換行——Python `open()` 預設通用換行模式讀入時把 `\r\n` 與單獨 `\r` 都轉成 `\n`(https://docs.python.org/3/library/functions.html#open );git 的換行轉換只處理 CRLF 與 LF,沒有單獨 CR 的設定(https://git-scm.com/docs/gitattributes )。採:維持文字模式、單獨 `\r` 列為不支援,跟同族 `_kill_merge_apply` 一致。
方向:對 — 換行這組 r1、r2、r3 都有發現,但 r3 全是 minor,而且是撤回後回到 Python 預設與 git 的主流行尾(上兩個來源);保留位元組的退路列入議題,不在這個迴圈再改程式。
PRIOR-ART:其餘組是本 repo 內部的文件與測試對齊,沒有外部做法可借。
