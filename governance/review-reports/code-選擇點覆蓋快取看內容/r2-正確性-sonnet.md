severity: minor

整體判斷:這輪修補沒有造成行為回歸。`_e2e_fingerprint` 的指紋在修前修後逐位元組相同。覆蓋快取的期限、命中計數和全部命中判定位置都對。找到 4 條 minor,全部是測試守不住或註解沒跟上,行為目前都正確。

我在複本 `/private/tmp/lumos-seat-work/code-選擇點覆蓋快取看內容/正確性-sonnet-r2/` 做了實驗,做完已用字面路徑刪除。

## C1 共用的樹雜湊格式與列樹解析沒有任何測試釘住
severity: minor
blocking: 否(目前行為正確,只是日後改壞測試不會紅,屬 minor)
引句:「照路徑位元組排序餵進雜湊 h,每項「模式 NUL 編號 NUL 路徑 換行」(路徑不會含 NUL,所以不會串出歧義)。」
歸因:未判定(沒有證據顯示是修補造成;修前的內嵌迴圈同樣沒有這種測試)

1. 在複本把 `_tree_items_hash` 的行尾 `b"\n"` 改成 `b"\r\n"`,等於讓所有既有 e2e 查證紀錄失效。跑 `python3.14 scripts/test_lumos.py -k e2e_fingerprint` 仍是 18 綠,`-k choice_cov_dir`、`-k choice_cov_key` 也綠。
2. 把 `_ls_tree_items` 遇到畸形行的 `return None` 改成 `continue`(丟掉那行繼續算),`-k e2e_fingerprint` 18 綠、`-k choice_cov_dir` 13 綠、`-k choice_cov_key` 2 綠。修補說「畸形行改回 None」沒有任何測試守。
3. 現有測試都只比相對變化(改了就不同、沒改就相同),沒有一支寫死某個固定樹的指紋值。
4. 影響:日後有人動共用雜湊格式,所有已存的 e2e 查證紀錄會靜默失效,測試不會紅。畸形行被丟掉時,覆蓋快取指紋會變成只算一部分樹,快取在不該沿用時被沿用。
5. 建議:補一支寫死固定小樹指紋值的測試,再補一支餵畸形行必須回 None 的測試。
6. 未驗:`git ls-tree` 實際不會吐畸形行,所以這是防禦層的缺口。

## C2 覆蓋檔本身的期限檢查被基準檔的期限檢查遮住,沒有測試單獨守它
severity: minor
blocking: 否(實務上兩個檔同時寫入,行為等價,屬 minor)
引句:「data = _choice_cov_read(cp) if cp and os.path.isfile(cp) and _choice_cov_fresh(cp) else None」
歸因:未判定(這是修補前就有的測試形狀)

1. 把 `and _choice_cov_fresh(cp)` 拿掉,`-k choice_cov_cache_reused` 7 綠、`-k choice_cov_dir_content_key` 13 綠、`-k choice_cov_prune` 4 綠、`-k choice_cov_key_exclude` 2 綠。
2. 原因:S4 的「25 小時前」案例把 `choice-cov` 底下所有檔(覆蓋檔和基準檔)都改老,基準檔那道檢查就把它擋下了。
3. 新加的「只有基準檔過期」案例會抓到基準檔那道:拿掉 `_choice_cov_fresh(_choice_cov_base_path(cp))` 後測試紅(`S4 只有基準檔超過 24 小時`,實得 `[]`)。反方向「只有覆蓋檔過期」沒有對應案例。
4. 目前沒有實際危害,因為 `store` 總是同時寫兩個檔。
5. 建議:補一個只把 `.exec` 改老、基準檔保持新的案例。

## C3 規格要求同步的說明文字與測試檢查名稱沒改完
severity: minor
blocking: 否(只是文字不一致,屬 minor)
引句:「不是綠的(rc 不是 0 或逾時)都回 None(呼叫端刪掉、這支重量)。不確定一律 False:存的時候是同一個 at_sha 的乾淨量測。」
歸因:有證據的原有漏查(`git show e47f40051` 與 `git show 369f200b9` 的 `_choice_cov_base_read` 說明都是這句,兩版相同)

1. `scripts/lumos:80647` 的 `_choice_cov_base_read` 說明還寫「同一個 at_sha」。計劃〈做法〉7 明列要把這句改成「同一個程式內容指紋、24 小時內」。
2. 測試的檢查名稱 `scripts/test_lumos.py:150419`(「續跑快取在工作目錄 choice-cov/<at_sha>/ 底下」)計劃也要求改名,沒改。
3. 讀的人會誤以為基準只在同一個提交內才沿用,實際已是跨提交、24 小時內。

## C4 兩段防護的測試抓不到它們被拿掉
severity: minor
blocking: 否(一段多餘、一段有第二層擋住,屬 minor)
引句:「items = {pb: v for pb, v in listed.items() if not _choice_cov_key_excluded(unicodedata.normalize("NFC", os.fsdecode(pb)))}」
歸因:未判定

