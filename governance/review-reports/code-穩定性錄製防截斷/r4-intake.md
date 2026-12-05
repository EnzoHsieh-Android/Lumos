# r4 收貨紀錄(code-穩定性錄製防截斷)

preflight-4: ran

## 派工與收貨

- 2026-12-05 派七席(正確性、資源、邊界與輸入、合約與圖譜一致〔整合〕、通才、架構對齊、資安),都是 sonnet,材料依 r4-dispatch.json(凍結快照 r4-snapshot.patch,範圍 430c319e..ac08423b;修補鏡頭 1a25843f..ac08423b,r4-repair.patch、r4-repair-binding.json、r4-behavior-cases.json)。這是使用者 2026-12-04 裁的破例第 4 輪(上限 3 輪),只審第 3 輪的修補。
- 七席報告從子代理逐字稿取出存檔;七席全部交回之後才寫進卷證,收齊前沒動工作目錄。各席都沒動 repo 根的 git(reflog 只有編排者自己的提交;`git worktree list` 沒有殘留)。
- 格式退回重寫,編排者沒改報告內容:正確性席沒附引句;整合席 F1、通才席 F2 的引句不在凍結快照裡。三席重寫後內容與嚴重度不變。
- 收貨三道:quote-check 七份全數錨定;refcheck 七份 missing 0、out_of_range 0;seat-check 只有觀測。
- 派工前暖鏡頭沒命中快取(外部碼表那段算到時間上限),照樣派出;各席回覆沒有附到固定席節點,圖譜鏡頭這輪等於沒有。
- 席位臨時目錄 /tmp/lumos-seat-work/code-穩定性錄製防截斷/ 這一輪收齊後已空。

## 分組

- 甲(收據讀不到時的處理,一個根因):b1(邊界 F1,major)、b2(邊界 F2)、r1(資源 F1)、i2(整合 F2)、g1(通才 F1)。第 3 輪新寫的讀收據函式只把「開檔與解析一份 manifest」包在逐種列舉的例外裡:①用 isfile 先判有沒有 manifest,沒有權限時它也回 False,讀不到的收據被當成沒有收據、舊錄製檔被刪(b1);②列收據目錄沒包(b2、i2);③深層巢狀 JSON 丟 RecursionError,不在列舉裡(b2、r1、g1)。
- 乙(文件沒跟上):i1(端到端驗收計劃還寫只清快照)、g2(skill 主文還寫自動刪只認快照)。
- 丙(架構對齊):a1(兩支查詢的註解寫 stat 列「一字不差」,實際只有判定條件相同、欄位位置不同)、a2(停錄函式的 file_cap 是布林,同檔另有一個回傳位元組數的 record_file_cap)。

## 先查世界

- 甲:PRIOR-ART: Python 的 os.path.isfile 在權限被拒時回 False 而不是丟例外(文件寫明 exists 在沒有權限執行 stat 時可能回 False,isfile 同樣靠 stat;CPython issue15221 回報的就是這個行為),所以「先判存不存在再讀」會把讀不到當成不存在;做法是直接開檔,只把 FileNotFoundError、NotADirectoryError 當成「沒有」。json 模組文件寫明極深巢狀可能丟 RecursionError。採用:不再列舉「哪些錯算讀不到」,改成只列「哪些錯算沒有」(不存在、不是目錄),其他任何例外一律判不出、這次不刪——列舉可能的錯會漏,列舉確定的「沒有」不會。不採:在原清單補 RecursionError 與 PermissionError(第 3 輪就是列舉被打穿,同族第二次)。來源:https://docs.python.org/3/library/os.path.html#os.path.isfile 、https://bugs.python.org/issue15221 、https://docs.python.org/3/library/json.html
  方向:對 — 第 3 輪 r1 與這一輪甲組是同一條「讀不到引用就不刪」;方向沒變,換的是判讀形狀(從列舉讀不到改成列舉沒有)。第 3 輪引的 git gc(https://git-scm.com/docs/git-gc)與 docker image prune(https://docs.docker.com/reference/cli/docker/image/prune/)都是「確定沒被引用」才刪;讀不到引用時它們怎麼處理我沒另查。
- 乙、丙:文件與註解對齊程式,照專案既有寫法修,不涉外部規格,沒另查。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| b1 | 邊界 F1(major) | 新案例:收據目錄 chmod 0、manifest 指著舊錄製檔,修前錄製檔被刪(紅) | HIT,折入 |
| b2 | 邊界 F2 | 新案例:receipts 目錄列不出、manifest 20 萬層巢狀,修前丟 PermissionError、RecursionError(紅) | HIT,折入 |
| r1 | 資源 F1 | 同 b2 的深層巢狀案例 | HIT,折入 |
| i2 | 整合 F2 | 同 b2 的列不出案例 | HIT,折入 |
| g1 | 通才 F1 | 同 b2 的深層巢狀案例 | HIT,折入 |
| i1 | 整合 F1 | grep 端到端驗收計劃那句仍寫只清快照 | HIT,折入:改寫成快照與沒有收據指著的錄製檔 |
| g2 | 通才 F2 | grep skill 主文那句仍寫只認快照 | HIT,折入:改寫成兩種都會刪 |
| a1 | 架構對齊 F1 | 讀兩支查詢:量測那支 stat 列 5 欄、原生那支 7 欄,判定條件相同 | HIT,折入:兩支註解改成「判定條件相同、欄位位置不同」;沒有測試釘這段註解(grep 確認) |
| a2 | 架構對齊 F2 | 讀碼確認兩個名字型別不同 | 放行,理由見下 |

## 放行理由

- a2:純命名,兩者在同一個函式裡不會同時出現(record_file_cap 是算上限的函式,file_cap 是停錄函式的布林參數,意思是「這次錄製有沒有開檔案上限」),呼叫端都用關鍵字傳值;改名要動第 3 輪以前的呼叫點與測試,收益只在讀碼,不改。

## 折入後驗證

- 先紅後綠:新案例(收據目錄進不去、receipts 列不出、manifest 深層巢狀)在折入前的實作(ac08423b)上紅,折入後綠;另補「收據目錄底下有一般檔案照刪」與「manifest 帶 BOM 照認」兩案,守住改寫後「沒有」的邊界。
- 變異(對這次重寫的讀收據函式逐個判斷改壞;每處只跑 -k cycle_trace_prune):12 處殺 11、存活 1(manifest 帶 BOM 改成不吃 BOM);收據重跑腳本用 utf-8-sig 讀,帶 BOM 是合法收據,補案例後重跑那 1 處,殺掉。最後 12 處全殺。
- 相關子集:-k android_memstab 577 過 0 紅;-k android_native 229 過 0 紅;-k receipt_rerun 6 過 0 紅。
- 筆記:改到的計劃與端到端驗收計劃兩篇 lumos lint 0 問題。
