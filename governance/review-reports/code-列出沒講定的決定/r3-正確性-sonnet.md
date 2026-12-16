severity: minor

# 第 3 輪代碼審 正確性-sonnet

做法:整份讀完 r3-pack-a.patch,再對照 HEAD(cbfbb13bb)的真程式與 r2-repair.patch。實驗用 2 個臨時 git 專案(只用到 1 個,放在自己那一層),直接載入 `scripts/lumos` 呼叫函式,並用 CLI 走完出材料、收件、重出、回答、再看合成清單。舊版用 `git show 98670ba55982:scripts/lumos` 取出對照。實驗用的目錄已用字面絕對路徑刪除。

## 三問

**① 修補要解的問題真的解了嗎?** 大致解了,只留下一個舊問題(F1)。

- 純改名的檔:`app/ren.kt → app/ren2.kt:只改了檔名`,舊版印的是 `a/app/ren.kt b/app/ren2.kt`。
- 檔名有中文加空白(`app/中文 檔.kt`、`sp ace.kt`)的檔,材料附得進來,`where.file` 核對、收件、回答都通。
- 只刪除的檔(`app/gone.kt`)附舊行,引它的程式那一句收得進來。
- 指紋在「未暫存、`git add`、提交」三個階段都一樣。我拿 CRLF、BOM、沒有結尾換行、尾端空行、純空行、行尾空白的檔、純改名這幾種各跑一次,結果一致。F1 那一種除外。
- 答案檔含壞字元會退件。這條只看了程式,沒有另外跑。
- 不是 UTF-8 的字:已追蹤的檔路徑沒崩,未追蹤的看 F1。

**② 修補處的相鄰路徑還成立嗎?**

- `choice-layer` 收判讀結果:`_choice_layer_json` 與 `_choice_layer_print_part` 的抽出,讀了程式,錯誤訊息文字與舊版逐字相同。多擋壞字元、多接 RecursionError,屬預期。
- 推送前的提醒:`_sd_push_remind` 傳 `{"base": None}`,起點改由 `_sd_stale` 在有 `tip` 時自己算。`tip` 算不出(`_lens_full_sha` 回 None)時,舊版仍用 HEAD 算起點,新版直接印「git 讀不到…(只是提醒,不用重列)」。這只是邊角值,而且只提醒,所以我沒另列為發現。
- 選擇點那份清單:`_sd_merge_asks` 的排序鍵與 `_choice_ask_groups` 都改走 `_ask_rank`,讀程式確認鍵的順序與舊式 `(weak, not risk, -n, -nfiles)` 相同。決定、寫死的值、存活三者平手的先後(0、1、2)也與計劃第 8 點一致。

**★刪掉的條件是不是真的多餘★** 我逐一讀過,判定都是多餘,沒有找到能讓行為不同的輸入。

- `_sd_chunk` 的 `not f["segs"]`:沒有 `---`/`+++` 的區段(純改名、二進位、模式變更、空檔)在 `_notelines_parse_hunks` 裡路徑就是 None,先回了 None。所以 `next(...)` 的 StopIteration 走不到。
- `_sd_changes` 的 `_git_timeout <= 0`:前面兩個 `_lens_git_dl` 在時間用完時已回 None,後面的 `_sd_sums` 也有 `_so_late`。
- `_sd_cover` 的 `if want else -1`:呼叫端早已要求至少 4 個實字。
- `_sd_handed_in`:只是提早讀檔,訊息順序沒變。
- `_sd_record` 的 `old["list"] != lid`:同一個清單編號,`made` 必然相等。
- `_sd_view` 的 `if not rs and not vs` 與 `any(...)`:`open_ +=` 那行的 `if rs else [... for x in vs ...]` 在這兩種情形本來就產生空清單。
- `_sd_view` 的 `tail is False`、`g["rows"]`:tail 為真時 rows 必有。
- `order.get(..., 0)` 改成 `order[...]`:id 要嘛在 rows,要嘛在 plain 且不在 degraded,不會 KeyError。
- `_sd_print_top` 的 `if k in _SO_STATE_ZH`:`_sd_row_ok` 載入時已擋。
- `_sd_merge_asks`:`if d["cover"]` 只是效能;`d is not open_[0]` 的情形,在沒有存活的群組裡只會有一個決定,所以不影響;`bool(a) and` 在 `a` 空時 `not open_` 本來就是 False。

