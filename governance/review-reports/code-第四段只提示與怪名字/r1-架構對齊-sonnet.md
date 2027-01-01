severity: major

**問 1 分層與依賴方向:對齊。**
- `_path_show` 和 `_OddNamesOut` 放在同一支大檔裡,緊鄰同類的 `_risk_paths_show`(`scripts/lumos:96153`),底層呼叫既有的 `_kill_esc`(`scripts/lumos:36298`),沒有跨層直呼。
- 收工掛鉤沿用 `_hookshared.py` 的 `_safe_path`,跟同檔其他訊息一樣(`scripts/hooks/claude/check-graph-sync.py:1031`)。
- 換掉 `sys.stdout` 這種做法有先例:`_ChoiceShardSafeOut`(`scripts/lumos:121398`)同樣是包一層代理加 `__getattr__`,`contextlib.redirect_stdout` 在檔內也常用。
- `_dc_last_full` 多略過一種紀錄,仍在原函式裡處理。

**問 2 命名與錯誤處理:大致對齊。**
- `_root_name_stop` 回傳布林、印「擋下:…」到 stderr、呼叫端 `return 2`,跟 `_refuse_if_probe`(`scripts/lumos:46444`)同一套。
- `_slug_of_vault` 回 `None`,沿用既有的 `_VAULT_SLUG_UNKNOWN` 訊息。
- 一處跟既有函式寫明的用法不合,見 A2。

**問 3 第二種做法:不對齊。**
- 「哪些文字系統可以保留連接字元」專案裡已有一份表,這次另寫了一份,見 A1。
- 輸出層整層替換跟 `_path_show` 自己寫的逐處包並存,見 A3。

### A1 `_path_show` 自己寫了一套連接字元的文字系統範圍
severity: major
blocking: 是
引句:「parts = re.split("(?<=[\u0600-\u0dff])([\u200c\u200d])(?=[\u0600-\u0dff])", str(p))」
依據: file: `scripts/lumos:15725`

既有做法是 `_pq_in_join_control_script`,配表 `_PQ_JOIN_CONTROL_SCRIPT_RANGES`(`scripts/lumos:15677`)。它還要求字元類別是 Letter 或 Mark。

新寫的 `[\u0600-\u0dff]` 跟它兩頭都對不上:
- **漏收**:藏文、緬甸文、高棉文、蒙古文、阿拉伯文的擴充與呈現形式區段。
- **多收**:區段內的數字和標點。

我實跑過:高棉字母之間的 U+200C,`_pq_in_join_control_script` 判合法,`_path_show` 卻換成代碼。`_slug_of_vault` 因此也會拒收這種名字。之後接手的人要在兩份「哪些文字需要連接字元」之間猜哪份才算數。

### A2 名字的出口帶了 `emoji_ok=True`,跟 `_kill_esc` 寫明的用法相反
severity: minor
blocking: 否
引句:「return "".join(x if i % 2 else _kill_esc(x, hidden=True, wide=True, emoji_ok=True) for i, x in enumerate(parts))」
依據: file: `scripts/lumos:36298`

`_kill_esc` 的說明寫「`emoji_ok=True`(只給 `_lens_visible`)」以及「名字出口不帶(名字不准放行)」。`_lens_visible`(`scripts/lumos:36280`)的說明也寫「名字出口不放行」。

`_path_show` 是名字出口,卻帶了這個參數,那兩處說明沒有跟著改。放行是刻意的(正常名字要照原樣印),但既有說明現在是錯的,該補上這個例外。

### A3 ⚠ 同一件事有逐處包和整層替換兩種寫法(交編排者)
severity: minor
blocking: 否
引句:「"""體檢用:後面幾百處都會印筆記名,有怪字的先列出來叫人改名,其餘在輸出這一層統一換掉,不用每處各包一次。照常跑完、不因此擋下。"""」
依據: file: `scripts/lumos:59645`

既有的鄰居做法是印出那一刻逐處消毒(`_fr_out`、`_fr_err`)。本次 `_path_show` 的說明也寫「只能在印的每一處各自包」,同一批改動裡的 `_odd_names_shown` 卻改在輸出層替換。

我判 minor 而不是 major,理由有三:
- 範圍只限 `doctor`。
- 取捨在筆記裡有寫明。
- 「統一在出口做」在 `_lens_visible` 已有先例,不過那是處理字串,不是換掉 `sys.stdout`。

建議把 `_path_show` 說明裡的「只能」改寫,點名體檢是例外,接手的人才知道新的印出點該走哪條。

不對齊共 3 條,其中 major 1 條。

這次沒有跑測試,只另外載入 `scripts/lumos` 呼叫了兩支判斷函式。我沒有在 `/tmp/lumos-seat-work/` 下建任何目錄或檔案,所以沒有需要清的東西。
