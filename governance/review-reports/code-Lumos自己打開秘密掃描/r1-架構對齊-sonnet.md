severity: minor

## F1 私鑰結尾行的認法現在有兩份

severity: minor
blocking: 否
依據: file: `scripts/lumos:72394`
引句:「tail = b"-----END " + m.group(1) + b"-----" if m else None」

1. 既有寫法:`_ss_pem_extend`(`scripts/lumos:72385` 起)負責三件事:認 BEGIN 行、組出 END 字串、判斷 END 是否就在同一行。
2. 這次做法:串流讀大檔的 `_SsPick.end_line`(`scripts/lumos:72546`–`72553`)把同一段認法重寫了一次,用同一個 `_SS_PEM_BEGIN_RE`,各自組 `tail`。
3. 後果:兩份必須永遠一致。大檔靠 `_SsPick` 決定留哪幾行,之後仍由 `_ss_pem_extend` 決定指紋範圍。只改其中一份(例如放寬結尾行的認法),大檔要的行沒留下,指紋就跟整份讀時不同,同一把金鑰的放行對不上。
4. 對齊做法:抽一支「給一行,回它要等的結尾字串或沒有」的小函式,兩邊都叫它。
5. ⚠ 嚴重度請編排者覆核:串流版沒辦法直接呼叫 `_ss_pem_extend`(它要整份行清單),重複的只有這三行規則,所以我判 minor,不算第二套做法。

## 三問

**1. 分層與依賴方向:對齊。**
- 新模組 `scripts/leak_scan_guard.py` 的放法跟 `scripts/evidence_sparse.py` 相同:放在主程式旁,不匯入主程式,由主程式核對內容指紋後載入。
- 載入器抽成共用的 `_sibling_module`(`scripts/lumos` 的 `_evidence_module` 上方),兩支配套都走它,沒有另寫一份。
- 它不開程序、不叫 git,時間上限由主程式傳 `late` 回呼進去,呼叫方向是單向的。
- 它會自己寫探針檔;相依的 git 與工具呼叫都留在主程式。
- 安裝清單兩處、`pre-commit` 與 `post-commit` 白名單、`ci.yml` 的 3.9 語法守衛都比照 `evidence_sparse.py` 補上了。
- `ci.yml` 新增的掃描步驟沿用共用動作 `./.github/actions/test-tools`,起點與終點沿用 `steps.range` 的輸出,跟同一工作的其他閘相同。

**2. 命名與錯誤處理:對齊。**
- 新函式沿用 `_ss_*` 前綴。
- 模組載不進來(`ValueError`)、探針寫不進去(`OSError`、`TimeoutError`)、探針沒過(`ProbeFailed`),都在主程式轉成既有的 `_SsNotScanned`(`_ss_guard`、`_ss_put_probes`、`_ss_skipped`)。
- `_SS_PUBLIC` 的進出設回,寫法同既有的 `_SS_QUIET`。
- `--ci` 旗標沿用 `doctor --ci`(`scripts/lumos:120352` 附近)的命名。
- `require_tool` 擋下時仍走 `_ss_say_head`、`_ss_say_exits`、`_ss_record` 這一套。

**3. 第二種做法:除 F1 外沒有發現。**
- `_ss_git_stream` 是把 `_ss_touched` 原有的開程序與收尾抽出來共用。
- `_ss_workdir` 是把原本寫在 `_ss_scan` 裡的暫存資料夾段抽出來。
- `_ss_ask_mains` 是專案裡唯一的 `ls-remote`。它沒走 `_lens_git`,改走既有的 `_ss_spawn_wait`,這條路逾時會收掉整個程序群組,不算另一套包裝。
- `_ss_read_big` 多了一段 `cat-file --batch` 的回應解析。既有的 `_nodehome_cat_blobs`(`scripts/lumos:67135` 起)是整份收進記憶體,做不到一段一段讀,所以不列為發現。
- `_event_id` 把原本散在各處的手組編號收成一支。`scripts/lumos:86940` 的 `DFIX-` 仍手組,但它寫在 `id` 欄,不在這支自述的 `token` 欄範圍,也不列。
- `leak_scan_guard.ID_PREFIXES` 與 `_EVENT_ID_PREFIXES` 兩張表是刻意分開的,註解寫明有測試比對;這次我沒有去開那支測試。

不對齊共 1 條,其中 major 0 條。

我只做了讀碼對照,沒有跑任何測試。派工提到的派審鏡頭鎖檔,我查時已經不存在,沒有動它。自己那層臨時目錄的刪除指令已照字面跑過。

模型識別:claude-sonnet-5-6
