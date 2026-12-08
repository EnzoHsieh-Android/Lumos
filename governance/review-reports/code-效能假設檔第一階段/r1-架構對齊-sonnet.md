severity: minor

整份最高等級是 minor。結構跟 macrobench 一致:不需要圖譜、`_say_block` 單一出口、`_out_clean` 清名字、HELP_WHEN 與 main 分派的登記方式都對得上。不對齊的 6 條都是 minor。

## 問 1:分層與依賴方向
大致對齊,有一處位置不一致。
- 新碼沒有碰別的功能的內部函式。擋下用 `_say_block`(`scripts/lumos:22865`),清外來文字用 `_out_clean`(`scripts/lumos:22858`),這跟 macrobench 一樣。`_out_clean` 的註解已改成把 perf-assume 列為共用者。
- 呼叫 `_secinv_json_loads` 和 `_SecinvDupKey` 有先例:`_secev_loads` 在 `scripts/lumos:9102` 已經跨功能呼叫它,所以這點不算跨層直呼。
- 登記方式對得上。`main` 裡 `if args.cmd == "perf-assume": return _perf_assume_dispatch(args)` 跟 `scripts/lumos:94585` 附近 macrobench、android-e2e 的寫法同形。HELP_WHEN 的父子鍵格式也跟 `android-e2e select` 那幾筆一致。
- 測試命名 `t_perf_assume_*` 與 `_pa_run` 對照 `t_macrobench_*` 與 `_mb_run`(`scripts/test_lumos.py:18258`),一致。
- 不對齊:見 F5(位置)。

## 問 2:命名與錯誤處理
結構對,出口與形狀有幾處不同。
- 讀設定檔失敗、參數錯一律走 `_say_block` 並回 2,跟 `_macrobench_mode`(`scripts/lumos:50988`)和 `_compose_metrics_mode`(`scripts/lumos:49880`)一致。
- 不對齊:`check` 的「格式錯」改走標準輸出,見 F6。
- 不對齊:`--json` 的外殼形狀不同,見 F6。
- 不對齊:`profile` 的 JSON 輸出沒清外來文字,見 F3。
- 不對齊:子指令旗標的處理方式不同,見 F4。

## 問 3:第二種做法
有兩處,但都是鄰居本身就不一致的區域,所以標 ⚠ 交編排者。

### F1 `_pa_date` 是另一套日期驗證
severity: minor
blocking: 否
引句:「剛好十個字的 YYYY-MM-DD 而且是日曆上存在的日子 → date;其他寫法(沒連字號、週曆)回 None。」
file: `scripts/lumos:7945`(`_secinv_date`:正則加 `fromisoformat` 加範圍檢查)
file: `scripts/lumos:15629`(`_scope_cover_since`:`fromisoformat(v).isoformat() == v`)
`_pa_date` 自己寫了一份「正則加 `date(…)`」。`_secinv_date` 功能幾乎相同,差別只在它多一道上下界(`_SECINV_DATE_MARGIN_DAYS`)。
⚠ 專案裡已經有至少 5 種日期驗證寫法(`7945`、`13227`、`15234`、`15629`、`4457`),沒有單一標準可對,所以我不硬判 major。

### F2 `_pa_load` 是第四種「讀外來 JSON」的寫法
severity: minor
blocking: 否
引句:「照讀檔的規矩讀一份 JSON → (內容, None) 或 (None, 讀不了的原因)。UTF-8、略過檔頭的位元組順序記號、同層重複鍵與」
file: `scripts/lumos:9099`(`_secev_loads`:嚴格讀加深度上限)
file: `scripts/lumos:51773`(`_e2e_load_json`:限深加清理加大小上限)
file: `scripts/lumos:50112`(`_macrobench_config`:純 `json.loads`)
現有三種讀法:`_secev_loads` 嚴格,`_e2e_load_json` 限深加清理加大小上限,`_macrobench_config` 純 `json.loads`。
- 優點:`_pa_load` 底層確實重用了 `_secinv_json_loads`,這點對得上嚴格讀法。
- 差別:它自己再包一層(大小上限、BOM、`except Exception` 兜深度),沒重用 `_secev_loads` 的深度檢查,也沒用 `_e2e_load_json` 的 `limit` 參數。
⚠ 鄰居已有三種,不硬判 major。

