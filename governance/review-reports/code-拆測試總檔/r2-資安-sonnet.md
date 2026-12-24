severity: minor

## F1 消費專案裡 `governance/anchors/` 底下的程式會被當成簿記,代碼審分級掉到最輕
severity: minor
blocking: 否
依據: ③非刻意、一步就能繞過的守衛
引句:「_BOOKKEEPING_DIRS = ("docs/.ledger/", _ANCHOR_DIR_REL + "/", "governance/code-loop/",」

`_BOOKKEEPING_DIRS` 不分是不是工具鏈 repo,一律把 `governance/anchors/` 當紀錄資料夾。同一批改動的 `_anchor_is_split` 卻特別考慮了「消費專案剛好自己有同名資料夾」,只認工具鏈 repo。
file: `scripts/lumos:52801`

攻擊路徑:
- **誰**:照常操作的使用者或 AI。
- **從哪**:消費專案裡本來就有 `governance/anchors/` 放程式,編輯其中一支檔。
- **送什麼**:一般的程式改動。
- **拿到什麼**:代碼審分級把這支檔當成不是程式,該派的單人審查員不派了。

重現:開臨時 repo,對 `<資料夾>/pay.py` 加一行 `subprocess.run("rm "+u, shell=True)`,再跑 `lumos pitfalls --diff HEAD~1..HEAD`。

| 檔案位置 | 7788f796(主線舊版) | 3f5c3539(修前) | 646ff807(修後) |
|---|---|---|---|
| `governance/anchors/pay.py` | `tier: standard` | `tier: light(改動裡沒有程式檔…)` | `tier: light(改動裡沒有程式檔…)` |
| `governance/other/pay.py`(對照) | `tier: standard` | `tier: standard` | `tier: standard` |

歸因:有證據的原有漏查。這個分支引入,修前版已經如此,不是這次修補造成的;兩版用上表同一個案例查證。

代碼審留痕失效那幾處也讀同一份名單,我只讀了程式,沒有實跑。這個洞要消費專案剛好用同一個路徑放程式才踩得到,所以列最低一級。建議比照 `_anchor_is_split`,這個前綴只在工具鏈 repo 算簿記。

## 逐類結果

- **①提示注入**:已看,無可利用的路徑。
  - 分檔檔名受 `test_[a-z0-9_]+\.py` 限制。
  - 一檔一份模式的驗簽與核可輸出,檔名會跳脫控制字元。
  - `--new-file` 主題名有正規式限制。
  - CI 新增的「每支結果」是單行 JSON,前面有固定字首。
- **②讀寫與執行越界**:已看,照平常操作無。
  - 舊清單裡的絕對路徑與 `..` 會被略過,寫簽章前另外檢查一次。
  - `merge_replay.py` 改成從腳本自己的位置匯入 `suite_split`。
  - `suite_split` 從自己旁邊載入 `lumos`。
  - CI 的 `BEFORE` 走環境變數且有加引號。
  - 整份快照掃過常見的金鑰、權杖、信箱樣式,沒看到命中。
  - `suite_split.py` 的 `_write_all` 寫檔會跟著捷徑走。要主線本身提交一個捷徑分檔才踩得到,屬刻意偽造,不列發現。
- **③守衛繞過**:F1。
- **併發類檢核題**:範圍外,誤報。

## 三問

跑法:`git clone --shared` 後逐支跑 `-k`。「修前」是只把 `scripts/lumos` 換回 3f5c3539、測試檔留修後版。環境裡沒有 `LUMOS_SKIP_*`。

**① 原問題的修復效果有何行為證據**

| 案例 | 修前 | 修後 | 判定 |
|---|---|---|---|
| `t_tsplit_parts_force_split` | 2 過 1 紅 | 3 過 0 紅 | 單檔清單配分檔現在會擋,已修復 |
| `t_tsplit_small_change_judge` | 「刪掉分檔」「改名搬走」兩條紅 | 4 過 0 紅 | 已修復 |
| `t_tsplit_old_list_bad_names` | 例外 `embedded null character in path` | 5 過 0 紅 | 修後行為成立 |

第三案的修前版在空字元那裡就中斷。所以「修前會寫到資料夾外」與「修前不跳脫控制字元」這兩點,我沒有分開重現,留**未判定**。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**
- 正常路徑:上表第二案的「不相干的檔不點名」、第一案的「沒有分檔時單檔清單照舊驗得過」,修後都綠。
- 只讀程式、沒實跑:`_write_all` 中途失敗的還原、推送掛鉤在 `git status` 失敗時擋下、CI 步驟。這些判**未判定**。
- 順手看到、不屬資安:`scripts/hooks/pre-push` 在 `git status` 失敗時,記完擋下後把 `_BASELINE_DIRTY` 清空,接著落到 `elif`,又記一筆 anchor-baseline「passed」。推送仍會擋,但帳面自相矛盾,請轉給一般審查席。這是讀程式得出的,沒實跑。

**③ 新發現的同一案例修前、修後結果**:見 F1 的表,兩版都是 `tier: light`。

未驗範圍:沒跑全套,沒跑推送掛鉤與 CI;`suite_split` 的 carry 與 split 沒有另造案例。不下「整體無回歸」的保證。

我的臨時目錄已用指定的字面指令刪掉,repo 沒有改動。

## 固定席

- **Issues/code-loop守衛main-direct盲區**:這次推送掛鉤只改簽章提示與「簽名檔有沒有提交」那段,沒看到動到 main 直推的代碼審判定。
- **Systems/anchor-integrity**:一檔一份模式下,缺簽、指紋不符、缺檔、簽章消失、指路檔被改都會擋,我是讀程式確認的。分檔強制走一檔一份那條有上表的行為證據。
- **Systems/lumos-cli-lifecycle(re-inject 只改標記之間)**:改動裡沒看到動 `_reinject_compute` 的邏輯。安裝流程改的是測試總檔改用單檔包寫入。沒有重跑綁定測試。
- **Systems/測試執行器**:分檔載入拒收捷徑、子資料夾與不合格檔名,同名函式或類別會停下。只讀程式。
- **Systems/bound-tests-gate**:沒看到放寬紅、懸空、證不出跑過的擋下條件。沒有重跑綁定測試。
- **Systems/guard-kill(離開碼優先序、`--json` 一行)**:我看到的 `cmd_guard_kill` 差異是「測試沒跑成記 error」。我比的基底是本地 `origin/main` 的分岔點,這段不在審材的改動主題內,看起來是接主線帶進來的。優先序與 JSON 輸出沒有重跑。
- **Systems/lumos-cli-read(search 預設排除 superseded)**:差異的增刪行裡沒有 `superseded`,沒動到。
- **Systems/pitfalls-code-loop**:簿記名單多了 `governance/anchors/`,影響見 F1。
- **新增殘留逐條回答**:沒有。`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在比較範圍內沒有差異,新增的 `docs/.ledger` 分段列裡也沒有 `residual` 字樣。所以沒有換編號重問,也沒有第二代理身分要核對。
- **表態記錄**:併發、外呼、事件迴圈那幾題在本席範圍外。熱路徑那題沒有驗。
