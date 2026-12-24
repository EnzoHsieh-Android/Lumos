severity: major

## F1 新檔會在推送與跑整套時自動執行,卻沒登記進裁判檔清單
severity: major
blocking: 是 — 守衛用到的輔助程式沒有 anchor 盯著,跟既有登記慣例不一致

引句:「新檔 `scripts/push_queue.py`,只用標準函式庫,推送掛鉤與測試執行器共用。」

- 專案的做法是:被守衛程式 import、或會自動跑的輔助檔,一併登記進 `ANCHOR_FILES`。`_hookevent.py` 和 `_hookshared.py` 就是這樣登記的,清單註解把理由寫得很清楚。見 file: `scripts/lumos:46519`、file: `scripts/lumos:46538`。
- `push_queue.py` 會被掛鉤啟動,也會被裁判檔 `test_lumos.py` 使用。改它的內容(例如載入時直接結束程序),就能影響整套測試的結果,而 `anchor verify` 不會出聲。
- 計劃的範圍、回退、隱患三節都沒提這件事。`scripts/` 底下的新檔也不會像 hooks 目錄那樣被自動點名。

## F2 鎖目錄沒走專案的家目錄信任檢查
severity: major
blocking: 是 — 家目錄快取寫入另立第二套較弱的做法,計劃沒寫分歧理由

引句:「資安:只在使用者自己的家目錄建一個鎖檔,不跟著符號連結走,內容去掉控制字元後只拿來印。」

- 既有做法是兩支單一來源:`_mkdir_trusted_under_home` 逐層建、逐層檢查,再加 `_trusted_private_dir`。它們檢查父層是不是捷徑、是不是自己的、別人能不能寫。見 file: `scripts/lumos:93713`、file: `scripts/lumos:93793`。
- 計劃只寫「不跟著符號連結走」,沒有涵蓋父層(`~/.cache` 或 `~/.cache/lumos` 被換成連結、或別人可寫)。`_vault_lock_where` 的註解記過同一個坑:只抄了放哪裡,沒抄那道檢查。
- 測試執行器自己寫 `~/.cache/lumos` 時也是載入 lumos 用既有那支,而且是代碼審點名後改的。見 `_chat_guard_log`,file: `scripts/test_lumos.py:58359`。
- 計劃也沒寫目錄不可信時怎麼辦。依本篇的「照常跑」原則,應該歸進「鎖檔開不了」那一路並印原因。
- 改用核心檔案鎖、不重用 `_excl_lock_try`,這個分歧的理由成立:那支不自動接手死掉的持有者。這條 finding 只針對目錄檢查。

## F3 會被裝進消費專案的執行器,依賴一支不會被裝過去的檔
severity: major
blocking: 是 — 依賴方向跟工具組清單不一致,計劃沒寫缺檔時執行器怎麼辦

引句:「**整套測試接上**:執行器不帶篩選條件跑整套時(切片或單一程序)先排隊,拿到後標記給子程序」

- `scripts/test_lumos.py` 列在 `_VENDORED_TOOLKIT`,會複製到消費專案。見 file: `scripts/lumos:43919`。
- 計劃沒把 `scripts/push_queue.py` 加進那張表,只替掛鉤寫了「沒有那支檔」的處理(範圍 2、S8),執行器那一側(範圍 3、S9)完全沒寫。
- 照字面做,消費專案裡的執行器會找不到這支檔。
- 需要明講二選一:執行器缺檔時不排隊、照跑;或只在工具鏈本體才排,判法跟掛鉤同一條。

## F4 「是不是在雲端」另寫了第二份判法
severity: minor
blocking: 否 — 實際雲端環境兩個變數通常都有,影響小

引句:「`LUMOS_PUSH_QUEUE=held` 表示上層已經拿著鎖,不再排;環境有 `CI` 時不排。」

- `_in_ci()` 的說明寫明「判斷 CI 只有這一份」,判的是 `CI` 或 `GITHUB_ACTIONS` 非空。見 file: `scripts/lumos:225`。
- 計劃只看 `CI`「有」,兩個地方不同:少了 `GITHUB_ACTIONS`;空字串的 `CI=` 在這裡算有、在那支算沒有。
- 獨立腳本不載入 lumos 也可以,但判法要寫成跟它一樣。

## F5 給子程序的內部標記兼當使用者的停用開關
severity: minor
blocking: 否 — 只是命名與用途混在一起,排隊不是檢查,不涉及略過閘

引句:「排隊:設 `LUMOS_PUSH_QUEUE=held` 單次停用;永久停用就還原掛鉤與執行器的呼叫」

- 既有慣例把兩種東西分開:內部子程序標記是 `LUMOS_FANOUT_CHILD` 這類;使用者單次略過是 `LUMOS_SKIP_<名字>=1`,掛鉤的逃生訊息都照這個寫。
- 要停用排隊,現成的 `LUMOS_PUSH_QUEUE_WAIT=0` 是「不等」,語意比冒充「上層拿著鎖」清楚。也可以另立 `LUMOS_SKIP_PUSH_QUEUE=1`。

## 其他三處核過,沒有不一致
- 掛鉤用「有 `skills/lumos-project-notes`,再加目標檔存在」認工具鏈本體,跟現有兩道測試閘同一種寫法。
- 握鎖的小程序在掛鉤中斷時收掉,能接上現有的 `_pp_kill_jobs` 陷阱;另外輪詢掛鉤是否還活著,是為了應付強制結束,理由成立。
- 關鍵字與選測的修改都落在原本三支函式上,沒有另開第二條挑測試的路。

我只讀了程式,沒跑測試、沒推送,也沒建任何暫存目錄,所以沒有東西要清。

總結:最嚴重等級 major;blocking 3 條(F1、F2、F3),另有 2 條 minor。
