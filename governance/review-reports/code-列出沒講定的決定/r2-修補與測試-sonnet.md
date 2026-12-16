severity: major

## 三問

①修補要解的問題(列完清單後改名的檔被誤報成又改過)解了嗎?
- 解了。我拿 10 種情況比對修前(`01d8a6b1b76f`)與修後(`98670ba55`)的指紋,算「暫存前」和「暫存後」是否相同。
- 純改名、改名又改內容、改名加沒追蹤的檔、改名兩支、內容相同的兩支只改名、改名又搬資料夾,修前全部不同,修後全部相同。
- 其餘四種(複製、`.txt` 改成 `.kt`、空檔改名、`diff.renames=copies/true/false`)兩版都相同。
- 殘留:暫存後純改名的材料仍是空的,見 F4。

②修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?
- 抽成共用的三支(`_so_flat`、`_choice_layer_json`、`_choice_layer_print_part`)逐字比對,輸出字面與回傳碼沒變,錯誤訊息也一樣。
- `choice-layer --part` 的錯誤句型沒變,但沒有測試守「重跑」那句,見 F5。
- 收判讀結果的路徑沒壞。`_choice_layer_list` 的讀檔失敗仍回 `(None, None)`。`_sd_record` 新增的 `_choice_layer_prune` 只清超過 14 天的檔。
- `merge` 沒存活時(`decs` 為空)給 `None`,走原路。有決定時,門檻的 `first` 條件和修前的 `said != as_is` 等價。這一條的測試是漏的,見 F2。
- 推送閘那份清單沒有變動,`push_unchanged` 單獨跑通過。
- 但新測試會污染同進程後面的選擇點測試,見 F1。

③新發現的同一個案例,修前修後各是什麼結果?
- F1:修前 `-k spec_decisions` 為 155 passed、0 failed;修後同一組合為 157 passed、9 failed。
- F3:修前一個 6000 檔的整個資料夾改名,耗時 0.96 秒、記憶體 54 MB;修後 6.2 秒、1014 MB。
- F2、F4、F5 是修補沒補到的缺口,修前也有。

### F1 新測試把 `_ns_diff` 換成假的卻沒還原,同進程後面的選擇點測試全紅
severity: major
blocking: yes
引句:「m._ns_diff = lambda rr, *args, dead=dead, **kw: None if dead(args) else real(rr, *args, **kw) + b"\nrename from x\n"」
依據: repro: `python3.14 scripts/test_lumos.py --serial --suite keys --keys t_spec_decisions_after_material,t_spec_decisions_choice_points_no_survivor`
```
  ✗ 列決定 S11 沒有存活也列決定  擋下:git 讀不到這次的程式改動(或時間用完),這次出不了材料
  ✗ t_spec_decisions_choice_points_no_survivor EXCEPTION: [Errno 2] No such file or directory: '.../governance/spec-decisions/選擇_計劃.after.json'
16 passed, 2 failed
```
- 輸入:`t_spec_decisions_after_material` 新增的 `for name, dead in (...)` 迴圈。它對 `_load_lumos_inproc()` 這個單例的 `m._ns_diff` 賦值,`finally` 只做 `rmtree`,沒有還原。
- 後果:迴圈最後一輪留下的假函式會回「真輸出加 `\nrename from x`」,並在帶 `--no-renames` 時回 `None`。
- 後面的 `_cpl_cli` 是行程內跑 lumos,共用同一個單例。`_sd_changes` 讀到假的改名標記,就再問一次 `--no-renames`,拿到 `None`,於是「git 讀不到這次的程式改動」。
- 實際結果:
  - 我跑 `-k spec_decisions` 預設切片,修後版 9 支紅:`choice_points` 6 條斷言加例外、`choice_points_no_survivor` 2 條、`push_unchanged` 1 條。
  - 同一組合在修前版是 155 passed、0 failed。
  - 這幾支單獨跑都綠(共 19 個斷言)。
