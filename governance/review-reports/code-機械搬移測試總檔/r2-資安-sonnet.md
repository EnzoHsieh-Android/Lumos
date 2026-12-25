severity: minor

## F1 改分檔時,推功能分支的本機關鍵字子集比改入口時少 40 支
severity: minor
blocking: 否
依據: 推論
引句:「return [k, _SUITE_ENTRY_REL] if k.startswith(_SUITE_PARTS_REL + "/") else [k]」

「分檔再加入口」這條對應只套在查筆記的地方,沒有套到推送前挑測試的關鍵字(`_affected_test_keys`)。

- **同一個案例**:弱化 `t_license_headers_travel_with_vendored_files` 的第一條 `check` 後提交。
- **搬移前(e16a76a6,改入口)**:`pitfalls --json` 的 `affected_keys` 是 `test_lumos` 加該測試名,`--suite keys --list` 列出 62 支。
- **搬移後(67e00320,改 `test_041_probe_boundary.py`)**:`affected_keys` 是 `test_041_probe_boundary` 加該測試名,同樣指令列出 22 支。少掉的 40 支裡有 `t_prepush_test_gate`、`t_precommit_vendored_exempt`、`t_anchor_consumer_skips_toolchain_only_files`。
- **攻擊路徑**:使用者或照常操作的 AI,改一支分檔後推功能分支,這 40 支不在本機跑。
- **為何只列推論**:我沒有找到其中任何一支會因分檔內容改壞而轉紅。讀總檔原文的守衛那一類,程式已把分檔檔名算進去。PR 的 CI 跑全套,推 main 本機跑全套。
- **歸因:有證據的原有漏查**。`_affected_test_keys` 在 939efa14、e16a76a6、67e00320 三版雜湊相同(5864bcbb…),修補沒有動它;差異由分檔改了檔名帶出。939efa14 只比了函式原文,沒有實跑清單。
- **佐證**:file: `scripts/test_lumos.py:120`(`parts` 只用在 `me` 這個判斷)。

## 推送前各道的對照結果

做法:兩個 `git clone --shared` 複本做同一處弱化,搬移前改入口,搬移後改分檔。

| 項目 | 搬移前 | 搬移後 |
|---|---|---|
| 波及的筆記(`impact --json`) | 32 篇 | 同樣 32 篇,命中方式、必看、合約標記逐篇相同 |
| 合約節點沒跟著改的比對(`impact --sync-check`) | 缺寫清單 | 節點與分數相同,只有檔名與範圍不同(看了輸出開頭與 meta) |
| 受波及合約測試(`code-loop check`) | 59 支全綠 | 59 支全綠(只比了支數,沒逐支比名字) |
| 規格閘 `--push-check` | rc 0 | rc 0,開頭 20 行相同 |
| 回頭重讀(同一提交加改一篇守檔筆記) | 擋下,1 篇 | 擋下,同一篇 |
| 分級(`pitfalls`) | light | light |
| 舊句檢查、家檢查、test-layers、contract-diff | 無擋 | 無擋 |
| 關鍵字子集 | 62 支 | 22 支(見 F1) |

弱化斷言本身在兩版都不會被上面任何一道判紅,行為一致。

沒有實跑:整支推送掛鉤、secret-scan、room-guard、note-shape、doctor。

## 簽章四種改壞(67e00320,`anchor verify`)

| 改壞 | 結果 |
|---|---|
| 刪分檔裡的一支測試 | rc 1,雜湊不符 |
| 刪整個分檔 | rc 1,缺檔 |
| 只刪簽章檔 | rc 1,「沒簽過的檔」加「簽章不見了」 |
| 加一支沒簽的分檔 | rc 1,沒簽過的檔 |

分檔與簽章一起刪也是 rc 1(簽章不見了)。基準狀態是 159 個檔全部一致。

## 三問

**① 原問題的修復有何行為證據**
- `t_suite_part_homes_follow_entry` 在 67e00320 上 7 條全過。
- 在 e16a76a6 上把 `_suite_home_keys` 改回只回傳自己,同一支測試 5 條紅、2 條過。紅的是正文與家的查詢、規格閘、合約節點、舊句檢查、回頭重讀。
- 修前的 939efa14 沒有這支測試,我沒有在該版實跑。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 上表各道在同一案例上一致。
- 名字相近的資料夾 `lumos_tests_old` 不算分檔,由同一支測試的後兩條覆蓋。
- `_sc_diffusion`(小改動判定)沒有套入口對應。依程式讀,`about_code` 只列入口時,改分檔會判「落點外」,方向是更嚴;沒有實跑。
- 反向查詢的快取與計分改用集合,我只讀了差異,沒看到可利用的入口;這兩支效能測試沒跑。

**③ 新發現在修前、修後的結果**
見 F1。

## 其他三類

- **提示注入**:已看,無。修補沒有把新的自由文字帶進派工詞或 hook 附加段。
- **讀寫與執行越界**:已看,無。新增的只是路徑字串比對與行程內快取。對分檔做的幾種私鑰與權杖樣式搜尋,看到的命中是秘密掃描測試的假資料。
- **搬移內容**:`suite_split.py verify --before e16a76a6` 通過(8421 個頂層單位相同,5268 支測試先後相同,142 個分檔)。
- **併發類檢核題**:範圍外,不審。

## 固定席

派工詞沒有列出固定席條目,`r2-evidence.json` 的 `items` 是空的,沒有可逐條回答的項目。

我的臨時目錄已用指定的字面指令刪除;repo 內的檔案沒有改動。
