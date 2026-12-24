severity: major

## F1 舊清單裡的鍵可讓 `anchor approve` 覆寫 repo 外的任意 .json
severity: major
blocking: 是
依據: ②讀寫與執行越界
引句:「gone |= {k for k in old["anchors"] if k not in present} if old.get("version") == 1 else set()」

`_anchor_vanished` 會讀舊提交裡版本 1 的 `governance/anchor-baseline.json`,把 `anchors` 的鍵原樣當成檔名,沒檢查絕對路徑,也沒檢查 `..`。這些鍵再進 `retired`,由 `_anchor_write_sig` 寫到 `Path(root)/"governance/anchors"/f"{rel}.json"`。鍵是絕對路徑時,前段整個被丟掉。

- **誰**:能讓一份提交進到受害者 repo 歷史的人(PR 作者,或陌生 repo 的作者)。
- **從哪裡**:頂端、第一父提交或分岔點上的版本 1 清單檔;目前頂端是版本 2 指路檔。
- **送什麼**:`{"version":1,"anchors":{"<家目錄絕對路徑>/.claude/settings":"00…00"}}`。用 `../` 的寫法是同一條路。
- **拿到什麼**:受害者照畫面指示跑 `anchor approve` 後,目標 `.json` 被整份換成墓碑內容。換掉 `~/.claude/settings.json` 等於清掉使用者的權限拒絕清單與 hooks。

引導是現成的:`anchor verify` 先擋下,並叫人用 `anchor approve`。

已在臨時 repo 重現,目標是臨時目錄內、repo 外的 `outside/settings.json`:
- `verify` 印出「簽章不見了:/tmp/…/outside/settings」。
- `approve` 印出「✓」。
- 目標檔原本的 `permissions`、`hooks` 消失,變成 `{"file":…,"sha256":null,…}`。
- 該臨時 repo 不是工具鏈 repo,只靠指路檔是版本 2 就進了這條路。

file: `scripts/lumos:47948`
file: `scripts/lumos:48109`
file: `scripts/lumos:48055`

修法:
- 舊清單的鍵一律過既有的 `_repo_ref_token_unsafe`,不合格就擋下並列名。
- `_anchor_write_sig` 寫入前,再確認解析後的路徑仍在 `governance/anchors` 底下。
- 同一個鍵也會原樣印進 `verify` 的訊息(`scripts/lumos:48018`),鍵裡帶換行就能塞任意文字給讀輸出的 AI。同一道檢查要一併擋掉控制字元。

## F2 整個測試分檔刪掉並核可後,小改動閘的裁判檔判斷看不到它
severity: minor
blocking: 否
依據: ③非刻意、一步就能繞過的守衛
引句:「return {k: v for k, v in _anchor_sigs(root)[0].items() if v is not None}」

`_sc_judge` 靠 `_anchor_registered` 認裁判檔。它讀的是工作目錄現況,墓碑被排除,所以「刪分檔加核可」之後,被刪的分檔不在清單裡,也不符合 `scripts/hooks/` 前綴。拆檔前,刪測試就是改 `scripts/test_lumos.py`,一定會被點名。

- **誰**:照常操作的 AI。
- **從哪**:`git rm` 一個分檔,再跑 `anchor approve`。
- **送什麼**:刪掉整檔測試的改動。
- **拿到什麼**:「歷史:碰到裁判檔」這道不再點名。

實測 `_sc_judge`:刪前回「碰到裁判檔:scripts/lumos_tests/test_a.py」,刪掉並核可後回 `[]`。小改動閘的擴散、相對量兩道仍可能擋下,所以列 minor。本段還沒有分檔,下一段搬完就生效。

file: `scripts/lumos:47890`

修法:`_sc_judge` 把 `scripts/lumos_tests/` 前綴當裁判檔,跟 `scripts/hooks/` 同一種寫法。

## 三類逐項
- **①提示注入**:除 F1 附帶的鍵名回顯外,已看,無。載入器與切檔程式的訊息只回顯本 repo 的檔名與函式名。
- **②讀寫與執行越界**:
  - F1。
  - 簽章資料夾的捷徑處理、分檔載入器拒絕捷徑與不認得的檔名、CI 新增的 `$BEFORE` 插值(有引號,值來自平台),已看,無。
  - diff 內沒看到密鑰或信箱。
- **③守衛繞過**:
  - F2。
  - 推送前「簽了沒提交」、淺層複本、`--base` 讀不到、舊版工具改寫指路檔,讀程式沒找到繞法。
  - 「直推多提交又跳過推送前檢查」已寫在計劃的天花板段,不另報。

## 固定席
編排者貼的固定席,下列只就資安面回答。節點筆記本身我沒逐篇打開,判斷依據是 diff 與程式。

- **code-loop守衛main-direct盲區**:`scripts/hooks/pre-push` 的改動只在簽章訊息與「簽了沒提交」那段,沒碰代碼審守衛的分支判斷。
- **anchor-integrity**:有影響,見 F1(核可路徑寫到 repo 外)與 F2(簽章讀者漏掉墓碑檔)。
- **lumos-cli-lifecycle(re-inject 合約)**:diff 沒改 re-inject。`_vendor_toolchain` 只把測試總檔改成寫單檔包。
- **測試執行器**:分檔以 `exec` 載入本 repo 的檔,拒絕捷徑與非法檔名。跑測試本來就執行 repo 程式,沒有新的越界。
- **bound-tests-gate(合約)**:diff 中沒看到改 `code-loop check` 的判定邏輯,沒跑它的綁定測試。
- **guard-kill(兩條合約)**:diff 中沒看到改 rc 優先序或 `--json` 輸出,沒跑綁定測試。
- **lumos-cli-read(search 合約)**:diff 沒碰 search。
- **pitfalls-code-loop**:`_BOOKKEEPING_DIRS` 加了 `governance/anchors/`,提交簽章不讓代碼審留痕失效。舊的清單檔本來就在簿記名單,行為對等。`_DOCS_ONLY_NEVER` 也同步加了。
- **只列名的其餘節點**:超出上限、沒附內容,資安面沒有另外的發現。
- **新增殘留逐條**:編排者端沒算出清單。我在審材裡搜 `residual-ask` 與 `residual-index`,零命中,所以這份 diff 沒有新增殘留列,也就沒有「換編號重問」或「第二代理是否同一人」可核對。帳本新增列只有 anchor、anchor-approve、code-loop、design-loop、spec-gate。

實驗都在 `/tmp/lumos-seat-work/code-拆測試總檔/資安-sonnet/`,做完已照指定的字面指令刪掉。沒改 repo 任何檔,也沒跑測試套件。