### F3 profile 的 JSON 輸出沒清外來文字
severity: minor
blocking: 否
引句:「print(_json.dumps(out, ensure_ascii=False, default=_pa_jsonable))」
file: `scripts/lumos:50622`(`_macrobench_stab_load` 讀進來就過 `_macrobench_stab_scrub`,內部呼叫 `_esc_clean`)
file: `scripts/lumos:25326`(`_json_text_escaped`)
`profile` 把端點鍵拆出的 `method` 與 `route` 原樣放進 `endpoints[].route` 後輸出,中間沒過 `_esc_clean`、`_out_clean` 或 `_json_text_escaped`。
重現:
- 鍵寫成 `"GET /a/\u202e{id}\x1b[31m"`,通過 `check` 與 `_pa_route_unsafe`(鍵裡的 `\S` 與 `?@%` 規則攔不到這些字元)。
- 跑 `python3.14 scripts/lumos perf-assume profile --source assumptions --repo <那個專案>`,標準輸出裡的 route 帶著原樣的 U+202E。
同一檔內 `check` 與 `budget` 的訊息都過了 `_pa_name`,只有 `profile` 這條 JSON 路徑漏掉,跟 macrobench 讀進來就清的做法不一致。

### F4 子指令旗標的登記方式不同於 android-e2e
severity: minor
blocking: 否
引句:「四個旗標每支都收,用不到的由分派函式統一「擋下:」回 2(不讓 argparse 吐英文)」
file: `scripts/lumos:53551`(`_android_e2e_dispatch`:各子指令用自己的旗標,分派只轉傳)
android-e2e 讓 argparse 各子 parser 只登記自己的旗標。perf-assume 讓三個子 parser 都登記四個旗標,再由 `_perf_assume_dispatch` 用 `allowed` 表自己擋。這是專案原本沒有的做法,但作者註解已講明刻意。結構上是兩套錯誤出口:argparse 的和 `_say_block` 的。

### F5 新碼插在 compose 區中間
severity: minor
blocking: 否
引句:「# ── 效能假設檔與查詢預算(lumos perf-assume;不需要圖譜、只讀專案產生的檔、只提醒不擋推送) ──────────」
file: `scripts/lumos:49461`(`_compose_diff` 結尾)與 `scripts/lumos:49880`(`_compose_metrics_mode`)
macrobench 與 android-e2e 各自有獨立的「── … ──」區塊,放在自己功能的函式群裡。perf-assume 這 400 多行插在 `_compose_diff` 與 `_compose_metrics_mode` 之間,把 compose-metrics 的輔助函式與入口拆開。

### F6 check 的格式錯走標準輸出,`--json` 外殼也跟 macrobench 不同
severity: minor
blocking: 否
引句:「print(("格式錯:" + msg) if f["level"] == "error" else msg if (f["level"] == "note" or msg.startswith("依假設成立")) else "提醒:" + msg)」
file: `scripts/lumos:51012`(macrobench `--check-config` 設定壞了走 `_say_block` 回 2)
file: `scripts/lumos:51050`(macrobench `--json` 外殼是 `dict(res, configured=True, files=…)`)
`check` 的「格式錯:」印在標準輸出,結束碼 2。macrobench 與 compose-metrics 的同類情況印「擋下:」到標準錯誤,結束碼 2。`--json` 的外殼是 `{"version","kind","basis","findings"}`,macrobench 與 compose-metrics 沒有 `version` 與 `kind`。
`check` 要一次列多筆發現,所以走標準輸出有它的理由,但跟鄰居的出口不同。

不對齊共 6 條,其中 major 0 條

臨時目錄 `/tmp/lumos-seat-work/code-效能假設檔第一階段/架構對齊-sonnet` 已照指定字面指令刪除。