- 這支測試落進同一片的時候,CI 與推送前閘會時紅時綠。
- 歸因:修補造成的。
- 修前版驗證:`01d8a6b1b76f` 沒有這支假函式,全綠。

### F2 〈人說過不要這樣〉在沒有存活時照印,這個條件改壞測試照綠
severity: major
blocking: yes
引句:「if not (rows or sp["asks"] or first):」
依據: repro: 在複本把 `if not (rows or sp["asks"] or first):` 改成 `if not (rows or sp["asks"]):`,再跑 `python3.14 scripts/test_lumos.py --serial --suite keys --keys t_spec_decisions_choice_points,t_spec_decisions_choice_points_no_survivor`
```
19 passed, 0 failed
```
- 被守的是驗收條款:計劃第 53 行「人說過不要這樣……自成一段全部列出」,與第 108 行「一個存活都沒有時這一段照印」。
- 缺口:`first`(也就是〈人說過不要這樣〉那段)單獨撐起輸出的情況沒有案例。
  - `no_survivor` 只測「決定還沒答」和「答過照這樣」,兩者都不產生 `first`。
  - 「不要這樣」那條案例有 3 個存活,`rows` 本來就不空。
- 改壞後,人說「不要這樣」、而程式還是那樣、且當次沒有任何存活時,整段被吞掉,但沒有測試紅。
- 修前的守衛是 `any(d["said"] != "as_is" ...)`,會印出這種情況。修補把守衛改寫成新條件,卻沒補對應案例。
- 歸因:修補造成的(守衛由修補改寫,補的測試漏掉這個分支)。
- 修前版驗證:修前守衛會印;修前沒有測試守這個分支。

### F3 整個資料夾改名時,指紋多算一次完整差異,記憶體約 19 倍
severity: minor
blocking: no
引句:「whole = diff("--no-renames") if raw and b"\nrename from " in raw else raw」
依據: repro: 在 git 倉庫建 6000 支各 300 行的 `.kt`,用 `git mv src dst` 加 `git add -A`,對 `_sd_changes(rr, "main", ...)` 計時並量最大記憶體
```
old sec 0.96 files 0 rss MB 54
new sec 6.2 files 0 rss MB 1014
```
- 改名一出現就多跑一次 `-U8` 差異,而且 `_sd_split(whole)` 沒有檢查時限也沒有大小預算。
- 6000 支檔的改名,耗時約 6.5 倍、記憶體約 19 倍;1500 支檔時為 1.71 秒、674 MB。
- `_SO_BUDGET` 是 15 秒,再大一倍就逼近上限。到時 `_sd_changes` 回 `None`,使用者看到「git 讀不到」。
- 歸因:修補造成的。
- 修前版驗證:改名被折成一筆,0.96 秒、54 MB。

### F4 暫存後純改名時,指紋算進去了,材料卻說「程式還沒有改動」
severity: minor
blocking: no
引句:「改名的檔一律當成刪一支、加一支」
依據: repro: 同 F3 的作法,對一個 20 行、純 `git mv` 加 `git add` 的檔,看 `_sd_changes` 回傳的 `files`
```
new pure_rename: same=True files_unstaged=['a.kt', 'b.kt'] files_staged=[] skipped_s=['a/a.kt b/b.kt']
```
- 指紋改成把改名當刪加之後,`sha` 已經含這筆改名,但 `files` 還是依改名感知的差異切,純改名會被丟進 `skipped`。
- 暫存後出 `--decisions after`,只有純改名的話會說「程式還沒有改動(有 N 支……附不了)」。
- `skipped` 的檔名顯示成 `a/a.kt b/b.kt` 這種兩個路徑連在一起的字串。
- 修前版同樣 `files=[]`,所以不是新壞掉,只是修補只對齊了指紋、沒對齊材料。
- 歸因:原本就有。

