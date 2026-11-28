severity: clean

# 資安審查 r1(S 席)

範圍:`r1-snapshot.patch` 整份,重點是 `scripts/lumos` 與 `scripts/test_lumos.py` 的新增行。

## 逐類結果

**① 提示注入:已看,無。**
- 被移出的測試名來自結果檔,有兩條出路。
  - 印到標準錯誤那條走 `_kill_esc`(`"、".join(_kill_esc(x) for x in out[:10])`),控制字元、雙向覆寫、零寬字元都會被換成可見的跳脫碼。
  - 寫進治理帳 `merge_isolated.names` 那條沒跳脫,但帳是 JSON 編碼,名字只是字串值。名字出自被量測專案自己的測試碼,不是外部可控輸入。
  - 這條要被利用,得有人能改被審專案的測試名,並且 `cmd_gov` 把這欄原文印進給 AI 的文字。我沒在 diff 看到這個顯示路徑。`cmd_gov` 只多讀一欄,型別限制成 dict。攻擊者、入口、送什麼都有,但「拿到什麼」寫不出來,所以只算推論,不列 finding。
- 新增的席報告、intake、dispatch 檔是既有卷證慣例,沒有新的自由文字進派工詞。

**② 讀寫與執行越界:已看,無。**
- 新增的程式沒有新的檔案寫入、路徑拼接或 `shell=True`。
- 移出重跑沿用既有的 `_kill_merge_base_run`,指令由 `_choice_merge_cmd(c.run_cmd, sh, lane, nf, init=init)` 組出,還是同一條組指令路徑。多出來的只有 `lane` 子集,名單來自 `lane` 本身,不是結果檔的字串。`bad` 只用來過濾 `lane`(`[m for m in lane if m not in bad]`),結果檔裡的外來名字進不了指令。
- `stray` 非空時不重跑,所以對不到合併道的名字也進不了指令。
- `init`(事件初始化腳本)路徑沒有變,不帶腳本重跑時傳 `None`。
- 在 diff 的新增行裡,我 grep 過網路下載、環境變數覆寫、密鑰、信箱、`PYTHONPATH`、`LUMOS_SKIP_*`、`rmtree`、`unlink`、`chmod`,沒有命中。唯一命中是測試裡的假 token `"3" * 16`,屬測試假資料,不報。
- 新測試用的假 Gradle 鍵 `__mfail_by__` 只在測試假程式裡讀,沒有擴大到真實執行路徑。我沒有逐行讀 `scripts/test_lumos.py`,只對它的新增行做了上述 grep。

**③ 非刻意、一步就能繞過的守衛:已看,無。**
- 補跑認定改成「單支基準綠、卻不在合併道 lane 裡」(`_kill_merge_emit` 的 `method not in in_lane`),不讀會被截成 20 支的 `mg.isolated`。名單長時不會把沒跑過的測試記成存活,這點比計劃原寫法安全。
- 停止訊號:移出重跑前呼叫 `c.hk.between()`,Ctrl-C 或時限到會丟 `_KillHalt`,不會誤記存活。重跑本身在 `_kill_merge_base_run` 裡也會看 `mg.interrupted`。
- `mg.isolated` 只在移出重跑通過、確定合併時才寫入。沒有「帳上寫有移出、實際沒合併」的半成品狀態,所以不會有一步被誤導的帳。
- 事件初始化腳本被拒(`init_no_res`)的記帳改成出口統一判。移出後才通過時也會記 `mg.init_off`,所以之後依覆蓋選子集重組指令時,不會帶回被拒的腳本。
- 正確性或行為層的疑點(例如補跑殺掉卻記成 merged)不屬資安鏡頭,交別席。我只確認了 `_kill_merge_screen` 有補跑列時不加進 `mg.survived`。

## 表態記錄的對照

`py-external` 寫「唯一外部呼叫是本機子程序、已帶逾時」。這與 diff 相符,新增的重跑最多 `_CHOICE_MERGE_ISOLATE_ROUNDS` 次,且每次上限被剩餘總時限夾住。這是資源面,歸別席,不報。

最嚴重:clean
blocking 條數:0
