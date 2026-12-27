severity: major

我只讀了程式,外加一個 `OSTYPE` 覆寫的小指令與字串出現位置的掃描。沒有建臨時目錄,沒有改 repo,也沒有跑測試。

## F1 陣列寫法沒寫上線點字樣的限制,照「改這一處」加格子旗標,推送與 CI 會靜默不查
severity: major
blocking: 是

引句:「之後加旗標(例如筆記形狀那道要加的格子旗標)改這一處,兩條路一起變。」

1. 輸入:開擋時把 `--slots` 照一般習慣加在陣列尾端,`CHK_NS=(note-shape --staged --repo "$REPO_ROOT" --slots)`。
2. 提交時兩條路都帶到旗標,照擋。
3. 推送與 CI 用 `git log -S "note-shape --staged --slots"` 找掛鉤歷史。這串字不存在,格子規則整段不跑。
4. 只有 doctor 印一句提醒,不擋。
5. S14 的「陣列加一個旗標」只比參數,旗標加在哪裡都會過。
6. 既有的 `t_slots_own_golive` ⑤ 只要求命中不超過一行,零命中也過。
7. 同一限制也適用於 `home check --staged` 與 `note-shape --staged`。陣列寫成逐元素加引號或拆多行,字樣就消失。新裝的消費專案沒有舊歷史可找,上線點回 `None`,舊帳會被當成新違規。
8. 掛鉤現有註解寫「下一行的字樣是上線點標記」。呼叫行改成陣列後,這句指到錯的行。
9. 建議:計劃寫明三串字樣要在陣列定義那一行連續出現,`--slots` 緊接 `--staged`,註解跟著搬到陣列行,註解不得含格子字樣。另加一條測試,用實際的掛鉤原文比對 `_NODEHOME_GOLIVE_MARK`、`_NOTE_SHAPE_GOLIVE_MARK`。掛鉤含 `--slots` 時,也要比對 `_SLOTS_GOLIVE_MARK`。

file: `scripts/lumos:69228` 格子上線點字樣是 `note-shape --staged --slots`
file: `scripts/lumos:69304` 順序寫錯只 append 提醒文字
file: `scripts/hooks/pre-commit:246` 上線點註解寫的是「下一行」
file: `scripts/lumos_tests/test_030_note_wording.py:733` 判準是 `len(hits) <= 1`
file: `docs/lumos-toolchain-knowledge/Projects/筆記格子寫法與過期檢查_計劃.md:108` 記載參數順序固定

## F2 只有指令與參數寫一份,種類、條件、重跑清單仍是兩三份,S14 抓不到漏改
severity: major
blocking: 是

引句:「當有人改了某一道檢查的參數,或只在其中一條路加了一道檢查,測試應翻紅。」

照陣列寫法加第六道,要改陣列、併跑清單(種類、顯示名稱、順序、是否列入的條件)、逐次呼叫(`2>/dev/null`、`|| true`、`-eq 1`、`-n CC_PY` 條件),以及自己沒跑完時的重跑指令列印。S14 只比 `main()` 收到的參數,以下漏改全過:

1. 逐次寫成非 0 就擋,併跑清單寫「只認離開碼 1」。參數相同,S14 綠。離開碼 2 時併跑放行、逐次擋下。併跑是主路,這是靜默放行。
2. 逐次那段有觸發條件(例如某類檔案才跑),併跑清單沒寫條件。固定的測試現場沒踩到條件就看不到差異。
3. 重跑指令列印漏了新那一道。S9 只驗印出來的跑得起來,不驗有沒有印齊。
4. S3 與 S5 列死現有五道,新的一道不在裡面。
5. 建議:每道檢查的種類跟參數寫在同一處,併跑清單與重跑列印由同一份表迴圈產生。S14 加兩個變異:只改一邊的種類、重跑列印少一道。另加一支測試,把每道依序換成離開碼 0、1、2、3 的假檢查,比兩條路。掛鉤裡每個 `CHK_` 陣列都要被這支測試涵蓋到。

file: `scripts/hooks/pre-commit:170` 刪除傳播的擋法寫在呼叫行
file: `scripts/hooks/pre-commit:240` 每支檔有家的 `|| nh_rc=$?` 與下一行 `-eq 1` 寫在呼叫處

## F3 陣列與併跑的位置寫成「找 Python 之後」,照字面做主程式會啟動兩次
severity: minor
blocking: 否

引句:「檢查清單:在找 Python 那段之後,用 bash 陣列把每道檢查的指令與參數各寫一次」

1. 現在「找 Python」的最後一步是 `_lumos_py314`,它會啟動主程式跑 `python-path`。
2. 併跑放在它後面,一次提交啟動兩次,違反 S2。
3. 建議寫明:併跑放在兩段內嵌函式定義之後、`_lumos_py314` 呼叫之前。只有退到逐次時才呼叫它。`CC_PY` 那一行與「漏改夥伴檔這次沒跑」的提醒跟著進逐次分支。

file: `scripts/hooks/pre-commit:159` `_lumos_py314` 的呼叫點

## F4 S14 預期兩份參數逐項相同,但逐次多一次 python-path,也沒寫怎麼強制走逐次
severity: minor
blocking: 否

引句:「兩條路各跑一次,記下每次 `main()` 收到的參數」

1. 逐次那條的紀錄第一筆是 `['python-path']`,併跑沒有這筆。照字面比「逐項相同」會紅。
2. 計劃不做強制逐次的開關,測試要靠 `OSTYPE=msys`。我實測 `/bin/bash` 會沿用環境裡的值,輸出 `msys`。
3. 建議:預期值表寫明用 `OSTYPE=msys` 走逐次,比對時排除 `python-path`。

