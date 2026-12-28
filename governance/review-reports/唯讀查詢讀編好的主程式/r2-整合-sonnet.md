severity: major

F1
severity: major
blocking: 是
引句:「版本低於 3.14、`PYTHON` 那支還在、而且這次還沒換過:用它重跑自己。換過的記號用主程式現有的 `LUMOS_REEXEC_PYTHON`」
- **輸入**:`python3` 是舊版,使用者設了 `LUMOS_PYTHON`。
- **走到哪**:入口直接換成安裝時記下的 `PYTHON`。主程式看到自己已是 3.14,`_py_floor_gate` 就不再讀 `LUMOS_PYTHON`。
- **壞在哪**:現行約定是「`LUMOS_PYTHON` 有設就只認它,不合格就停,不該默默換成別支」,這個約定對所有指令失效,包括不在查詢清單上、會寫檔或放行的指令。
- **同一處的第二個後果**:記下的那支只用 `os.access` 檢查。它若壞掉但仍可執行,整個 `lumos` 不能用;現行的檢查會逐個實跑候選,再挑下一支。
- **漏掉的驗收**:S15 和預期值表都沒有考 `LUMOS_PYTHON`。
- file: `scripts/lumos:204-212`(`_py_resolve`)、`scripts/lumos:248-253`(版本夠就直接返回)
- **重現**(用作者的第二版原型,`/usr/bin/python3` 是 3.9.6,`LUMOS_PYTHON=/nonexistent/python3`,跑 `--version`):
  - 直接跑原檔:印「擋下:需要 Python 3.14 以上……不存在或沒有這個指令:LUMOS_PYTHON=/nonexistent/python3」,rc=2。
  - 走入口:正常印出 `lumos v1.5`,rc=0。

F2
severity: major
blocking: 是
引句:「找到的檔第二行剛好是那行標記時,改拿 `MAIN` 寫的原檔,用同一套擁有者與權限檢查再驗一次,回傳原檔。」
- **壞在哪**:既有測試 `t_impact_hook_find_lumos_real` 要求掛鉤的回傳值 `resolve()` 後等於 `shutil.which("lumos")` 的 `resolve()`。新行為下前者是主目錄的原檔,後者是 `entry.py`,斷言必紅。
- **什麼時候紅**:測試執行器只換 `HOME`,不換 `PATH`。所以任何跑過新版 `lumos install` 的機器上,這支測試都紅;沒裝 `lumos` 的線上機器看不到。
- **結果**:合併、安裝之後,本機推送前的測試子集才開始擋。設計的範圍、條款和要改的清單都沒提到這支。
- file: `scripts/lumos_tests/test_019_impact_hook.py:1639-1644`
- file: `scripts/test_lumos.py:681`(只設 `HOME`)
- **重現**:臨時目錄裡做「捷徑指到入口檔」放進 `PATH`,比對兩個 `resolve()`,輸出 `which … -> entry.py ; MAIN resolve ==? False`。掛鉤端回傳原檔是照設計文字推定,原型沒有改掛鉤。

F3
severity: minor
blocking: 否
引句:「雲端用 scripts/cloud_run.py 的 --diff 送一支不進分支的臨時測試去跑它,數字只對這條門檻,不代替線上檢查」
- **壞在哪**:`cloud_run` 只在測試失敗時把輸出帶回來。通過的臨時測試印的秒數會被丟掉,照字面做拿不到雲端數字,只能自己想到讓它故意紅。
- **另一個卡點**:量測腳本放在審查卷證資料夾,目前不存在。沒進版本控制的檔還要另外加 `--include` 才會送出去,設計沒寫。
- file: `scripts/cloud_run.py:365`(`"tail": _tail(...) if p.returncode else ""`)

F4
severity: minor
blocking: 否
引句:「沒有就建,權限 0700。參數或目前目錄裡有 `review-reports` 時也回「不能」(理由見〈查詢清單〉)。」
- **壞在哪**:這個判斷寫在啟動檔第 3 步,接在「建快取資料夾」之後。S2 和預期值表卻要求這兩種輸入下「快取資料夾沒有被建立」。照步驟順序實作,S2 會紅。
- **改法方向**:原型是放在第 1 步的清單判斷裡,文字應跟著挪過去。

F5
severity: minor
blocking: 否
引句:「只還原主目錄、沒重跑安裝也不會壞:入口找不到啟動檔就跑原檔。」
- **情境**:主目錄切回舊版或照回退 3 還原後,跑 `lumos spec-freeze`。
- **壞在哪**:舊的 `_spec_freeze_hook_lumos` 載入舊掛鉤,舊 `_trusted_lumos` 回 `~/.local/bin/lumos`,`resolve()` 得到 `entry.py`,跟 `__file__`(原檔)不同。每次都印假警告「這支 lumos 不是掛鉤會叫的那支……那支若是舊版……」。
- **影響**:只是多一句警告,不擋。
- file: `scripts/lumos:101890-101893`

F6
severity: minor
blocking: 否
引句:「第三、四行是 `MAIN = <原檔的絕對路徑>` 與 `PYTHON = <安裝當時的 Python 3.14 路徑>`,後面是固定內容。」
- **缺什麼**:沒說「固定內容」的範本放在哪支檔,是 `scripts/lumos` 裡的字串還是另一支檔。這決定它受不受簽章清單保護、測試從哪裡拿同一份。每次打 `lumos` 都會執行它,實作者得自己猜。
- **連帶缺口**:〈實務隱患〉要求入口讓舊版 Python 也讀得懂,但沒有任何條款用舊語法去解析它。S15 只是「假裝成 3.13」,抓不到新語法。

F7
severity: minor
blocking: 否
引句:「`Systems/測試共用主程式` 與 `shared_build.py` 開頭的「只給工具鏈本體用」改成也給查詢用。」
- **漏改**:該節點的 `responsibility` 寫「負責測試執行時怎麼共用……也不加速提交、推送直接跑的主程式」,接了查詢之後不再成立。
- **守衛沒跟上**:`t_shared_build_only_inside_run` 的說明寫「共用只活在一輪測試裡」。它只掃掛鉤、流程檔和主程式,不掃 `query_launch.py`,所以照樣綠,但寫的意思已經不對。
- file: `docs/lumos-toolchain-knowledge/Systems/測試共用主程式.md`(frontmatter)
- file: `scripts/lumos_tests/test_shared_build.py:477-489`

其他查過的項目:
- **固定席**:
  - `lumos-cli-lifecycle` 的合約(重灌只覆蓋哨兵之間):設計不碰紀律區塊注入,不受影響。
  - `hook信任邊界`:掛鉤仍不執行當前資料夾的檔,原檔再驗一次;六份逐字複本要一起改,既有守衛會盯。
  - `測試共用主程式`:只抽函式,不改它的攔截路徑;既有測試把主程式裡的 `shared_build` 次數釘為 1,設計加的簽章清單那行是 `query_launch.py`,不影響。
- **其他呼叫端**:`install.sh`、`get.sh`、`bootstrap` 只呼叫 `install --force`。情境探針照舊走全域 `lumos`。`mods` 裡沒看到叫 `lumos` 的執行呼叫。六支掛鉤叫的子指令(`impact`、`enforcement`、`dispatch-lens`、`lint-new`、`deploy-verify`)都不在查詢清單。
- **沒做**:沒跑 `scripts/test_lumos.py`,也沒跑作者的 49 個考題。我自己建的臨時目錄已刪,repo 沒有改動。

最嚴重是 major;blocking 2 條(F1 `LUMOS_PYTHON` 約定失效、F2 既有掛鉤測試在裝過新版的機器上必紅)。
