severity: major

審查範圍是修補差異(修前 28822d5 → 修後 b873ec7)。我讀完了程式修補差異,也讀了測試與筆記差異裡新增的測試,並用真的 gitleaks 8.30.1 在暫存 repo 裡做了兩版對照。圖譜鏡頭只對了固定席節點的合約行,沒有逐條答「這次新增的殘留」(派工詞說算不出來)。

### C1 新增測試 t_secret_scan_untooled_refs_free 一輪要跑約 160 秒以上,逼近執行器 180 秒上限,實測逾時
severity: major
blocking: 是
引句:「for i in range(100):
        rc, out = _ss_run(root, *_ss_push(root, ref=f"refs/tags/t{i}", tip="main", state=st), helper=helper)」
file: `scripts/test_lumos.py:188206`
- 重現指令:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k secret_scan_untooled_refs_free`
- 輸出:`✗ TIMEOUT t_secret_scan_untooled_refs_free: 超過 180s 未結束`,結果是 0 passed、1 failed。
- 這個測試開 100 個 lumos 程序,一個個跑。作者自己在計劃筆記記的實測是每個 ref 最短 1.60 秒、中位 2.46 秒,折成約 160 到 246 秒,逾時機率不低。
- 我測的時候機器 load 約 11,偏忙,逾時有部分是負載造成的。但最快的情況也只有約 11% 餘裕。
- 這會讓推送前的閘或 CI 在機器忙時偶發擋下。測試裡的前置斷言 `wall > 10` 反過來要求它必須慢。
- 歸因:有證據的修復回歸。這支測試是修補才新增的,修前不存在。
- 兩版查證:修前版沒有這個測試,指令找不到;修後版逾時如上。
- 缺口:我沒在安靜的機器上量過,沒有排除它在安靜機器上稍低於 180 秒。

### C2 拿掉補掃預篩之後,大歷史首推的推送熱路徑慢了十幾倍,更大的歷史會被判沒掃而擋下
severity: minor
blocking: 否
引句:「                if blobs["got"].get(o) is None:
                    continue
                k = at[(o, p)] = len(out)」
file: `scripts/lumos:59775`(`_ss_ml_cands`,位置是我讀凍結的修後版 b873ec7 得到的,附近的行號可能有出入)
- 重現:用 git fast-import 造 5000 筆提交、每筆改同樣 20 支小檔,跑手動模式 `secret-scan --diff <根提交>..HEAD`。
  - 修前版:4.2 秒。
  - 修後版:72 秒,其中系統態 56.8 秒,都花在寫幾萬份暫存檔。
  - 2000 筆提交的版本:3.1 秒對 27.8 秒。
- 預設 60 秒上限約在七千筆以上開始逾時,逾時就判沒掃、擋下。
- 作者在計劃筆記裡自己量過三萬筆提交的情況(8.9 秒對 511.5 秒),也把它寫成已知限制。所以這是已知的取捨,不是新發現的錯。我只補了可重現的中等規模數字。
- 沒有更便宜的選項被評估過,例如只對每支檔的最終內容寫一份、或用工具關鍵字決定要不要補掃。
- 歸因:有證據的修復回歸(兩版查證如上)。

### 其餘已驗主張與結論
- **修補效果:跨行秘密(問題 ①)。**
  - 我用真 gitleaks 造了 `app.yml`:`api_secret:` 一行不動,下一行值被換掉。修前版回「乾淨」,修後版擋下,報 `app.yml 第 2 到 3 行 [generic-api-key]`。
  - 這證明第三輪的漏報確實修好了。
- **修補效果:glob 遠端名、近名提示、區間索引、合併判重(問題 ①)。**
  - 下列測試全部通過:`t_secret_scan_remote_name_glob`(6 條)、`t_secret_scan_config_key_hint`(16 條)、`t_secret_scan_group_many_commits`(4 條)、`t_secret_scan_spans_index_edges`(11 條)。
  - 拿掉守衛會不會翻紅我沒跑,所以只能說測試在修後版是綠的。
- **正常、錯誤與相鄰路徑(問題 ②)。**
  - 我追了 `_ss_late`、`_ss_scope`、`_ss_count`、`_ss_remote_trust`、`_ss_shallow_tips`、`_ss_spent` 的所有呼叫端,都在 `scripts/lumos` 與 `scripts/test_lumos.py` 內。簽名同步改過,沒有呼叫端漏改。
  - `_ss_late` 現在拒收 `None`。所有呼叫點都是在叫工具之後、`deadline` 已設定的路徑,測試裡也沒有傳 `None` 的呼叫。
  - `except _SsNotScanned` 裡的 `ctx['avail']` 只在逾時分支讀。逾時只會在 `avail` 設好之後(叫工具那一段)丟出,沒有 KeyError 路徑。
  - `_ss_overlaps` 拿掉 `spans[0]` 判斷是安全的:空索引時 `bisect` 回 0,結果一樣是不重疊。
- **新發現的歸因(問題 ③)。**
  - C1:修前沒有這個測試,修後逾時。
  - C2:修前 4.2 秒、修後 72 秒。
  - 兩條都是修補造成的。
- **未驗範圍。**
  - 圖譜鏡頭的「這次新增的殘留」逐條答:沒做(派工詞標示算不出來,我也沒逐筆去翻索引)。
  - pitfalls 清單我沒跑。
  - 「叫工具之前 git 查詢各帶 20 秒、沒有總上限」的最壞情況(ref 數乘約 8 次查詢)我沒實測。
  - `-k secret_scan` 全組沒跑。

severity: major
