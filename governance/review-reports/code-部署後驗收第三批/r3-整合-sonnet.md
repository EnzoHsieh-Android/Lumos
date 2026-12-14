severity: minor

審查結果:**沒找到會擋下的問題**。有兩條 minor。獨立查證、不引用前兩輪席報告。我先講我怎麼驗的:先在 clone 改壞鉤子跑測試,再把修前鉤子(5eed1329)搭修後測試各跑一次。

## Findings

### 1. `_fb_fit` 估算偏低,在約 23 位元組的窗口內會誤判「整份不寫」
引句:「over -= len(_fb_dump({k: repos[repo]["targets"].pop(k)}))」

severity: minor
blocking: 否
歸因:有證據的修復回歸(新程式 `_fb_fit` 自己的缺口)。修前同情境本來就整份不寫,所以不算比修前更糟,而是 r2 要修的「基準卡住」在這個窗口內沒修到。

- **成因**:丟一個舊目標時,估算只算目標本身的序列化長度。若那是該 repo 最後一個舊目標,`del repos[repo]` 還會多省約 23 位元組(repo 鍵與 `{"targets": …}` 外殼)。
- **後果**:迴圈結束時若估算仍大於 0,就直接 `return None`,不再重新序列化確認。實際丟光舊目標後已放得下,卻被判整份不寫。
- **claim**:超過上限、只靠丟舊目標就放得下時,一定寫成功。
- **input**:`repos = {"/fresh": 一個 fresh 目標, "/old": 一個舊目標}`,fresh 的 pad 調到總長超過上限 84 到 106 位元組,`fresh={("/fresh","c1\tf")}`。
- **expected**:丟掉 `/old` 後放得下,回傳 body。
- **case_source**:我自己補的邊界案例。呼叫 `_fb_fit` 本身,不經 `_cluster_fallback`;掃描 over=1..299。
- **after(b5415eede)**:over 落在 84 到 106 的 23 個值,`_fb_fit` 回 None,但手算「只剩 fresh」的長度其實 ≤ 上限。其餘值都正確。
- **before(5eed1329)**:沒有 `_fb_fit`,超過上限一律整份不寫,窗口內外結果相同。
- **查證命令**:`python3.14 fit.py`,載入 b5415eede 的鉤子副本、`sys.dont_write_bytecode=True`;輸出 `[84, 85, 86] 23 [106]`。
- **建議修法**:迴圈結束後再 `_fb_dump` 一次判斷,而不是直接回 None。
- **為何只列 minor**:窗口只有 23 位元組(2 MB 內),現實命中率極低。

### 2. 條款句沒涵蓋新綁的行為
引句:「[S2] 當開了叢集保底的專案在一個會談裡第一次收工,鉤子應平行讀合規目標(全部 repo 合計最多 6 個,cwd 的 repo 優先)、寫叢集基準檔、不補記也不擋;清單裡不合字元規則的目標應不被讀」

severity: minor
blocking: 否
歸因:有證據的原有漏查。r1 就已把 sweeps、stdin_null 等綁進 S2,這輪再加 unselected_kept 與 base_size_trim,條款句仍沒寫。

- **現況**:S2 條款句只講「第一次收工、平行讀、寫基準」。這輪綁進來的「沒讀到的目標保留 7 天」「超過 2 MB 先丟最舊的」「這次讀到的就超過才整份不寫」只在預期值表的「補(r2)」和〈做法〉裡。S5 同樣沒寫「收到 SIGTERM 後限時結束」。
- **後果**:`spec-trace` 全綠(17 條都綁了),但條款句與綁定測試之間靠預期值表連接,三個月後只讀條款的人看不到這些行為。
- **before/after**:修補前後都沒補條款句。
- **查證命令**:`python3.14 scripts/lumos spec-trace "Projects/部署後驗收第三批_計劃"`,17 條綁了、懸空 0。

## 其他核對

**測試品質。** 在 clone 改壞鉤子,用 `-k t_deploy_cluster_` 加 `-k t_deploy_spawn_signal` 跑,每個改壞都有對應斷言翻紅(改壞前清了 `__pycache__`):

