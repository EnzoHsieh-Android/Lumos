severity: minor

審查對象:`r1-code.patch` 逐 hunk 讀完,並對照 repo 內 `scripts/hooks/claude/deploy-verify-hook.py` 與 `scripts/lumos` 現況。我沒有跑測試,也沒能重現下面兩條。

## 固定席

這次沒附固定席節點。派工詞的 `LUMOS-LENS` 寫明沒有釘到節點,所以沒有逐條要答的合約。

派工詞要我檢查的 `.warming` 鎖,我沒有動它,也沒去判它。審查內容不受影響。

## 逐角度結果

- **逐行與被刪行為:** 沒找到會做出錯行為的洞。
  - `_Recorder._read_capped`、`_kill_group`、`_on_bash` 的訊號處理、舊版 `_record_block` 都搬成模組層共用,不變量都補回了。
  - 補回的包含:限量讀、逾時、`start_new_session` 加 `killpg`、SystemExit(0) 走收尾。
  - `_dv_write_receipt` 的舊呼叫端因為 `revisions=None` 預設仍然相容。
- **跨檔介面:** 兩端對得上。
  - 記帳入口:`--via-cluster` 在鉤子與 `scripts/lumos` 的 argparse、`_dv_record_stop_block`、結束碼 2 退回舊旗標,四處一致。
  - 收據版本:`_dv_norm_rev` 與 `_fb_rev` 規則相同,而且 `_dv_rollout_one` 回的 rev 是註記字串,不會被正規化成空字串。
  - `_listed` 與 `_fallback_of` 共用 `lists[repo]`,同一個快取、同一個形狀,沒有互相污染。
  - `--workload` 與清單的新分支:`only` 是 `_dv_parse_workloads` 剝掉前綴的裸名,跟 `w["deployment"]` 比較沒問題。
  - `state["only"]` 在 `declared=[]` 時走 else 分支,收據的 `workloads` 欄位有寫對。
- **重用:** `_fb_save` 照抄暫存、換名那套,註解已說明沒有可匯入的函式。這是已知取捨,不報。
- **效率:** `_fb_lines` 每放一個名字就重新序列化一次,單一目標最多約 500 個名字,量級可接受。
- **慣例:** 沒有能逐字引出規則又能指出違反行的項目。

## Finding

1. 叢集基準會被「這次沒讀的 repo」修掉,之後那段期間的部署偵測不到
   - 位置:`deploy-verify-hook.py` 的 `_cluster_fallback`。基準用 `new` 重建,只包含這次 `targets` 的 repo。
   - 引句:「這次沒選到的目標不搬過來:等於修剪掉」
   - 失敗情境:同一會談裡兩個 repo 都開了 `cluster_fallback`,A 有叢集基準。
     - 某次收工時事件 cwd 在 B,而 A 沒有待驗收。`on` 只有 B,`new` 沒有 A,`_fb_save` 把整份基準換掉,A 的基準就消失了。
     - 回到 A 的下一次收工被當成「第一次讀」,只寫基準、不比對。這之間叢集上 A 的變動就永遠不會補記。
   - 備註:`on` 為空時不會呼叫 `_cluster_fallback`,所以只有「有另一個開著保底的 repo 在跑」才會修掉。我沒能重現,severity 維持 minor。
severity: minor
   - blocking: 否

2. 叢集基準暫存檔與基準檔沒有清理路徑
   - 位置:`_fb_save` 的 `tempfile.mkstemp`。
   - 引句:「fd, tmp = tempfile.mkstemp(dir=str(d), prefix=sid + ".cluster.", suffix=".tmp")」
   - 失敗情境:
     - 在 `mkstemp` 到 `os.replace` 之間被 SIGKILL 時,`finally` 跑不到,`<sid>.cluster.*.tmp` 永遠留在 `~/.cache/lumos/deploy-verify/`。
     - 每個會談還會多一份最大約 2 MB 的 `<sid>.cluster.json`。
     - 我在 `scripts/lumos` 與各鉤子裡搜 `.pending.jsonl`、`cluster.json`、`deploy-verify` 搭配 prune、clean、unlink,都沒有清理或修剪的程式。待驗收檔本來就有這個狀況,但這批新增的檔會更快長大。
     - 無人看顧的長期機器上,它是慢性累積。
   - 備註:未能重現(純累積性),severity 維持 minor。
severity: minor
   - blocking: 否

已確認不構成問題的疑點:

- `_FB_BASE_MAX` 等於 `_READ_MAX`,所以剛好 2 MiB 的基準讀得回來。
- `_fb_keep` 在讀叢集失敗時保留叢集補記,而且不會把被刪名字的整筆 `deployments` 清成空陣列去觸發 `_whole`(空時整筆丟棄)。
- `_covers`、`_pick` 對「沒有版本註記的 Deployment」的處理:兩邊都記空字串,不會永遠卡死。

總結:最高等級 minor,會擋下的 0 條
