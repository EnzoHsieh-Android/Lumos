severity: clean

**1. 分層與依賴方向**
- 新碼還在原位:`_codeloop_lint_new_step` 的乾淨分支,`scripts/lumos:91399`。
- 呼叫的是既有入口 `_gate_event_or_warn`(`scripts/lumos:1977`),參數形狀是 `hard=False` 加本機帳分流。這跟同函式 `scripts/lumos:91385` 的鄰居一樣,沒有繞路。
- 本機帳分流照既有的 `_GOV_LOCAL_PAIRS`(`scripts/lumos:1638`、`1642` 已列 `("lint-new", "passed")`)。修補沒動這份名單,也沒另開一條寫帳路徑。
- 測試、筆記只動對照組與 PITFALL,沒碰結構。

**2. 命名與錯誤處理**
- 我 grep 了 `_gate_event_or_warn(`,共約 78 處呼叫,絕大多數把閘名寫成字面,例如 `scripts/lumos:59068` 的 `"room-guard", "passed"`、`61172` 的 `"note-shape"`、`62239` 的 `"note-audit"`。用常數寫的只有 `scripts/lumos:47280` 和 `91385` 兩處,都是 `_LINT_NEW_GATE_NAME`。
- 檔內以字面為主,這行改成字面就是回到多數做法。同函式的 `_gate_failopen(repo_root, "lint-new", …)`(`scripts/lumos:91378`、`91390`)也寫字面。
- 同函式 `scripts/lumos:91385` 還留著常數,所以同函式內是字面與常數並存。
- 理由有寫在行上註解:治理帳分流守衛 `t_gov_split_pairs_drift` 照字面找 `_GOV_LOCAL_PAIRS` 每一組的寫入點。這解釋站得住。
- 鄰居 `91385` 的 kind 是變數,不在 `_GOV_LOCAL_PAIRS` 的 `passed` 組,所以沒有同樣的守衛約束。這是我讀程式碼的判斷。

**3. 第二種做法**
- 沒有新機制。字面閘名本來就是檔內主流,不算第二種做法。
- 兩篇筆記各補一條 PITFALL,格式符合規範:有出處、根因,也有 `[test:]`。
- S36 對照組把 `MongoDB.Bson` 移到「該中」清單,「不該中」改放 `MongoDBX.Bson`,跟本分支前面對 `FrameworkNamespaces` 的改動一致。

不對齊共 0 條,其中 major 0 條