1. 把 `unicodedata.normalize("NFC", …)` 拿掉,所有相關子集仍綠。排除前綴 `docs/`、`governance/`、`.lumos/` 都是 ASCII,NFC 不會讓任何路徑改變歸屬,這一步實際上是多餘的。
2. 把 `if str(at_sha).startswith("-"): return None, "版本寫法不對"` 拿掉,子集也全綠。選項形狀的版本寫法會被 `git ls-tree` 自己拒絕,結果還是 `(None, "列不出被讀版本的樹")`。差別只在原因訊息,沒有測試比對那句訊息。
3. `at_sha` 來自內部解析,不是使用者輸入,沒有實際風險。

## 四件特別看與三問的結論

- **①指紋相同但資料該變(多判存活、少跑測試):** 已讀,無 finding。
  - 排除清單只有根目錄 `docs/`、`governance/` 和 `.lumos/` 非 `config.json`,其餘全算進指紋,多失效不會誤用。
  - 另外兩層保護是檔名帶測試檔物件編號與初始化腳本版本,加上 24 小時期限。
  - 分析每次用當下的樹重做,不沿用。
  - 殘餘風險是 JDK、依賴版本漂移,由 24 小時期限收斂,這是計劃明裁的取捨。
- **②e2e 指紋逐位元組不變:** 已證實。
  - 用同一份 e2e 設定,修前 `e47f40051` 與修後 `369f200b9` 各算一次,全部相同。
  - 範圍是 5 個提交、4 組設定、`allow_missing` 真假各一,共 40 個結果,含「app_dirs 不存在」的錯誤訊息,`cmp` 兩份輸出完全一致。
  - 命令:`python3.14 scratchpad/fp.py <lumos 檔> <複本> <提交…>`,用 `git show <提交>:scripts/lumos` 取兩版。
  - 差別只剩畸形行,修前丟 `ValueError`,修後回 None,見 C1。
- **③期限與命中計數的位置:** 已讀,無 finding。
  - 過期只刪該支的覆蓋檔與基準檔(流程落到 `for x in (cp, base_path)` 的刪除)。
  - 只有基準檔過期時,覆蓋檔新鮮但基準判為 None,同樣走刪除重量,新增測試守得住。
  - `cached_n += 1` 在 `take` 與 `breaker` 之後、`continue` 之前,只有真的取用才計。拿掉計數,`-k choice_cov_cache_reused` 紅。
- **④`cold=not todo` 的判定:** 已讀,無 finding。
  - 第一次量測時 `todo` 非空,`cold` 為 False;全部命中為 True;部分命中為 False。
  - 名稱檢查沒過的名稱不進 `todo`,其餘全命中時 `cold` 為 True,樹確實沒被編過,所以正確。
  - 全部名稱檢查沒過時 `cand` 為空,會在 `_analyze` 之前返回。
  - 斷路器只吃 `robo_zero` 排除後的快取資料,不會被快取觸發。
  - 唯一邊角:`todo` 非空但單支量測全被時限跳過,`cold` 仍是 False,上限偏小。但這時 `self.remaining()` 通常已不夠,會先回「時間不夠」,結果是保守的,不會誤判。
- **資料狀態五問:**
  - 空樹:`_ls_tree_items` 回 `{}`,指紋照算。
  - 過期:見③。
  - 重複:舊提交編號命名的資料夾被 `_choice_cov_prune` 當舊資料夾清掉。
  - 部分:部分命中走重量補齊。
  - 並行:兩次不同指紋互清資料夾,與修前同形。
- **效能:** 本 repo 2 萬多個檔的 `_choice_cov_key` 約 0.06 秒,指紋穩定,只差 governance 的兩個提交指紋相同。
- **修補歸因與修前修後:** 沒有新發現是修補造成的。兩版在 e2e 指紋與 `_measure` 的 `cold` 行為上相同。
- **逐道改壞(複本裡改壞後,各跑相關子集):**

| 改壞的邏輯 | 結果 |
|---|---|
| 拿掉基準檔期限 | 紅(`t_choice_cov_cache_reused_across_doc_commit`) |
| 拿掉 `cached_n` 計數 | 紅(同上) |
| 拿掉 `_choice_cov_prune` 呼叫 | 紅(`t_choice_cov_prune_keep`) |
| 拿掉 `.lumos/` 排除 | 紅(`t_choice_cov_dir_content_key` 與 `t_choice_cov_key_exclude_covers_bookkeeping`) |
| 拿掉覆蓋檔期限 | 綠,見 C2 |
| 拿掉 `-` 開頭保護 | 綠,見 C4 |
| 拿掉 NFC 正規化 | 綠,見 C4 |
| 改共用雜湊格式 | 綠,見 C1 |
| 畸形行改成 `continue` | 綠,見 C1 |

- **未驗範圍:** 沒有跑實機 Android、實驗專案 S6 手動驗收和 Gradle 真編譯。也沒有跑不帶 `-k` 的全套。

最嚴重:minor
blocking 條數:0
