severity: minor

邊界席(E)三條發現,都是 minor,沒有 blocker 或 major。我在 `git clone --shared` 的複本裡,對 `b8aeb7d6f` 真跑了各種惡劣輸入。臨時目錄已用字面絕對路徑刪掉,沒有背景程序。

**走過沒問題的路徑**
- **roster**:扁平有無 auditor、auditor 是數字、物件、空字串或 null、`seats` 空陣列加頂層 auditor、`seats` 是 null、字串或物件、頂層陣列含 `1`/`None`/`[1]`,各種形狀都沒崩。壞形狀都印提醒並跳過,非字串的 auditor 進無名桶。`seats` 優先於頂層 auditor,是計劃規定的行為。
- **`_vendored_skip` 的 `paths`**:空清單和 `None` 正確。`./scripts/...`、反斜線、`a/../scripts/lumos` 經 `_posix_norm` 都認得。大小寫不同和 `/` 開頭的當成非工具檔,與 git 區分大小寫一致。起點是空樹時,起點兩個集合為空,結果正確。
- **`lint-new --diff` 起點**:空樹 40 碼、大寫、7 碼縮寫(含兩點與三點)、真提交縮寫、不存在的縮寫、6 碼縮寫,結果都符合預期。6 碼不收,進 env-unavailable。
- **同族路徑**:`test-guard --diff` 與 `lint-waive --diff` 的起點都走 `_range_start_sha`。
- **`lint-waive` 提示**:`--diff` 與 `--list`、`--ack`、`--all`、非選擇點指紋併用,都在 `--list` 分支之前擋下並回 rc2。主線提示那條印出了「帶 --diff … 重跑」。另一條「算不出起點」的提示,我沒能在複本裡構造出觸發情境,所以這條未驗證。
- **`_tg_config_range_skip`**:1MB 單行、十萬個 `@Config(` 等都是毫秒級,沒有平方退化。

**E1**
severity: minor
blocking: 否
`scripts/lumos:cmd_seat_check` 的 ledger 寫入段。`_seat_check_say` 只補了 stdout,同一個孤立代理字元會從 `--ledger` 這條路崩出來。新程式把 `out["seat"]` 改成取自 `--seat` 挑到的席名,席名只要含孤立代理字元就會走到這裡。`except OSError` 接不住 `UnicodeEncodeError`,結果是 traceback 加 rc1,ledger 留下 0 位元組的空檔。主線舊版同樣會崩(`disp.get("seat")` 也能含代理字元),所以不是修補造成的回歸,而是同一類輸入漏修了一條路徑。
重現:
- 派工單 `{"round":"r1","seats":[{"seat":"lens\udcff","materials":["ok.txt"]}]}`
- 報告含一句錨不進材料的引句
- 指令 `lumos seat-check rep.md --dispatch d.json --seat $'lens\xff' --ledger led.jsonl`
- 輸出:`UnicodeEncodeError: 'utf-8' codec can't encode character '\udcff' ... surrogates not allowed`,`rc=1`
引句:「                    f.write(json.dumps({"round": rnd, "seat": out["seat"],」

**E2**
severity: minor
blocking: 否
`cmd_seat_check` 和 `_roster_dispatch_entries` 解析派工單的 `json.loads`,`except` 只列 `(OSError, UnicodeDecodeError, ValueError)`,接不住 `RecursionError`。派工單是 20 萬層的 `[[[…]]]` 時,seat-check 以 traceback 回 rc1,roster 也直接崩。roster 的 docstring 寫「壞損 JSON 與不符形狀同一處置=跳過不計」,這一類沒做到。主線舊版同樣如此,不是回歸,但修補重寫了這兩段而沒補這個例外。
重現:`python3.14 -c "n=200000;open('deep.json','w').write('['*n+']'*n)"`,再跑 `lumos seat-check rep.md --dispatch deep.json`。輸出 `RecursionError: Stack overflow ... while decoding a JSON array`,rc=1。
引句:「            obj = _json.loads(f.read_text(encoding="utf-8"))」

**E3**
severity: minor
blocking: 否
`scripts/lumos:_lint_new_verdict`。起點改寫成完整空樹的條件是 `base_ref != _EMPTY_TREE_SHA`。起點本來就是完整 40 碼空樹加三點時(`E...H`),`diff_range` 不會被改寫,後面的 `git diff E...H` 失敗,回 env-unavailable,等於自動放行。同一個起點寫成 7 碼縮寫加三點(`4b825dc...H`)則被改寫成兩點,正常回 blocked,兩種寫法行為不一致。推送閘印的是兩點寫法,實際觸發機會低。
重現:對有新增告警的 repo 呼叫 `_lint_new_verdict(root, f"{E}...{H}")`。回 `status=env-unavailable`,reason 為 `git 算不出 4b825dc6...`。改成 `f"{E[:7]}...{H}"` 則回 `blocked`、2 條新增告警。
引句:「        if start == _EMPTY_TREE_SHA and base_ref != _EMPTY_TREE_SHA and head_ref:」

**未列為發現**
- `PYTHONIOENCODING=ascii` 時 `seat-check` 的文字輸出會崩,連沒有代理字元的中文輸出也一樣。這是 lumos 所有指令的既有性質,不是這次修補造成的。`--json` 在 ascii 下正常。
- macOS 的 APFS 不收非 UTF-8 檔名,所以報告檔名、材料檔名帶孤立代理字元在本機造不出來。代理字元只能出現在派工單 JSON 的席名、路徑、lens 欄。

最嚴重 severity:minor;blocking 共 0 條
