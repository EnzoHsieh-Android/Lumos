# code-選擇點存活分得開的輸入 代碼審 r2 收貨紀錄

## 收貨(2026-12-03)

八席全部交回後才一次存檔:正確性 1、邊界 2、資源 1、測試合約 1、通才 2、架構對齊 1、規格符合 3、資安 0,共 11 條;blocking 2 條(C1、B1,同一件事)。八份都已正規化。審查席臨時目錄與四席留在指定位置外的唯讀副本(`/private/tmp/lumos_d9.py`、`lumos_head_d9.txt`、`lumos-d9.py`、`lumos-seat-work-x.py`、`plan_d9.md`)確認沒有程序開著後用字面路徑刪除。

記帳更正:r1 各席 `--reviewed` 填成各自那一包的指紋,處置閘 G3 判同輪 hash 分裂;帳只能追加,r1 那筆照留,r2 起各席一律填 `r2-snapshot.patch` 的指紋、`--snapshot` 填同一份。

審材:`r2-snapshot.patch`(merge-base 4797d025 → d9f43b1f,排除審查卷證與治理帳,3781 行);修補差異 `r2-repair.patch`(966aaaf7 → 58c8de777)與 `r2-repair-binding.json`。修正關卡 r1:全部通過(244 秒;提醒推送前重跑 `lumos guard kill Systems/canary-audit --id 259cf76bb8ae`)。

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| G1(通才) | 「「時間與環境」」短於 10 字下限 | 計劃第 115 行有原文 | HIT,採信 |

## 修補因果(regression)

- **C1、B1(major)——有證據的修復回歸**:兩席各自載入修前 966aaaf7 與修後 d9f43b1f 兩版,同一份 CRLF 檔、同一個真實管線產生的多行身分 `old`(LF 相接):修前 `ranges {'g': (5, 6)}`、修後 `ranges {}`、`later ['g']`。根因:真實流程 `_kt_sit_read_many` 已把 `\r\n` 正規化成 `\n`,身分 `old` 從不帶 `\r`;r1 邊界席 B1 用未經正規化的文字重現,是**錯的前提**,r1 照它把 `_KillCompileCore` 改成 `newline=""` 反而讓多行 `old` 對不上。測試 `t_choice_infect_crlf_apply` 手造帶 `\r` 的 `old`,真實流程不會產生,抓不到。
- **B2——修復回歸(文件)**:guard-kill 那條 PITFALL 照錯的根因寫。
- **R1、G1——修復回歸(文件)**:這輪把「嫌疑太多」改成獨立原因,`_apply` 說明與計劃第 115 行沒跟上。
- **G2——修復回歸(歸類)**:「嫌疑太多」歸「時間與環境」,但那是觀測式本身把編譯弄壞,會讓同檔存活多時被排除在 RETIRE-IF 分母外。
- **A1——未判定**:修補選了 `_git_head` 而同流程用 `_lens_full_sha`,行為等價,沒有可比的兩版差異。
- **T1——未判定**:寫端 `newline=""` 在 POSIX 等價;隨 C1 撤回而不存在。
- **X1、X2、X3——原有漏查**:實作與計劃字面不同的三處(沒傳 `on_row` 改結尾補記、原樹對照組紅記平台組沒進準備、`_kill_target` 擋下記觀測式沒套上),修前就存在。

## 根因分組與處置(11 條全折)

| 組 | 條目 | 折法 |
|---|---|---|
| CRLF 撤回 | C1、B1、B2、T1 | 撤回 `_KillCompileCore` 與 `_choice_file_text` 的 `newline=""`,回到跟 `_kill_merge_apply` 同一種文字模式讀寫;`t_choice_infect_crlf_apply` 改餵真實管線產生的身分(CRLF 檔、重複行、多行 `old`),斷言觀測與合批編譯都套得上、還原後位元組等於原版;刪掉手造 `\r` 的案例;guard-kill 那條 PITFALL 改寫成「r1 曾誤判 CRLF 根因,真實流程已正規化,保留原換行反而害多行 old」 |
| 原因歸類與說明 | G2、R1、G1 | 「嫌疑太多」改歸「套不上」;`_apply` 說明、計劃第 57 與 115 行一起改 |
| 讀 HEAD | A1 | `_infect_head_moved` 改用 `_lens_full_sha(self.rr, "HEAD")`,跟 `_choice_kill_base` 同款 |
| 計劃字面 | X1、X2、X3 | 計劃〈觀測怎麼跑〉改成照實(不收錯誤列、結尾補記);原因表補「原樹對照組紅記平台組沒進準備」「寫檔圍欄擋下記觀測式沒套上」;X2、X3 各補一支測試 |

## 先查世界

PRIOR-ART:CRLF——Python `open()` 預設通用換行模式讀入時把 `\r\n` 轉成 `\n`、寫出時在 POSIX 不轉(https://docs.python.org/3/library/functions.html#open );git 的換行轉換由 `.gitattributes` 的 `text`/`eol` 與 `core.autocrlf` 決定,工作樹可能是 CRLF 而內部物件是 LF(https://git-scm.com/docs/gitattributes )。Lumos 選擇點流程本來就先正規化成 LF 再算身分,同族的 `_kill_merge_apply` 也用文字模式;採:撤回、對齊既有正規化。
方向:對 — 這組(換行處理)r1、r2 都有 major;但 r2 的 major 是 r1 誤判前提下的修補造成,撤回到既有的「先正規化成 LF」就跟 Python 預設與同族 `_kill_merge_apply` 一致(上兩個來源);不再另外發明保留換行的寫法。
PRIOR-ART:其餘組是本 repo 內部對齊(`_lens_full_sha`、`_CHOICE_INFECT_WHY` 歸類、計劃字面),沒有外部做法可借。
