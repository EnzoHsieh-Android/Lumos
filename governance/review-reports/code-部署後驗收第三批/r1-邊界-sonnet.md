severity: minor

審查範圍:`r1-code.patch` 三個檔(`deploy-verify-hook.py`、`scripts/lumos`、`merge-claude-settings.py`)。極端輸入我用 `_fb_parse`、`_fb_load`、`_fb_lines`、`_fb_keep` 實跑過,另外對照原始碼讀過。

## Findings

1. `_fb_keep` 遇到型別怪的叢集補記會丟 TypeError,整個收工判斷被吞成放行(違反本案鏡頭 4「不丟例外」)
   - 位置:`deploy-verify-hook.py` 的 `_fb_keep`,會在 `_problems` 之前跑。
   - 場景:`via: "cluster"` 的待驗收裡,`context` 是 list,或 `deployments` 內含 list(手改或壞行)。
   - 原因:`seen.get((repo, r.get("context"), ...))` 用 list 當 tuple 元素會丟 TypeError;`n in now` 拿 list 去查 set 也會丟。
   - 後果:`_on_stop` 在 guard 的 swallow 之下回 0,同一批其他合法待驗收也跟著放行。同檔的 `_wanted` 有 `isinstance(n, str)` 保護,這裡漏了。
   - 重現:`_fb_keep([{"id":"x","repo":"/r","ts":1.0,"via":"cluster","namespace":"n","deployments":["a"],"context":["c"]}], {"/r"}, {("/r","c","n"):{"a"}})` 實跑得 `TypeError: cannot use 'tuple' as a dict key (unhashable type: 'list')`。把 `deployments` 改成 `[["a"]]`、`context` 保持字串 `"c"`,得 `TypeError: cannot use 'list' as a set element`。
   - 引句:「names = [n for n in r["deployments"] if n in now]」
severity: minor
   - blocking: 否

2. ⚠ 叢集基準的 `ts` 在未來時,永不判過期,補記又永遠對不到收據(只讀程式推出,未實跑)
   - 位置:`_fb_load` 只驗 `_num(ts)`,`_fb_record` 用 `start - prev["ts"] >= _FB_STALE` 判過期。
   - 場景:`ts` 為 4e12(時鐘被調回、或檔案被改)。
   - 原因:`start - ts` 是負數,永遠小於 7 天,所以不判過期。`_fb_lines` 又把補記的 `ts` 設成這個未來值,而 `_pick` 要求 `c["start_ts"] >= since`,任何收據都不可能滿足。
   - 後果:一有變化就補記出永遠對不到收據的待驗收,只能 `--waive`。`_fb_load` 對未來時刻當合法,我實跑確認它回傳原值。計劃第 92 行寫「不到 7 天」,字面上確實涵蓋未來,所以是計劃本身沒定義,不算程式偏離。
   - 引句:「if prev is None or start - prev["ts"] >= _FB_STALE:」
severity: minor
   - blocking: 否

## 逐項邊界(鏡頭 1、4),已走過、行為符合計劃,不算 finding

- **版本註記**:「0」照記;「007」照記,收據端 `_dv_norm_rev` 同規則,比對一致;21 位數字、負號、全形數字、空字串都得空字串。
- **kubectl 輸出**:空輸出得 `{}`(0 個,讀成功);只有 `\n`、最後一行沒換行、多一個 tab、少一欄都得 `None`(整個目標讀不到)。
- **Deployment 數**:剛好 500 個通過,501 個得 `None`,符合計劃第 87 行。
- **基準檔型別**:基準檔不是 JSON、`targets` 是 list、`deps` 值是三元素、`ts` 是字串,`_fb_load` 全部回 `{}`(當沒有)。
- **剛好 7 天**:`>=` 當過期,符合計劃第 92 行「不到 7 天才比」。
- **目標上限**:剛好 6 個正常;第 7 個起靜默不看,計劃第 233 行已列為接受的漏報。
- **兩個 repo 列同一目標**:只讀一次,結果給兩個 repo 各補記。
- **一行放不下**:單一 253 字元名字在一般路徑下可放入一行。repo 路徑約 2800 字元時 `_fb_lines` 回 `None`,算寫入失敗,基準不前進,符合計劃第 94 行。
- **剩餘預算**:剩 6 秒以下時 `window < 1` 會跳過,記 timeout,不丟例外。
- **cluster_fallback 型別**:字串、數字、null 都是「寫了但不是布林」,鉤子記一筆說明並當成沒開;`lumos` 的 `_dv_validate_checklist` 同樣拒絕,兩邊一致。
- **`--workload`**:重複名字在 `_dv_parse_workloads` 去重,`deploy/` 與 `deployment/` 視為同一種;清單外超過 10 個名字照 `_WORKLOAD_MAX` 分行。
- **`--via-cluster`**:空字串或負數回 rc 2;舊版 lumos 不認旗標的 rc 2 會讓鉤子不帶旗標重記一次。
- **空的會談編號**:消毒後為空時記一筆 error,不丟例外。

## 固定席(圖譜鏡頭)

- 派工詞註明鏡頭計算超時,這次沒附固定席節點,所以沒有逐條節點可答。
- 我自己對照過 `Systems/部署後驗收.md`:「只開兩種不連叢集」與「收工鉤子不連叢集」兩條 WHY 已標被取代,叢集保底的新 WHY 已寫入。這份 diff 沒有破壞該節點宣稱的行為。
- 計劃第 134 行要求同步的筆記文字不在這包程式 diff 裡,本席沒審。

2 條 finding,最高嚴重度 minor,blocking 0 條。
