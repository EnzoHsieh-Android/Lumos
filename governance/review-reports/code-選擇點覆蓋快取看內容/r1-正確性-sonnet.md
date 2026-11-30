severity: major

## C1 全部命中的判定(`cold=not todo`)沒有測試守,改成 False 或 True 都全綠
severity: major
blocking: 是(S4 把「全部命中時分析上限含完整編譯上限」列成計劃條款,測試只守得住函式,守不住它被呼叫的那一行)
引句:「+        hits, nolines, bad = self._analyze(c, cb.shape, cb.variant, cand, cb.got, groups, cold=not todo)」

1. 輸入與狀態:任何一次 choice-kill 開覆蓋。`cold` 的值由 `_KillPrep._measure` 這一行決定:`scripts/lumos:29310`。
2. 壞在哪:`t_choice_cov_cache_reused_across_doc_commit` 的上限那條檢查只直接呼叫 `m._choice_cov_analyze_cap(10, cold=True, floor=3.0)`,沒有驗證 `_measure` 真的傳了 `cold=not todo`。第二次重跑(全部命中)走到分析,只看「沒有逐支量」和 `cov_cached`,假 Gradle 的分析不會逾時,所以看不出上限是 60 還是 660。
3. 重現:在複本把 `cold=not todo` 改成 `cold=False`,跑 `python3.14 scripts/test_lumos.py -k choice_cov`,結果 140 passed、0 failed。改成 `cold=True`(部分命中也加上限)也是 140 passed。
4. 實際後果:
   - 改成 False 時,冷編譯的分析會被 60 秒砍掉,整批覆蓋變「分析失敗」。這正是計劃〈做法〉5 要防的情形,測試不會紅。
   - 改成 True 時,每次分析都要求剩餘時間大於 600 秒加預估,`_analyze` 開頭的「時間不夠」檢查(`scripts/lumos:29322`)會讓緊的 `--max-seconds` 全判不明。
5. 補法:寫一支測試,用假 Gradle 在分析呼叫上記下實際逾時秒數(或讓假的冷編譯睡過 60 秒)。要涵蓋全部命中、部分命中(有一支被刪)、名稱檢查沒過這三種,並預期上限分別是 660、60、依命中與否而定。

## C2 `cold` 加上的 600 秒下限會讓緊時限的重跑把分析整個跳過
severity: minor
blocking: 否(行為不錯,只是變慢,所有壞法改跑全部守的測試)
引句:「+    return cap + max(600.0, float(floor)) if cold else cap」

1. 狀態:全部命中而且本來樹已經編好。例如這個平台組開了合批編譯檢查,`_KillCompile` 已經在同一棵樹編過;或 Gradle 有快取、冷編譯只要 30 秒。
2. 走到 `scripts/lumos:29321-29323`:`cap` 變成 660 秒以上,剩餘時間少於 `cap` 加預估就回「時間不夠」,所有壞法的覆蓋都判不明。
3. 舊行為是 cap=60 就會跑分析,所以在這種情況下新邏輯比舊的慢。`cold` 沒有區分「樹真的沒編過」和「這組已經編過」。
4. 計劃的〈實務隱患〉沒有列這一項。

## C3 `_choice_cov_fresh(base)` 的期限檢查沒有測試守,而且實際上不會單獨成立
severity: minor
blocking: 否(行為目前正確,只是冗餘)
引句:「+            base = _choice_cov_base_read(cp) if data is not None and _choice_cov_fresh(_choice_cov_base_path(cp)) else None」

1. `store`(`scripts/lumos:29810`)先寫 `.exec`、再寫 `.base.json`,所以 base 的修改時間必定不早於 exec。exec 沒過期、base 卻過期的組合,在正常流程裡不會出現。
2. S4 的過期案把整個快取目錄的所有檔案一起改成 25 小時前,只能抓到 exec 那道檢查。拿掉 base 那道檢查,測試照綠。
3. 計劃〈做法〉4 寫的是「`.exec` 或 `.base.json` 超過期限」。目前程式與計劃字面一致,但這一半沒有東西守。
4. 補法:測試只把 `.base.json` 改老,預期這支被重量。

## 已讀,無 finding
- 特別看②(`_e2e_fingerprint` 位元組不變):抽出的 `_tree_items_hash` 迴圈與原本三行逐字相同(模式、NUL、編號、NUL、路徑位元組、換行,照路徑位元組排序)。雜湊之前與之後的 `e2e-config`、`memory-config` 接法都沒動,既有 e2e 查證紀錄不會失效。
- 特別看③(期限與命中計數的位置):
  - 過期只刪 `.exec` 與 `.base.json` 這一份,因為 `cached()` 逐名處理,走到 unlink 之後才進 `todo`。
  - `cached_n += 1` 在確定取用之後、`continue` 之前才加,沒命中或讀不出來的不計。
  - `_measure` 對每個平台組只呼叫一次,沒有同一平台二次量測而把剛寫的快取算成命中。
- 特別看①(指紋相同但覆蓋該變):
  - 被讀版本一定是 HEAD(`_choice_kill_base` 要求),而且工作目錄除簿記檔外乾淨,所以提交的樹和隔離工作樹一致,計劃〈做法〉9 的前提成立。
  - 排除範圍只有根的 `docs/`、`governance/` 和 `.lumos/` 非 config 檔,方向是「寧可多失效」。
  - 殘餘風險是計劃〈實務隱患〉已承認的樹外 JDK、Gradle、AGP 升級,靠 24 小時期限限縮。
- 資料狀態五問:
  - ①新舊互讀:舊的以提交編號命名的資料夾被 prune 當一般舊資料夾清;舊快取檔沒有 base 時,`cached()` 照舊刪掉重量;舊治理帳沒有 `cov_cached`,讀者用 `d.get` 讀成 0。
  - ②寫一半:`.exec` 先寫、`.base.json` 後寫,只有 `.exec` 的情況在下次取用時被刪掉重量,不會用到半份資料。
  - ③衍生資料:`cov_sha` 沒動(計劃〈做法〉8),跟新指紋無關。
  - ④時間:期限以修改時間算,命中時不會刷新修改時間,所以跨提交沿用最多 24 小時。
  - ⑤不可逆:prune 只刪 `choice-cov/` 底下的子資料夾,符號連結不跟。
- 剩下一個不構成 finding 的細節:`_choice_cov_fresh` 對未來的修改時間(時鐘偏移)會一直算新鮮。在單人單機的 lumos 威脅模型下不構成問題。

實驗複本(在 `/tmp/lumos-seat-work/code-選擇點覆蓋快取看內容/r1-C-正確性-sonnet/`)已用字面絕對路徑刪除。

最嚴重:major
blocking 條數:1
