severity: minor

結論:沒有找到現在就會漏認分檔的程式路徑。三條都是總盤點測試本身的缺口,之後新寫的程式可能在它眼前漏過去。重現方式是用 `git show` 取出 HEAD 上測試自己的掃描函式與例外表,對改過的主程式原文跑(只在記憶體裡改,沒動 repo,也沒跑任何測試)。對照組是照現有寫法新增一支函式,會紅。

## F1 掃描樣式認不得主程式自己在用的 `.get("about", …)` 寫法
severity: minor
blocking: 否
依據: repro: 在主程式原文尾端各加一支拿改到的檔比筆記的函式,跑 `_suite_lookup_scan` 再扣掉例外表;`.get("about", [])`、`.get("own", set())`、`.get("about_code", [])`、`fields["about_code"]`、先把鍵名放進變數再 `.get(k)`,五種的待處理清單都是空的;`.get("about_code")` 會紅。
引句:「_SUITE_LOOKUP_RE = (r"about_code[\"']\)|\[[\"']about[\"']\]|\[[\"']own[\"']\]|pitfall_when[\"']\)|\bhomes_[tb]\b"」

- **現有例子**:`scripts/lumos` 的 `_nodehome_render_build` 寫的是 `note.get("about") or []`,整支沒進盤點清單。它只算數量,所以現在沒出事。`_nodehome_staged_route_tests` 與 `_nodehome_evaluate` 裡也有同樣寫法,只是靠同函式的別行才被掃到。
- **性質**:測試說明寫了「用別的寫法繞過看不到」。但 `.get("about", …)` 不是刻意繞過,是這支程式的日常寫法。
- **業界對照**:ArchUnit 這類架構測試分析的是編譯後的相依關係,不比原文字面([使用手冊](https://www.archunit.org/userguide/html/000_Index.html))。
- **建議**:改用語法樹認字串常數。函式裡出現 `"about_code"`、`"about"`、`"own"`、`"pitfall_when"` 任一常數就列入,再用例外表消掉誤列。

## F2 例外以整支函式名放行,例外函式裡新增的比對不會紅
severity: minor
blocking: 否
依據: repro: 在記憶體裡於 `run_doctor` 尾端加一行 `set(changed) & set(as_list(n.fields.get("about_code")))`,掃描後扣掉例外表,結果是空的。
引句:「"只讀筆記自己的欄位,不拿改到的檔去比": (」

- **影響範圍**:例外表的 `run_doctor` 有 2374 行,理由只對它目前那 1 行命中成立。`cmd_home_check`、`_nodehome_ledger` 等也是同樣的整支放行。
- **業界對照**:ArchUnit 的凍結清單記的是每一筆違規,同一個類別多出新的違規照樣失敗。它後來還修過「同一筆違規次數變多卻不紅」的問題([Flink 架構測試說明](https://apache.googlesource.com/flink/+/refs/heads/master/flink-architecture-tests/)、[ArchUnit 版本紀錄](https://newreleases.io/project/github/TNG/ArchUnit/release/v0.23.0))。清單用行號比對則太脆,插一行就錯位([ArchUnit PR 181](https://github-redirect.dependabot.com/TNG/ArchUnit/pull/181))。
- **建議**:例外表對每個名字記「命中次數」,次數變了就紅,要求重看理由。這樣不用綁行號。

## F3 一行註解,或同函式裡任一處用過對應,就算整支有走對應
severity: minor
blocking: 否
依據: repro: 新增函式內容為一行 `# TODO: _suite_home_keys(f)`,加一行沒走對應的 `about_code` 比對,待處理清單是空的;拿掉註解那行就會紅。
引句:「out[n.name] = bool(_re.search(_SUITE_LOOKUP_USES, body))」

- **原因**:掃描只去掉說明字串,`#` 註解仍在比對範圍內。
- **現況**:13 支判成「有走對應」的函式,我逐支檢查,都有真的程式行在用,沒有只靠註解的。這是之後才會踩到的缺口。
- **已揭露的部分**:「只用在一半地方」測試說明已寫明,靠各自的行為測試守。註解這一項沒寫到。
- **建議**:改認語法樹裡的呼叫節點與名字節點,註解自然不算。可以和 F1 一起改,探針再加一個「只有註解提到」的案例。

## 查到但不適用或已有對應的
- **過期例外、規則比不到東西而假綠**:ArchUnit 0.23.0 起,規則比到空集合預設就失敗([版本紀錄](https://newreleases.io/project/github/TNG/ArchUnit/release/v0.23.0))。我們已有等效做法:例外名字沒被掃到就紅,所以樣式整個失效時不會安靜通過,另有探針案例驗掃描器本身。
- **拆檔或搬檔後,按路徑指定的負責人靜默失效**:GitLab 有同類提案,要在 CI 檢查搬走的路徑還有沒有人認([issue 371980](https://gitlab.com/gitlab-org/gitlab/-/issues/371980))。這個 repo 沒有 CODEOWNERS。`pre-commit`、`post-commit` 裡寫死 `scripts/test_lumos.py` 的白名單只在消費專案豁免用,本源 repo 不豁免,分檔不受影響。
- **筆記裡指向入口路徑的撤除條件**(`when-symbol:`、`when-test:`、`when-gone:`):符號搬進分檔理論上會誤判。我用 `git grep` 在 `docs` 找不到任何一條指向 `scripts/test_lumos.py`,現在沒有受影響的。
- **挑測試跟著漏**:改到分檔會連入口的檔名一起給,修補裡已處理。
- **內文路徑比對**(反查筆記、確認過的家):這類不在盤點範圍,但 `_impact_reverse_lookup` 與 `_impact_confirmed_homes` 已走分檔對應。「別人的檔」那條只看需要有家的程式檔,測試檔本來就排除。
- **禁用介面類檢查規則**(ruff 的 [banned-api](https://docs.astral.sh/ruff/rules/banned-api)):管的是匯入與屬性名稱,套不到「字典欄位比對」這種情況。這個 repo 也不引新依賴。

網路資料我只看了搜尋摘要,沒有逐頁打開原文。自己的臨時目錄已刪,repo 沒有改動。
