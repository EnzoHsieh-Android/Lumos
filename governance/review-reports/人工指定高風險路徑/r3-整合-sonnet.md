severity: minor

## i1 基準線與宣告檔「一起提交」的檢查只擋最常見的一種漏法
severity: minor
blocking: 否 隊友被擋後重跑 `lumos anchor approve` 就能自救,不會漏審,只是第一次建立清單時多繞一圈。
- spec 段落:〈做法〉9(基準線檔要跟宣告檔一起提交那一點)與 S35
引句:「基準線檔已經在版控裡(不在就回 1,訊息請人把兩支檔一起提交)」
- 情境 1:「在版控裡」若用 `git ls-files` 判,只 `git add` 還沒 `git commit` 的基準線檔也算在內。
  - 使用者全域規則要求只加自己的檔,所以 `git commit <宣告檔路徑>` 這種路徑限定的提交很常見。
  - 這時基準線在暫存區、不在被推的提交裡,驗證回 0,推得出去。
  - 隊友拉下來會看到宣告檔已存在、基準線不存在。這正是這份要修的症狀,漏洞只是變窄。
  - 推送前掛鉤現有的「簽名檔改過沒提交」用的是 `git diff --quiet`,比的是工作目錄與暫存區,看不到暫存未提交的狀態。
- 情境 2:只查基準線檔,沒查宣告檔本身有沒有提交、提交的內容是否等於簽名時的內容。
  - 核可後只提交基準線、宣告檔留在工作目錄,驗證比的是工作目錄,所以回 0。
  - 被推出去的宣告檔與基準線雜湊對不上,隊友下一次推送被擋成「缺檔」或「不符」。
  - 分級讀的是版本裡的宣告檔,所以這個不一致推送時抓不到。
- 建議:判斷改成對 HEAD 的內容(`git cat-file -e HEAD:路徑`,並比對 HEAD 版的雜湊),兩支檔都要查。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:439`(只查基準線的未暫存差異)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48236`(沒有基準線時提早回 0 的位置)

## i2 〈做法〉11 的同步清單漏了 README 與風險分級圖
severity: minor
blocking: 否 只是使用者文件變成過時描述,不影響流程是否走得通。
- spec 段落:〈做法〉11 說明
引句:「中英兩份指令參考、架構總覽、方法論那篇講錨點檔的段落」
- 清單上的文件都存在,但漏了直接講「分級來源」的使用者文件。
  - README.md 寫「先判風險:推送前用固定規則掃這次新增的程式碼」。
  - 同一段的風險分級圖 `assets/risk-review-zh.svg` 與英文版 README 也有同樣的講法。
- 這份做完後,分級還有依專案宣告路徑升級這一個來源,這句會變成不完整。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/README.md:194`、`/Users/enzo/harness/lumos-risk-paths/README.md:197`
- 提醒:清單裡的 `skills/lumos-project-notes/reference.md:83` 與 `docs/methodology/圖譜即合約.md:147` 確實有提到錨點,但沒有一句講「分級來源」。

## i3 `spec-gate --push-check` 的 light 判定獨立於分級,與升 high 並存時給互相矛盾的指示
severity: minor
blocking: 否 不會少派審查或漏過高風險留痕,`code-loop pass` 會擋下定錨為 light 的迴圈,只是指示誤導。
- spec 段落:〈做法〉4(分級函式的新理由與呼叫端)
引句:「任一種有就是 high,理由用分號串起來,不再因為殘留命中就提早回傳」
- 這份把分級讀者列進範圍,但沒提 `spec-gate --push-check`。
  - 它是另一套判定:計劃風險低、全靠人驗、小改動閘過,就印「改動風險分級:light……lumos loop next <編號> --tier light」。
  - 它不看 `_pitfall_tier` 的結果。
- 專案宣告了敏感路徑、計劃是風險低時:
  - `lumos pitfalls` 說 high。
  - 規格閘同一次推送卻說 light,叫人用 `--tier light` 開迴圈。
- 推送前掛鉤只看規格閘的 light 字樣加 `light_ok`,不看 tier,就把測試範圍縮成子集(`_down=spec_light`)。
- 這是既有行為,但這份讓它更容易發生,計劃沒寫明接受或處理。
- 建議:至少在〈實務隱患〉記一行「規格閘 light 與分級 high 並存時以分級為準」,或讓規格閘輸出在命中敏感路徑時不印 light。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:19110`、`/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:633`

## 已查過、無發現
- `_pitfall_tier` 在正式程式裡只有兩個呼叫端,都在 `_pitfall_diff_collect` 的兩個回傳點。
  - 兩處都能加欄位,不會讓另一條路的分級不一致。
  - 唯一牽動的是 `scripts/test_lumos.py:5630` 與 `:5649` 兩個測試,它們把回傳拆成兩個值,改回傳形狀時要同步改。這個檔本來就要簽名,#12 已涵蓋。
- 推送前掛鉤只用 `grep` 找 `"tier": *"high"`、`"suite"`、`"light_ok"` 等鍵,不關心多一欄。
  - 檔名在 JSON 裡是跳脫過的,不會偽造出 `"tier": "high"` 這種字串。
  - `code-loop check` 用 `splitlines` 取 JSON 那一行,而 `pitfalls --json` 已經用 `_json_text_escaped` 輸出,行分隔字元不會切壞它。
- 掛鉤、`code-loop check`、CI 對 `pitfalls` 失敗都是放行(fail-open),#4 的出錯就升 high 設計與現況相符。
- `code-loop skip` 對 high 仍被接受(`_codeloop_record_tier_ok` 只在 passed 時查分級),回退章節的說法成立。
- `_anchor_files_for` 在正式程式裡只有 `cmd_anchor_approve` 一個呼叫端。
  - 驗證、doctor 第 9 項、小改動閘 `_sc_judge` 都是直接讀基準線,不經它。
  - 清單多回一支檔不會讓它們壞。
- 工具鏈自己的 repo 沒有宣告檔,行為不變。
  - CI 的 `anchor verify` 只在工具鏈 repo 跑,消費專案沒有。
  - 自主迴圈 `governance/autonomous-loop.sh` 只在工具鏈 repo 用。
- 消費專案把 `scripts/lumos` 與掛鉤一起帶進專案(`GRAPHCTL=$REPO_ROOT/scripts/lumos`),主程式與掛鉤版本通常一致。
  - 新主程式配舊掛鉤只會印舊的固定句,與 #12 所述一致。
  - 另外舊掛鉤擋下時印的「跟登記過的版本不一樣」那段說明對宣告檔是錯的。#12 沒提到這一點,但驗證器自己的輸出會印在上面,影響很小,所以沒另列。
- 同步清單裡的檔案(06、04、08 三份指令說明、`reference.md`、兩份指令參考、`ARCHITECTURE.md`、方法論、`lumos-code-loop` 手冊)都存在。
  - `anchor` 子指令的說明文字在 `scripts/lumos:107786`。
  - doctor 的錨點項在 `scripts/lumos:48098` 起。
- `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 這兩個常數存在,`governance/anchor-baseline.json` 與 `governance/review-reports/` 都在裡面,〈做法〉5 的豁免依據成立。
- 拆掉提醒類之後,留下的〈做法〉1 到 5、9 到 12 與 S 條款都不依賴被拆走的東西。JSON 的 `hits` 與 `hits_total` 在這份裡沒有讀者,只是為下一份預留的輸出,不影響正確性。
