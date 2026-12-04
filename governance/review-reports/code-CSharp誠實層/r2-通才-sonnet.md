severity: minor

鎖檔 `…8fac826a….json.warming` 已不存在,我沒有刪任何鎖。

1. 計劃內部矛盾:merge-base 等於 HEAD 那條放行早退,一處寫「照樣會算」,另一處寫「不算」
severity: minor
blocking: 否
引句:「這樣取不到 HEAD、merge-base 等於 HEAD、算不出 merge-base、新分支首推換不到起點、pitfalls 失敗這幾條放行早退都照樣會算。」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/CSharp誠實層_沒檢查要講_計劃.md:66`(「算在單一出口」那條,修補沒動)、同檔「三格共用一個範圍」條(修補新寫:「推主線本身、merge-base 就是 HEAD 那條放行早退沒有本分支自己的改動,不算、不印」)、同檔〈合約候選〉(「含所有放行早退路徑」,修補沒動)、`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md` 的 WHY(「放行早退有五條路,算在中途會漏印」,沒更新)。
失敗場景:程式是 `scripts/lumos:86814` 的 `kg.on_ok = None`,實測行為是「不算」。但計劃與合約候選仍說「所有放行早退都算」。後人照合約候選實作會把這行拿掉,主線上 `merge-base == HEAD` 又會印「提醒:沒看的檔算不出來(git 讀不到)」。`t_honest_unseen_step_edges` 會抓到(我拿掉那行,該測試紅,輸出「提醒:沒看的檔算不出來(git 讀不到)」),所以只是文件風險。
歸因:有證據的修復回歸(兩處說法都是本輪修補後並存)。
兩版查證:修前 `git -C /Users/enzo/harness/lumos-csharp-port show 51c9ab21e1d3cdcd13588bf8c41089596c1dbbfb:scripts/lumos | grep -n "kg.on_ok = None"` 無命中;修後 `grep -n "kg.on_ok = None" scripts/lumos` 命中 86814。

2. 計劃的函式簽名與資料來源描述已過時
severity: minor
blocking: 否
引句:「- **終點檔案清單**:範圍終點的 `git ls-tree -r --name-only -z`,跟改動清單共用同一個截止時間。」
佐證 file: `scripts/lumos:86462`(`_unseen_prep` 改走 `_nodehome_list`,即 `ls-tree -r -z --full-tree`,不是 `--name-only`)、`scripts/lumos:86492`(`_unseen_files` 多了選填 `memo`,回傳多了 `skip_dirs` 鍵)。
失敗場景:計劃〈範圍 1〉仍寫簽名 `_unseen_files(rr, rng, seen_exts, mode, deadline)` 與回 `{"files","error"}`,〈用詞〉仍寫 `--name-only`。照計劃寫的呼叫端或替身會漏掉 `skip_dirs`。例如 `_unseen_choice_cell(res)` 靠 `res["skip_dirs"]`,沒有它選擇點會忽略 `choice.skip_dirs`。同時 `t_honest_code_loop_ok_names_unseen` 把相等斷言放寬成 `.get`,不再抓多出的鍵。
歸因:有證據的修復回歸。
兩版查證:修前 `show 51c9ab21…:scripts/lumos` 的 `_unseen_files` 簽名無 `memo`、回傳無 `skip_dirs`;修後兩者都有。

3. `_unseen_choice_lines(res, rr)` 的 `rr` 變成死參數
severity: minor
blocking: 否
引句:「def _unseen_choice_lines(res, rr):」
佐證 file: `scripts/lumos:81772`(呼叫端仍傳 `rr`)。
失敗場景:本輪把 skip_dirs 改從 `res` 取,函式本體不再用 `rr`,簽名與呼叫端卻沒跟著改。後人會以為這函式還會讀工作目錄設定,或誤以為需要傳對的 repo。沒有行為錯誤。
歸因:有證據的修復回歸。
兩版查證:修前 `_unseen_choice_lines` 呼叫 `_unseen_choice_cell(rr, res["files"])`,`rr` 有用;修後該行是 `_unseen_choice_cell(res)`,`rr` 無引用。

4. 兩處修補內容沒有測試釘住,我改壞後 `-k t_honest_test_guard` 仍全綠
severity: minor
blocking: 否
引句:「more = [f"  另 {len(fs) - _UNSEEN_LIST_MAX} 支"] if len(fs) > _UNSEEN_LIST_MAX else []」
佐證 file: `scripts/lumos:58060`(`tpath.endswith(_TG_SRC_EXTS)`)。
失敗場景:
- 上限邊界:`t_honest_test_guard_unseen_list_capped` 只測 25 支(上限加 5)。我把 `>` 改成 `>=` 後,恰好 20 支時會多印一行「另 0 支」,14 支 `t_honest_test_guard*` 仍全過。
- 內嵌測試路徑檢查:修補聲稱「內嵌測試路徑的副檔名檢查也改讀 `_TG_SRC_EXTS`」。我把 `_tg_rb_entry` 還原成字面 `(".kt", ".java")`,同一批測試也照綠。S2 的換常數案例只走 test-guard 的 unseen 路徑,碰不到 `_tg_rb_entry`。
這兩處都不影響現行行為,只是修補宣稱的內容沒有紅燈保護。
歸因:有證據的修復回歸(這兩處都是本輪新增或改動的程式)。
兩版查證:修前 `show 51c9ab21…:scripts/lumos` 無 `_UNSEEN_LIST_MAX`,`_tg_rb_entry` 是字面副檔名;修後各自出現。我在 `/tmp` 的 clone 上改壞並跑 `python3.14 scripts/test_lumos.py -k t_honest_test_guard`,結果 `14 passed, 0 failed`。

---

**三問回答**

1. **原問題修復效果:有行為證據。**
   - `python3.14 scripts/test_lumos.py -k t_honest` 結果 70 passed, 0 failed。
   - 我拿掉 `kg.on_ok = None` 那行重跑 `-k t_honest_unseen_step_edges`,「推主線本身」那條紅,輸出「提醒:沒看的檔算不出來(git 讀不到)」。可見測試對「沒有本分支改動時不算」真的有牙。
   - 其餘修補項已讀程式、尚未逐條拿掉驗證:
     - 材料只算一次:`_unseen_prep` 由 `memo` 快取,測試用替身計 `_unseen_prep` 呼叫次數為 1。
     - 清單上限 20:`_unseen_guard_lines` 加「另 N 支」,`--json` 走 `unseen["files"]` 不截。
     - 全域 `_UNSEEN_MEMO` 已移除,沒有殘留引用(grep 已確認)。
2. **修補處的正常、錯誤與相鄰路徑:仍成立。**
   - `_unseen_decl` 回 `None` 時 `memo["decl"]` 為 `None`,`_unseen_files` 回 `None`,與修前語意一致。
   - 逾時、`_nodehome_list` 失敗、例外三條路徑都回 error。
   - choice-points 與 test-guard 呼叫端不傳 `memo`,各自獨立運作。
   - 新增告警閘 off 或 `lint_new` 為 `None` 時不算那格,測試涵蓋。
   - 其他放行早退(取不到 HEAD、新分支換不到起點、pitfalls 失敗)仍走 `fin` 的收尾掛勾。
   - 未發現被弄壞的呼叫端。
3. **新發現案例在修前與修後的結果。**
   - finding 1:修前沒有 `kg.on_ok = None`,merge-base 等於 HEAD 時會印「算不出來(git 讀不到)」,這是修補要消除的行為;修後程式不印,但計劃文字互相矛盾。
   - finding 2、3:修前沒有對應的過時描述與死參數,修後出現。
   - finding 4:修前沒有這兩處,修後新增且無測試釘住。
   - 以上四條都不是上輪就存在的漏查。

**未驗範圍**
- 沒有跑 `pre-push` 掛鉤的實際轉印(`t_honest_prepush_filter_passes_unchecked` 在 `-k t_honest` 內通過)。
- 沒有對大型 repo 做效能與記憶體量測。
- 沒有逐項拿掉 off 判斷、「只算一次」做變異。
- 固定席(impact 節點)只讀了清單,沒有逐條判定;lens 的「這次新增的殘留」那題算不出來(時間預算用完),我沒有可答的內容。

總結:最高 minor,共 4 條,blocking 0 條