file: `scripts/hooks/pre-commit:159` 逐次路徑先問 Python 路徑

## F5 「三支都用字樣第一次出現位置認關卡」有一支不是
severity: minor
blocking: 否

引句:「三支用字樣第一次出現的位置認關卡的既有測試」

1. `t_precommit_runs_home_check` 用 `find` 比位置,`t_delguard` 用 `split(...)[1][:40]`。這兩支陣列前移後會紅,計劃說對了。
2. `t_slots_own_golive` 不看位置。它只查含格子字樣的行不超過一行,而且不是註解。掛鉤現在沒有 `--slots`,改陣列不影響它。
3. 照計劃去「改成認陣列與逐次那段」,有把這道守衛改弱的風險。它正是 F1 需要保留的那道。
4. 建議:這支從清單拿掉,改寫成「不必改;格子開擋後命中的那一行就是陣列行」。
5. 其他讀掛鉤原文的測試我逐支看過:`should_exclude` 漂移守衛(test_003、test_041、test_046)、內嵌段一致(test_056、test_001、test_100)、直接跑掛鉤的測試,陣列寫法不會讓它們壞。

file: `scripts/lumos_tests/test_030_note_wording.py:730` 只數含字樣的行
file: `scripts/lumos_tests/test_023_extract_span.py:1737` 依第一次出現位置判
file: `scripts/lumos_tests/test_046_impact_home.py:1752` 依第一次出現位置判

## F6 知識同步清單漏了會過期的接線敘述與一處指令總數
severity: minor
blocking: 否

引句:「[[Systems/delguard]]、[[Systems/筆記內容閘]] 各放一個連結」

1. `cochange-guard` 摘要的 KEY 行講 Gate CC 接線,`delguard` 的 FLOW 行講 Gate DG 掛在掛鉤上直接呼叫。併跑後接線方式變了,只放連結會留下過期敘述。
2. 指令總數除 `ARCHITECTURE.md` 三處,還有 `skills/lumos-project-notes/reference.md` 的「116 個指令的總目錄」。`t_docs_command_count` 會抓這一處,計劃沒列。
3. 建議:兩篇的接線行寫明「併跑時由 `commit-checks` 開子程序跑」,清單補上 `reference.md`。

file: `docs/lumos-toolchain-knowledge/Systems/cochange-guard.md:16` Gate CC 接線敘述
file: `docs/lumos-toolchain-knowledge/Systems/delguard.md:21` Gate DG 流程敘述
file: `skills/lumos-project-notes/reference.md:1362` 寫死 116

## 讀掛鉤原文的地方(查過、不會壞)
1. `_py314_upgrade_pending` 找 `python-path`。共用段不動,字樣還在。
2. 健檢的掛鉤層只看 `core.hooksPath`、檔案存在與可執行。
3. 存量漂移與筆記審的上線點讀的是推送掛鉤,這次不動。
4. 只要陣列定義行保留連續字樣,`git log -S` 仍取最早那個提交。限制見 F1。
5. 簽章清單含掛鉤與測試總檔,〈回退〉有寫重新簽章。
6. 安裝到別的專案:掛鉤與主程式同一輪 `lumos update` 帶過去。新掛鉤配舊主程式時,不認得指令、不寫「開始」,退到逐次。
7. 精簡版有自己的掛鉤 `slim/hooks/pre-commit`,不呼叫這個指令。生成器剝掉那一行後函式不可達,會一起移除。這需要一組新的起訖標記,現有的剝除函式只認版本檢查那一組。

## 實務隱患逐類
1. 效能:併跑的方向正確。唯一的洞是 F3 的多啟動一次。
2. 資源:母程序加一個子程序,沒有新的落地檔。我的鏡頭下無新問題。
3. 回退:整個提交一起還原可行,沒有存到硬碟的狀態。無。
4. 併發:兩個工作區各有自己的母程序,不共用檔。無。
5. 相容與知識同步:見 F1、F2、F6。

## 固定席節點
1. `python直譯器選擇`:併跑時不經 `_lumos_py314` 的「拿到的路徑真的是 3.14」驗證。假的 python 不寫回條會退到逐次,由原驗證擋下,不破壞。版本檢查重跑時描述子會帶過去。
2. `cochange-guard`:只提醒、恆不擋的行為維持。接線敘述過期見 F6。
3. `delguard`:期限與只提醒維持。排除清單漂移守衛不受影響。接線敘述見 F6。
4. `筆記內容閘`:提交時行為維持,推送與 CI 的上線點依賴 F1 的字樣限制。
5. `hook信任邊界`:掛鉤的 PATH 清理不動。母程序不經 `main()` 的 PATH 清理,但它不開外部指令,子程序照走 `main()`,不破壞。
6. `每支檔有家`:只認離開碼 1 與上線點字樣維持,限制同 F1。
7. `vendored測試套件在消費端假紅`:計劃寫了照既有跳過寫法,不破壞。
8. `測試假綠形態`(合約:還原翻紅要配前置斷言):S14 的變異要先斷言複本真的改到、那一道真的被跑到,否則屬同一型假綠。這次設計不破壞合約本身。
9. 只列名的節點(`bound-tests-gate`、`anchor-integrity`、`lumos-cli-lifecycle` 等):推送掛鉤與簽章機制不動,不影響。

最嚴重的兩條是 F1(加格子旗標會讓推送與 CI 靜默不查)與 F2(種類與條件仍是兩份,S14 抓不到);blocking 共 2 條。
