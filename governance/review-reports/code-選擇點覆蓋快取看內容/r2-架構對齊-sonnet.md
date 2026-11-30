severity: minor

## A1 列樹解析在 repo 裡仍有三份並存,新抽的 `_ls_tree_items` 又不放在既有列樹函式那一區
severity: minor
blocking: 否(結構上已把 e2e 與覆蓋指紋兩份收成一份;剩下的是與 `_nodehome_list` 並存,以及位置與命名,不致錯)
引句:「def _ls_tree_items(root, rev, spec=None, timeout=120):」
⚠ 交編排者:這條屬「第二種做法」邊界,我判 minor,理由在第 3 點。

1. 對照:既有列樹是 `_nodehome_list`(`scripts/lumos:50415`)與包它的 `_drift_list`、`_drift_oids`(`scripts/lumos:61022`、`:61045`)。`_drift_list` 上方有「不另寫 ls-tree」的註解(`scripts/lumos:14825`、`:10167` 也有同樣說法)。新的 `_ls_tree_items`(`scripts/lumos:47875`)是同層第三支 `ls-tree -r -z --full-tree` 解析,而且定義在 e2e 那一區(`_e2e_owners` 之後),離 `_nodehome_*` 約 2500 行。
2. 命名與錯誤處理跟 `_nodehome_list` 不一致:
   - `_nodehome_list` 遇到解析不了的行會 `continue` 略過,路徑做 NFC 正規化,回 `(files, allp)`,模式用 bytes。
   - `_ls_tree_items` 遇到解析不了的行整個回 None(失敗即封閉),路徑保留原始位元組,回 `{pb: (mode, oid)}`。
   - 這個差異有理由:指紋不能略過畸形行,而且要算符號連結與子模組的編號。docstring 也把理由寫了(`_nodehome_list` 不給模式、只給一般檔的編號)。
3. 為什麼不升 major:`_nodehome_list` 的 `oids` 只填一般檔(`scripts/lumos:50455`),`modes` 只填非一般檔,而且不給非一般檔的編號。要在它上面疊出指紋所需的 (模式, 編號),得改它的合約,會牽動 `_drift_*` 這批呼叫端。所以走第二種做法是有據的。
4. 命名:函式名 `_ls_tree_items` 沒有領域前綴,既有慣例是 `_nodehome_*`、`_drift_*`、`_e2e_*`、`_choice_*`。比 `_tree_items_hash` 的位置還突兀:它是通用列樹,卻放在 e2e 區,而且被覆蓋快取反向依賴(`_choice_cov_key` 呼叫它,`scripts/lumos:80759`)。這是方向沒錯但位置不理想,不影響行為。
5. 歸因:有證據的原有漏查。r1 就有三份解析並存,這次修補是把其中兩份收成一份,方向正確。

## 三問

**①分層與依賴方向**
- 覆蓋快取(`_choice_cov_key`,`scripts/lumos:80759`)與 e2e 指紋(`scripts/lumos:47917`)現在都依賴同一支 `_ls_tree_items`,再依賴 `_nodehome_git`(`scripts/lumos:50398`)。這個方向與既有的 `_nodehome_git` 底層一致。
- 沒有跨層直呼:兩處都沒有自己叫 git。
- `_choice_cov_fresh`(`scripts/lumos:80730`)只讀 mtime,跟 `_FILTER_PROBE_TTL` 用法(`scripts/lumos:75436`)同形:都是 `time.time() - st_mtime <= TTL`,讀不到就當過期。
- 已讀,除 A1 外無 finding。

**②命名與錯誤處理**
- 期限常數 `_CHOICE_COV_TTL_SECS` 帶 `_SECS` 後綴,而既有的 `_FILTER_PROBE_TTL` 與 `_DRIFT_M1_DEFS_TTL`(`scripts/lumos:63837`)沒有。屬純風格,不列。
- `_choice_cov_key` 失敗回 `(None, 原因)`,跟 `_e2e_fingerprint` 的 `(None, 錯誤訊息)` 同形。
- 畸形行改回 None 之後,`_e2e_fingerprint` 不再丟 `ValueError`,而是走「列不出」那條路。這是行為上的改善,與 `_choice_cov_key` 一致。
- 已讀,無 finding。

**③第二種做法**
- 只有 A1。測試端的 `_ccov_git`(`scripts/test_lumos.py:150904`)沿用「每個測試群各有一支 `_xx_git`」的既有做法(同類有 `_nh_git`、`_kr_git`、`_fc_git` 等)。
- 這次修補順手把 `inp` 參數拿掉,並把測試裡直接呼叫 `subprocess` 的地方改走 `_ccov_git`。這讓測試更靠近既有輔助函式,是收斂,不是新增第二種做法。
- 新測試 `t_choice_cov_analyze_cold_flag` 用 `_ckm_inproc`(`scripts/test_lumos.py:146464`)在行程內跑,並暫時換掉 `_choice_cov_analyze_cap` 來記參數。這是 `_ckm_inproc` 系列既有的做法,一致。

## 修訂輪三問

**① 原問題的修復效果有何行為證據**
- 我在複本裡載入修前(e47f40051)與修後(369f200b9)兩版 `scripts/lumos`,對同一個 repo、同一個 HEAD 比對,兩版輸出一致:
  - `_e2e_fingerprint(root, "HEAD", {"app_dirs":["scripts"],"flows":[],"paths":[]}, allow_missing=True)` 兩版都回 `('e25c8709…e846f8', None)`,逐字相同。
  - `_choice_cov_key(root, "HEAD")` 兩版都回 `('ae1beec448ddd9933c140226', None)`。
- 所以 e2e 指紋逐位元組不變,既有 e2e 查證紀錄不會因為這次抽共用而全部失效。
- 歸因:有證據的修復保持(preserve)。
- 未驗:
  - 帶符號連結或子模組的樹;我只用本 repo 一般檔的樹。
  - 畸形行回 None 的行為,我沒有造畸形輸入驗證。這只能靠作者的測試。
  - 修補差異裡的測試,我沒有各自改壞。作者說 7 種都翻紅,我沒獨立重做。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立**
- 正常路徑:見①,兩個呼叫端都成立。
- 錯誤路徑:靠讀程式。`_ls_tree_items` 在 git 失敗或逾時回 None,兩個呼叫端都轉成原因字串,與修前同形。
- 相鄰路徑:
  - `_e2e_fingerprint` 的 `deadline` 剩餘時間(`_secev_git_left`)仍以 `timeout=t` 傳進去,沒變。
  - 覆蓋快取指紋預設改成 120 秒,而修前用 `_nodehome_git` 的預設 20 秒。大樹上更不容易誤判成「列不出」,方向偏寬鬆而不是偏嚴,沒看到不良後果。
- 期限判斷在修補差異裡沒動,只多了測試。

**③ 新發現的同一案例在修前、修後各是什麼結果**
- A1 是結構觀察,不是行為差異。修前三份解析並存(`_e2e_fingerprint`、`_choice_cov_key`、`_nodehome_list`),修後是兩份,方向改善。
- 沒有新的行為性 finding 需要兩版對照。

最嚴重:minor
blocking 條數:0

不對齊共 1 條,其中 major 0 條