| 改壞 | 結果 |
|---|---|
| M1 丟最新而非最舊 | `base_size_trim` 的「丟的是最舊的 x0」翻紅 |
| M2 拿掉 finally 裡的 `spawning=False` | `read_kills_children` 的 2 秒斷言翻紅,took=4.82s |
| M3 補收移出 finally | `spawn_signal_window` 的 ValueError 案例翻紅,rc=1 |
| M4 保留時不判過期與未來 | `first_stop_baseline`、`other_repo_kept` 翻紅 |
| M5 `_fb_fit` 連這次讀到的也丟 | `base_size_trim` 兩條翻紅(直接呼叫與整條收工) |
| M6 保留時不判未來 | `other_repo_kept` 翻紅 |
| M8 保留的舊目標覆蓋這次讀到的 | `change_blocks`、`fail_open`、`read_edges` 翻紅 |
| M9 超過上限仍回 body | `base_size_trim` 兩條翻紅 |

- **大小測試走對路徑。** 第一案前置斷言舊基準剛好 `cap-80`,再由這次讀到的目標推過上限,真的走「丟最舊」。第二、三案走「只算這次讀到的就超過」,對應整份不寫。
- **2 秒限時。** 改壞時 4.82s、限 2 秒,餘裕大。機器忙時抖動風險沒有量測。
- **程序死活檢查。** `_dc_alive` 與 `_dc_reap` 沒動,殭屍與 pid 重用的既有風險不是這次修補造成的。

**知識同步。**
- 計劃〈做法〉的「保留與修剪」、大小、預期值表 S2/S5、依據來源三列、實務隱患的資源行,以及守檔筆記叢集保底節,和修後程式行為逐句對得上。
- 原本「修剪沒選到的目標」「最多 6 個目標」這類句子都已改掉,沒有殘留的假句。
- 守檔筆記「主要程式」列了 `_fb_keep`,那是待驗收保留函式,不是基準保留,所以不是假句。它沒列新的 `_fb_carry` 與 `_fb_fit`,屬可補不必補。
- 預期值表 S2(r2)寫「5、3、1 分鐘前」,測試實際是約 5、3.3、1.7 分鐘,只是措辭近似。
- 我沒有開網頁核對依據來源裡的 gatel、cached、vik、fallow-cli 網址,未驗。

**圖譜鏡頭(LUMOS-IMPACT 範圍的固定席筆記)。** 這次沒附固定席筆記(鏡頭計算超時),無法逐條判。能判的部分:
- **不影響第一批的收工比對。**
- **不影響收工 lint 鉤子。** `_STATE` 鍵名改成 `spawning`、`pending`,只是照該鉤子 `_on_sigterm` 的鍵名對齊,沒改它自己。
- **舊名已清乾淨。** 在 scripts 與 docs 內 grep `_SPAWNING`,除了鉤子本身已無殘留引用。

## 三問回答

**① 修復效果的行為證據(修前 5eed1329 對修後 b5415eede,各自實測)。**

| 測試 | 修前 | 修後 |
|---|---|---|
| `unselected_kept` | 兩條紅(第 7 個基準被刪、之後版本變了沒補記) | 綠 |
| `other_repo_kept`(名單內沒選到的保留) | 紅 | 綠 |
| `first_stop_baseline`(8 天前刪、1 分鐘前留) | 紅 | 綠 |
| `base_size_trim` | 紅:基準超過上限整份不寫,時刻停住,且 `_fb_fit` 不存在 | 綠 |
| `spawn_signal_window` 的 ValueError 案例 | 紅,rc=1 並帶 Traceback | 綠 |

- **例外**:`read_kills_children` 新增的 2 秒斷言在修前真程式上也綠(修前 `spawning` 本來就會歸零)。它只對 M2 改壞翻紅,沒有修前真實紅的證據,屬預防性斷言,不是修復證據。

**② 正常、錯誤與相鄰路徑。**
- 讀不到的目標:改由 `_fb_carry` 保留,`fail_open` 與 `read_edges` 綠。
- 補記寫入失敗:仍保留舊內容與舊時刻,`write_fail_keeps_baseline` 綠。
- 名單外 repo 與未來時刻的目標:仍被修剪,`other_repo_kept` 綠。
- 唯一缺口是 Finding 1 的 23 位元組窗口。

**③ 新發現案例的修前修後。** Finding 1 修前整份不寫,修後同窗口內仍整份不寫,其餘大小下修後會寫,所以不是回歸。Finding 2 前後都沒補條款句。

清理:我的 `/tmp/lumos-seat-work/code-部署後驗收第三批/整合-sonnet` 已用字面指令 `rm -rf` 刪除;repo 根沒改過任何檔。

總結:最高等級 minor,會擋下的 0 條
