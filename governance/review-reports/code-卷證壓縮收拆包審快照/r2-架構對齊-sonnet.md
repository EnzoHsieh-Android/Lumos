severity: clean

三問都對齊,沒有不對齊的發現。

**重點①:修補有沒有補到。** 有。我在臨時複本改 `_evidence_xz_scope` 裡逐筆比對的迴圈,跑 `-k t_evidence_xz_cmd_rejects_out_of_scope`,結果如下:
- 原樣:28 過 0 紅。
- 改成只取前段(`spec_rows[:1]`):2 紅。
- 改成只取後段(`spec_rows[-1:]`):1 紅。
- 遇到第一筆相符就跳出:行為等同只取前段,沒另外跑。

17d 與 17e 抓只比第一筆,17f 抓只比最後一筆。複本與兩個測試現場已用字面路徑刪掉。

**重點②:有沒有弄壞原案例或讓計劃對不上。** 沒有。
- 測試的前置筆數檢查改成 26,實際造出 26 種,測試跑完全過。
- 計劃 S10 第一欄用「;」數出 26 項,跟測試筆數一致。
- 第三欄的「指紋不同的四種,含三種兩筆裡只有一筆不對」對得上:一筆 64 個 0 的加 17d、17e、17f。
- 修補只動測試、計劃與簽章檔,沒碰 `scripts/lumos`。

**問 1,分層與依賴方向:對齊。**
- 新判斷放在 `_evidence_xz_scope` 內(`scripts/lumos:1685` 起),這支函式本來就收「帳列加快照指紋」的判斷。
- 資料只用已讀好的 `by_loop` 帳列,沒有新增讀帳或讀檔,跟 `_evidence_xz_refs`(`scripts/lumos:1678`)和 `_evidence_xz_ledger` 的分工一致。
- 比對放在「快照指紋只有一種」檢查之後、輪次檢查之前,前後順序合理。

**問 2,命名與錯誤處理:對齊。**
- 回傳形狀沿用 `(None, None, 原因字串)`。
- 拒絕訊息沿用同函式原有的「迴圈 {lp} 有一列只用 spec_path 引用它、…」句型。
- 帳欄位用 `isinstance(r.get("result_sha256"), str)` 檢查,跟 `scripts/lumos:22550` 的 `not isinstance(last[k], str)` 同一種寫法。
- 檔內其他讀 `result_sha256` 的地方(`scripts/lumos:1491`、`18186`、`18275`)是別的用途,沒有可對照的判斷。

**問 3,第二種做法:沒有。**
- 比指紋用字串相等,跟同函式比 `snapshot_sha256` 的做法一樣,沒有另一套雜湊或讀帳辦法。
- 測試造帳用既有的 `_evx_append`、`_evx_loop`、`_evx_sha`、`_evx_cmd`(`scripts/test_lumos.py:55108`、`55133`、`55142`、`55203`),沒有另寫造帳小工具。
- 新測試 `t_evidence_xz_cmd_split_pack_spec_rows_accepted` 也用同一組小工具。

不對齊共 0 條,其中 major 0 條。

最高等級:clean
