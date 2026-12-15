severity: minor

我沒找到會改壞 choice-kill 或 situation-rule 回傳碼的洞,只有三條 minor。沒有 major 或 blocker,所以不需要重現。我沒有跑測試;能複查的地方,我是把 diff 對照真代碼讀,再用指令實跑一次。

## F1. 沒寫 `have` 的 Maestro 被標成「不用裝」
severity: minor
blocking: 否
引句:「solves: WebView、跨畫面流程、系統畫面這些 JVM 測試碰不到的地方;lumos 已能用 [test:<平台>:<flow>] 綁 flow」
file: `scripts/templates/test-tools.md:39`

建議表的規則是「不寫 `have` 就是不用裝的做法」。Maestro 的 `cost` 明寫要裝置或模擬器、要先建好並安裝 APK,另外也要裝 Maestro CLI,但它沒有 `have`。

我在臨時 git repo 跑了 `lumos test-tools --stack kotlin --situation ui`。輸出是 `▸ Maestro(...) [不用裝;查證時最新 CLI 2.14.0]`,同一行又寫「CLI 2.14.0」,自相矛盾。讀的人會被誤導成不用準備任何東西。

「不用裝」靠的是 `have` 欄位是否為空。建議表應該把 Maestro 這種需要工具安裝的項目,和真正不用裝的做法(手寫假實作、自訂 handler)分開標示。現有的 `have` 空值同時代表兩件事。

## F2. 逐檔開 git 程序,又另寫了第三套 `cat-file --batch` 解析
severity: minor
blocking: 否
引句:「texts[rel] = _test_tools_blob(rr, rel)」
file: `scripts/lumos:75851`
file: `scripts/lumos:75762`
file: `scripts/lumos:57081`

`_test_tools_blobs` 的說明寫「一次 git cat-file --batch 讀完(兩百支建置檔逐支開程序要幾十秒)」。但 `_test_tools_hits` 對每一支不同的存活檔各呼叫一次 `_test_tools_blob`,等於各開一個 git 程序。choice-kill 範圍有 N 支存活檔,就開 N 個程序,正是那段註解要避免的做法。

另外,`_nodehome_cat_blobs_capped` 已經存在:一次批次讀取、先問大小、超過上限的不讀進記憶體。新函式 `_test_tools_blobs` 重寫了一份解析。`scripts/lumos:39361` 的註解也點過「第三輪另寫了一套 cat-file --batch 解析」是被審查席抓過的問題。

新碼宣稱「只讀前 512 KiB」,但 `cat-file --batch` 會把整個 blob 吐進 `r.stdout`,截斷只發生在解析時。一支很大的生成檔(例如巨大的 `.cs`)仍會整份進記憶體,只靠 30 秒逾時兜底。

建議:`_test_tools_hits` 一次收齊所有檔名,呼叫一次批次讀取。大小上限改用 `_nodehome_cat_blobs_capped`,或至少先用 `_nodehome_cat_sizes` 問大小。

## F3. `not r0.get("weak")` 沒有測試守住
severity: minor
blocking: 否
引句:「if env is not None and r0 and r0.get("verdict") in _TEST_TOOLS_STUCK and not r0.get("weak"):」
file: `scripts/lumos:90021`
file: `scripts/test_lumos.py:204559`

`t_test_tools_situation_rule_hint` 的「弱證據」那一列,判定是 `killed`。`killed` 不在 `_TEST_TOOLS_STUCK` 裡,所以不管有沒有 `not r0.get("weak")`,那列都不會印建議。把這個子句整段拿掉,測試仍然全綠。

測試要補一列「判定是 survived 且帶 `weak: True`」。補了之後,這個守衛才有測試會翻紅。若實務上不會出現這種組合,守衛就是死碼,應該刪掉。

## 逐項判定

**pitfalls manifest(1 條):`scripts/lumos:75751` 檔案 handle**
判定是誤報。這一行在 `_test_tools_load`,實際寫法是 `with open(p, "rb") as fh:`,離開區塊就確定 close,錯誤路徑也一樣。

**choice-kill 平行主程序拿掉 `if keep:`**
- `keep` 為空集合時,`xs` 為空。清單本體(`_choice_kill_survivor_rows`)不呼叫,所以既有輸出不多也不少一行。
- 新增的只有「讀帳、算存活」的成本,以及帶 `tools=True` 時多印的建議。
- 這些前置呼叫(`_gov_vc_gate_events`、`_lint_waivers_load`、`_choice_layer_survivors`)在主程序 `keep` 非空時本來就會跑,沒有新的例外種類。
- 主程序的 `_choice_kill_survivor_list` 呼叫沒有 try 包住,和改動前相同。

**子程序**
`tools=shard is None` 讓子程序不印,測試 `t_test_tools_choice_kill_parallel` 的「標題恰好一次、不帶前綴」守住這點。

**既有測試夾具**
`_ck_hits`、`_ck_repo`、`_ckc_repo` 新增的 `imports=""` 是尾端預設參數。`_choice_wrap` 的預設內文沒有 `@Composable`、`ViewModel(` 之類的字樣,既有呼叫者不受影響。

**situation-rule 拒絕路徑**
- 建議只在 `return None, 2` 之前印,而且包在 `_test_tools_hint_print`(吞掉 `Exception`)和 `_situation_rule_tools_hint`(吞掉找專案根的例外)裡,回傳碼不變。
- `env is not None` 其實永遠為真,因為前面已經用 `env` 呼叫過 `cmd_guard_kill`,但無害。

**`_test_tools_blobs` 遇到 repo 外路徑**
我實驗過 `HEAD:../../x` 會讓 `cat-file --batch` 以 128 結束。這會讓整批回 None,同批的其他檔也讀不到。現有呼叫端的路徑都來自 `ls-tree` 或單檔呼叫,所以沒有實際影響。

**建置檔讀取失敗時的方向**
`ls-tree` 逾時、`cat-file` 失敗,或建置檔超過 200 支被截掉,都會讓 `has()` 回 False。結果是照樣印「專案還沒有」的建議,對已經裝了工具的專案是多餘提示。這屬於計劃〈實務隱患〉已承認的上限,只印不擋,不另列為 finding。

**圖譜鏡頭**
派工詞沒有附固定席筆記節點,也沒有「這次新增的殘留」段,所以沒有逐條必答的筆記。我只比對了這包 diff 的行為,沒有看到破壞既有合約的地方。

**鎖檔**
我沒有碰 `669b017f…json.warming`,照派工詞只做審查。

臨時目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/通才-sonnet` 已刪。
