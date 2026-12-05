# r2 收貨紀錄(code-git-diff一律關外部驅動器)

## 派工與收貨

- 派工前 `loop fix-check code-git-diff一律關外部驅動器 --round r1` 全部通過(194.6 秒,修正前 30d1d41a6 → 修正後 1b4373d58);它另提醒 Systems/canary-audit 有一條殺傷力配方指著改過的檔,要重跑 `lumos guard kill Systems/canary-audit --id 259cf76bb8ae`(不在本迴圈範圍,收尾報告轉述)。
- 派兩席全新代理(正確性-sonnet、架構對齊-sonnet),材料依 r2-dispatch.json:r2-snapshot.patch(51b8c7b11..1b4373d58,排除卷證與帳本,1280 行)、r2-repair-review.patch、r2-repair-binding.json、r2-behavior-cases.json;派工詞寫明不讀 r1- 開頭的檔。
- 兩席都交回後才一次寫進卷證;報告從子代理逐字稿取出原樣存檔。`git -C <工作樹> reflog -3` 頂端仍是 1b4373d58 的提交,兩席各自刪了自己的臨時目錄。
- 收貨三道:report-normalize 兩份都已是正規化格式;quote-check 正確性席 2 句全數錨定(對 r2-snapshot.patch),架構對齊席 clean、沒有引句;refcheck 兩份 missing 0、out_of_range 0。

## 先查世界

- PRIOR-ART:(測試抓不住「呼叫參數範圍」那一支,c1)查 PIT 的 RemoveConditionals 與以分支結果為單位的變異研究(https://pitest.org/quickstart/mutators、https://arxiv.org/pdf/2610.33708)與 Checkstyle 啟用它的成本討論(https://redirect.github.com/checkstyle/checkstyle/issues/6320):做法是每個條件分支各產一個「強制走這邊/那邊」的變異,只對改動範圍跑。採用:這輪不只補席位點名那一支,對判法每一條分支有系統地改壞(27 種),逐條要測試翻紅,存活的寫等價理由或刪掉碰不到的程式。
- PRIOR-ART:(旗標在 diff 之前、旗標只在條件式一邊,c2)查 gitcli(https://git-scm.com/docs/gitcli、https://www.man7.org/linux/man-pages/man7/gitcli.7.html)與 git(1) 概要(https://docs.oracle.com/cd/F16635_01/html/E71065/git-1.html):`git [全域選項] <command> [<args>]`,子命令前只收全域選項;本機 2.39.2 實測 `git --no-ext-diff diff` 回 unknown option(rc 129)。條件式 `"--no-ext-diff" if s else "-p"` 為假時送出 `-p`,實測驅動器會跑。採用:防護旗標只認直接寫在 diff 所在那份清單或那次呼叫位置參數上、排在 diff 之後的;Semgrep 對參數清單也是比對字面元素(r1 已引),包在條件式、展開、運算裡的值它同樣不當成確定會送出。

## 出處清單(修前列)

- 呼叫參數範圍與旗標位置(c1、c2,同一個判法):`_content_diff_unguarded` 的範圍迴圈與 guarded、它的 docstring、測試 docstring、議題〈進度〉第 1、2 點、Systems/guard-kill 的 WHY 行。
- 同一支函式的其他分支(有系統改壞時一起看):not_command 的四條排除、取值方法清單、往外找的停點、敘述邊界、排序、結束標記、`--ext-diff` 蓋掉、bytes。
- 反向案例:帶旗標的包裝器呼叫(`_lens_git(r, "diff", "--no-ext-diff", base)`,要放行)、for 標頭帶旗標(要放行)、真實 scripts/lumos 全文回空。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| c1 | 正確性 C1 | 1b4373d58 的測試檔副本拿掉呼叫範圍分支,`-k t_lumos_content_diffs_all_disable_external_drivers` 照綠(r2-repro.txt);席位給的三個輸入兩版判法都回 1,是原有漏查 | HIT,折入:補「旗標在外層呼叫、diff 在內層呼叫」「同一敘述兩次呼叫只有一次帶旗標」兩條樣本,改壞驗證翻紅 |
| c2 | 正確性 C2 | 1b4373d58 判法對 `run(["git","--no-ext-diff","diff","HEAD"])`、`"--no-ext-diff" if s else "-p"` 都回 0;git 實測前者 unknown option、後者條件為假時驅動器會跑 | HIT,折入:旗標要排在 diff 之後、直接寫在同一份清單或呼叫位置參數上;另補 `*(...)` 展開與「diff 在關鍵字參數的值、旗標在位置參數」(編排者自己找到,1b4373d58 回 0)兩條樣本 |
| (架構對齊) | 架構對齊席 | clean,0 條 | — |

## 修補內容

- 範圍改成「往外找到第一個清單、元組、集合或呼叫」那一個節點(owner);碰到敘述邊界都沒找到就一律算沒防護。原本的「看所在敘述標頭」那段刪掉:要讓它判有防護,旗標得跟 diff 在同一個敘述卻不在同一份清單或呼叫裡,新規則下這種旗標本來就不算,整段碰不到。
- 防護旗標要排在 diff 之後、父節點就是 owner;diff 本身不在 owner 的範圍裡(關鍵字參數的值、方法的接收者)就算沒防護。
- 比較式排除併成一條(往外爬過清單後看是不是比較式),原本單獨判「父節點是比較式」那條跟它等價,刪掉。

## 有系統的改壞(修後最後一版,r2-repro.txt 末段)

- 27 種改壞,26 種翻紅。
- 存活 1 種:「呼叫範圍含關鍵字參數的值」。等價理由:防護旗標要求父節點就是那次呼叫,關鍵字參數的值父節點是 keyword,永遠不算旗標;diff 在關鍵字參數的值裡時找不到它的位置、直接算沒防護;剩下會變的只有關鍵字參數裡的 `--`、`--end-of-options`、`--ext-diff`,但 Python 語法規定位置參數不能寫在關鍵字參數之後(`*` 展開的值不算旗標),它們在原始碼順序上一定排在所有算數的旗標後面,不影響「旗標之前有沒有結束標記」;`--ext-diff` 在關鍵字參數裡會被多算成蓋掉防護,方向是多報、不會漏報。

## 修後驗證

- `python3.14 scripts/test_lumos.py -k t_lumos_content_diffs_all_disable_external_drivers`:新樣本修前 3 條紅(旗標在 diff 之前、條件式、條件展開;另兩條釘呼叫範圍的樣本在現有判法本來就對),修後 87 過 0 紅。
- 真實 scripts/lumos 修後 6.53 秒回 0 處;一份清單 3000 個 diff 修前 6.66 秒、修後 6.82 秒,平方級是 30d1d41a6 就有的寫法(每個 diff 各排序一次所在範圍),這輪沒變,不在範圍內處理。
- 保留案例:r2-behavior-cases.json 的 repair 與 preserve 修後全數照預期;既有形狀樣本與三處真實程式翻紅釘全綠。

## 改到的測試總檔

- scripts/test_lumos.py 有改(判法與形狀樣本),要使用者簽 anchor;本迴圈不代簽。
