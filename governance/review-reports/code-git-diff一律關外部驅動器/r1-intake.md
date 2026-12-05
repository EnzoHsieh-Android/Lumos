# r1 收貨紀錄(code-git-diff一律關外部驅動器)

## 派工與收貨

- 2026-12-05 派兩席(正確性-sonnet、架構對齊-sonnet),分級 standard(`pitfalls --diff 51b8c7b11..HEAD`),材料依 r1-dispatch.json;凍結快照 r1-snapshot.patch(1134 行,sha256 0c57972123d3a1e1f72cc943c069288052c7665f59bc7d1622377b71fb525a2c)。
- 派審前機械查:`lint-new --diff` rc0 狀態 clean;表態樣板為空(沒有棧別檢核題)。
- 兩席都交回後才一次寫進卷證;報告從子代理逐字稿取出原樣存檔。`git -C <工作樹> reflog -5` 與派工前相同(頂端仍是 30d1d41a6 的 amend),工作樹只多了本卷證目錄。兩席各自刪了自己的臨時目錄。
- 收貨三道:report-normalize 兩份都已是正規化格式;quote-check 正確性席 4 句全數錨定,架構對齊席是 clean、沒有引句;refcheck 兩份 missing 0、out_of_range 0;seat-check 只有「沒提到快照檔名」的觀測。
- 圖譜鏡頭:正確性席逐條回答了固定席(判不影響並寫了理由);沒有殘留徽章段;角色卡沒附(判不出前後端)。

## 先查世界

- PRIOR-ART:(判法範圍與排除,c1、c3)查 Semgrep 對 subprocess 參數清單的規則寫法(https://registry.semgrep.dev/rule/python.django.security.injection.command.subprocess-injection.subprocess-injection、https://semgrep.dev/docs/cheat-sheets/python-command-injection):它們以語法樹的「整份參數清單」為單位比對(pattern-not 一份字面清單、pattern-not-inside 指定給變數),不靠函式名字表,也不把同一個呼叫裡別份清單的內容算進來。採用:範圍改成最內層那份清單(碰到清單就停),跟 Semgrep 以清單為單位同形狀;不採:用函式名字表分辨 add_parser、print 這類非 git 呼叫——那是字面判讀連輪被打穿的形狀,改寫進議題的「刻意多抓」。
- PRIOR-ART:(旗標順序與結束標記,c2)查 git 的 gitcli 文件(https://git-scm.com/docs/gitcli、https://www.man7.org/linux/man-pages/man7/gitcli.7.html):選項在前、參數在後;`--` 分修訂與路徑,`--end-of-options` 專門用來結束選項。本機 git 2.39.2 實測 `--no-ext-diff` 放在 `--end-of-options` 之後回 fatal(rc 128,驅動器沒跑)。採用:`--end-of-options` 跟 `--` 同列為「旗標要在它之前」的結束標記;順序照原始碼位置排、巢狀呼叫照位置算,補樣本釘住排序。
- 補充來源:git 郵件串 2012 年 `--no-ext-diff` 在檔案型別改變時仍跑外部驅動器的修補(https://lore.kernel.org/all/20120718070626.GA20938@sigill.intra.peff.net/T/),說明旗標本身的語意在新版 git 已涵蓋型別改變,不影響這次判法。

## 出處清單(修前列)

- 判法範圍與排除(c1、c3):`_content_diff_unguarded` 的 not_command 與範圍迴圈、它的 docstring、`t_lumos_content_diffs_all_disable_external_drivers` 的 docstring、議題〈進度〉第 1 點與〈刻意少抓〉、Systems/guard-kill 的 WHY 行。反向案例:成員測試右邊的清單(要放行)、一般呼叫的位置參數(要抓,刻意多報)、同一呼叫兩份清單只有一份帶旗標(要抓)、旗標在清單外的另一個位置參數(要抓)。
- 旗標順序與結束標記(c2):`guarded` 的結束標記判斷與排序、`_content_diff_unguarded` docstring、測試 docstring、議題〈進度〉第 2 點、Systems/guard-kill 的 WHY 行。反向案例:旗標在 `--end-of-options` 之前(要放行)、巢狀呼叫裡的 `--ext-diff` 在旗標前(要放行)。
- 同族舊說法(編排者自己掃到,兩席都沒報;歸入 c1 那組一起修):舊判法的「字典鍵 diff 被當成 git 呼叫」PITFALL 除了 diff 裡作廢的兩篇,還有 Systems/規格閘(2026-12-01 PR #245)與 Systems/android-e2e-acceptance(2026-10-25)兩行仍是有效狀態;`scripts/lumos` 的 `_situation_rule_check` docstring 還寫「鍵不叫 diff:……把含字串 diff 的行當取差異內容的呼叫」;Systems/hook信任邊界〈現在的做法〉還寫「只取檔名/統計的呼叫……不強制它們帶那兩個旗標」。議題〈症狀〉只列四次,漏了這兩次。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| c1 | 正確性 C1 | 修前 `if sub in ("diff", "show")` 回 1 處(見 r1-repro.txt);議題寫明比較式不算,這是原病的同一型 | HIT,折入:成員測試右邊的清單(清單再包幾層都算)不算組指令;一般呼叫的位置參數照樣算,寫進議題「刻意多抓」並補樣本釘住;同族舊說法四處一起改 |
| c2 | 正確性 C2 | 修前 `run(["git","diff","--end-of-options","--no-ext-diff"])` 回 0 處,git 實測這樣寫整條指令被拒;拿掉排序時巢狀 `g("--")` 那條由 1 變 0(席位實測,編排者修後的改壞驗證同樣翻紅) | HIT,折入:`--end-of-options` 列為結束標記;補兩條巢狀樣本釘排序 |
| c3 | 正確性 C3 | 修前 `runall(["git","diff","HEAD"], ["git","diff","--no-ext-diff"])` 與 `run(["git","diff"], "--no-ext-diff")` 都回 0 處 | HIT,折入:範圍改成最內層那份清單 |
| (架構對齊) | 架構對齊席 | clean,0 條 | — |

## 修後驗證

- `python3.14 scripts/test_lumos.py -k t_lumos_content_diffs_all_disable_external_drivers`:修前補樣本 5 條紅(成員測試兩條、--end-of-options、兩份清單、清單外參數),修後 80 過 0 紅。
- 改壞驗證(r1-repro.txt 末段,在測試檔副本上跑):拿掉成員測試往外爬、拿掉 `--end-of-options`、拿掉 `--`、範圍改回先找呼叫、拿掉排序、範圍只認 List,六種各自翻紅。原本 `a is not p` 那個條件是等價寫法(p 本身是比較式時前一條已回),刪掉不留。
- 真實 `scripts/lumos` 修前修後都回 0 處、耗時都約 6.6 秒;80 層巢狀清單加 2 萬行呼叫 0.66 秒。
- 保留案例:修前已有的 63 條形狀樣本與三處真實程式翻紅釘全數仍綠(修前版本在 30d1d41a6 同一條指令也是全綠)。

## 改到的測試總檔

- scripts/test_lumos.py 有改(形狀樣本與判法),要使用者簽 anchor;本迴圈不代簽。