### F5 `choice-layer --part` 的「重跑」提示沒有測試守
severity: minor
blocking: no
引句:「f"第 {n} 份:{why}(共 {len(lst['parts'])} 份){again}"」
依據: repro: 在複本把 `{again}` 拿掉,再跑 `python3.14 scripts/test_lumos.py --serial -k choice_layer_part`
```
9 passed, 0 failed
```
- 字面與修前一致,不影響行為。
- 測試全文沒有任何一處斷言「重跑 `lumos choice-layer --template`」,所以日後誰把共用函式的 `again` 弄丟,不會有人發現。
- 歸因:修補造成的。

### 測試改壞驗證與穩定性(沒報成發現)
- 我在複本逐項改壞再跑,其餘新補的測試都會紅,沒有照綠的:

| 改壞 | 結果 |
|---|---|
| 拿掉 `--no-renames` 那一段 | `stale` 紅 |
| `_SD_CODE_MIN` 4 改 3 | `record_checks` 紅 |
| `-U8` 改 `-U7` | `after_material` 紅 |
| 拿掉 `_sd_record` 的 prune | `before_material` 紅 |
| `_choice_layer_work(rr, sub)` 的 `sub` 拿掉 | `before_material` 紅 |
| 拿掉 `沒有存活` 字樣 | `no_survivor` 紅 |
| 不印舊程式出現過的符號那段 | `degraded` 紅 |
| 舊程式出現過的符號不去重 | `degraded` 紅 |
| 提醒拿掉 `rep["claims"]` 條件 | `reminder` 紅 |

- 機器忙時:我同時開 4 片時有 9 支紅,原因就是 F1,不是逾時。單獨跑都綠。
- 新加的時限測試用 `_so_deadline() - 10_000` 做過期,正面那一支用的是真實的 15 秒預算,小倉庫上不會逼近。

## 固定席

- `lumos-cli-read.md`(`search` 預設排除 superseded)、`guard-kill.md`、`pitfalls-code-loop.md`、`loop-convergence-recording.md`、`lumos-cli-lifecycle.md`、`reversibility-governance-ledger.md`、`lumos-deinit.md`:這份改動只動 `spec-origin` 的決定區段、`choice-points` 整理文字、choice-layer 的材料讀取與測試,碰不到這些節點管的行為,不受影響。
- `bound-tests-gate.md`、`design-loop.md`、`canary-audit.md`、`judge-severity-gate.md`、`check-t-sentinel.md`、`check-r-guard.md`、`cochange-guard.md`:規格閘與推送前多印的提醒只加行,不改過不過;受影響的只有 `t_spec_decisions_*` 測試。F1 的測試污染若進到 `--suite keys` 的推送前預跑,綁定測試檢查會時紅時綠,所以間接受影響。
- `測試假綠形態.md`、`test-quality-handbook.md`、`測試執行器.md`:F1(未還原的假函式)與 F2(守衛條件改壞照綠)都屬這兩類假綠形態,直接相關;執行器的預設切片是 F1 發作的條件。
- `lumos-refcheck.md`、`節點範圍與索引守衛.md`、`doctor-irreversible-hint.md`、`arch-alignment-lens.md`、`授權與歸屬.md`、`slim-get-一行安裝.md`、`slim-install-安裝器.md`、`slim-uninstall-一行卸載.md`、`core-invariant-baseline.md`:只列名、與這份改動無關,不受影響。
- 各 `Projects/*_計劃.md`(列出的 14 篇):這份改動不改它們的內容或邏輯。
- 註:`Projects/列出沒講定的決定_計劃.md` 不在固定席清單內,但 F2 引的第 53 行與第 108 行出自它。

最高等級:major(F1、F2 兩條 blocking)。

我留下的暫存已清掉:我的 `/tmp/lumos-seat-work/code-列出沒講定的決定/修補與測試-sonnet` 整個刪了,另有兩個已知的 `gctl-run-*` 現場也刪了。我的紅燈跑法另外還可能留下少數 `gctl-run-*` 現場,混在別席的目錄裡分不出來,所以沒有刪。