**③ 新發現的案例修前修後各是什麼?** 只有 F1,見下。

## 發現

### F1 未追蹤的讀不了的檔不進指紋,`git add` 之後指紋變、誤印「照舊版列的」
severity: minor
blocking: no
引句:「t, why = _so_read_text(_so_read_worktree(rr, p, budget)) if not _so_late(deadline) else (None, "時間用完")」
依據: repro: 在 feat 分支放一支未追蹤的 `big5.kt`(內容 `// \xa4\xa4\xa4\xe5\nval big5 = 1\n`),出 `--decisions after` 並收一筆,再 `git add -A` 後跑 `lumos spec-origin P_計劃`
```
--- 未暫存
6:沒講定的決定(寫完程式後列的,清單 d9bac488e75b):AI 補的 1 個、講定的 0 個
--- 暫存後
6:沒講定的決定(寫完程式後列的,清單 d9bac488e75b):AI 補的 1 個、講定的 0 個
7:  ⚠ 這份是照舊版列的:列完之後程式又改過
```
- 輸入:未追蹤的程式或設定檔,`_so_read_text` 讀不了(不是 UTF-8、單檔超過行數或行長上限、超過讀檔上限)。
- 走到:`_sd_changes` 把它放進 `skipped`,既不進 `fresh`,也不進 `sums`。`git add` 之後它變成 tracked 的新檔,進 `git diff`,於是進 `sums`。
- 結果:`_sd_changes(...)["sha"]` 在暫存前後不同。`git add` 前 `b432b8f1…`,之後 `864ff32c…`;拿掉 `big5.kt` 兩個階段都是 `b432b8f1…`,證實就是這支檔造成。
- 後果:提示印「照舊版列的」。推送前的提醒也跟著多印一句。只是提示,不影響擋不擋,所以只算 minor。計劃〈範圍〉6 說的是「只是照舊版列的就只講一句」,但這裡不是真的改過程式。
- 歸因:原本就有。修前版同一個專案跑出的指紋,暫存前 `43738744…`、暫存後 `ed22c91c…`,同樣不一致,不是這次修補造成。

## 固定席

- `Systems/lumos-cli-read.md`(search 預設排除 superseded 的 INVARIANT):這份改動沒動 `search`,不受影響。
- `Systems/guard-kill.md`(guard kill 的 rc 優先序與 `--json` 純度):這份改動沒動 guard kill,不受影響。
- `Systems/bound-tests-gate.md`(code-loop check 逐支真跑合約綁的測試):這份改動沒動這道閘,不受影響。新增的 20 支 `t_spec_decisions_*` 若被綁進合約才會被跑。
- `Systems/design-loop.md`(處置閘第五步要求審材是 `.md` 計劃):這份改動沒動處置閘,不受影響。
- `Systems/lumos-cli-lifecycle.md`(re-inject 保留 sentinel 之外的內容):不受影響。
- `Systems/測試假綠形態.md`(還原翻紅釘要配前置斷言):不受影響。新測試是否合乎這條,是寫測試的人的事,不在這份 diff 的程式行為裡。
- `Systems/pitfalls-code-loop.md`、`Systems/loop-convergence-recording.md`:只列名,沒有合約行。這份改動動了 `scripts/lumos` 的推送前提醒與選擇點區段,沒碰它們管的 pitfalls 與迴圈收斂記錄函式,我判斷不受影響。
- 其餘「超出上限、只列名」的節點(含 `規格閘不把不做節的詞算進風險_計劃`、`Systems/測試執行器`、`Systems/canary-audit` 等):我沒有讀它們的內文,只能憑名稱判斷。除了 `Systems/規格閘` 與 `Systems/細節出處檢查`(這份改動自己寫了這兩篇)之外,沒有看到與它們直接相關的改動。
- 機器附加的「新增殘留」那一段是時間預算用完的提示,不是這份改動造成的,我沒有回答它的逐條問題。

總結最高等級:minor。程式行為的錯誤只有 F1 一條,而且只多印一句提示、不影響任何一道檢查。
