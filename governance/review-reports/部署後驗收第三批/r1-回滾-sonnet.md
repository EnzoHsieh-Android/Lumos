severity: major

我把這份投稿當成要收拾殘局的人來讀,先看持久狀態與格式,再看新舊混跑與退回。以下 finding 都對照過程式碼。

## 持久狀態與格式清單

| 項目 | 新版寫、舊版讀 | 舊版寫、新版讀 |
|---|---|---|
| 收據 `revisions` | 舊鉤子的 `_read_receipts` 只挑它認的欄位,多的不影響 | 沒版本表的收據對叢集補記不算數。這是設計內的行為 |
| 待驗收的 `via`、`cluster_key`、`revisions`、`scope:named` | 舊鉤子照一般待驗收對收據。見 finding 3 | 不適用 |
| 快照檔 `<會談>.snap.json` | 舊版完全不讀,靠 7 天懶清理收掉 | 不適用 |
| 設定檔 UserPromptSubmit 註冊 | 舊合併腳本只剪指向不存在檔案的註冊,這條永遠留著 | 不適用 |
| 帳的 `extra.via_cluster` | 只增不減,沒有問題 | 不適用 |
| 記帳入口多一個參數 | 見 finding 2 | 見 finding 2 |
| 驗收指令 `--workload` 在清單有列的目標上的語意 | 舊 lumos 會忽略它。見 finding 1 | 不適用 |

## Findings

1. **新鉤子配舊 lumos 混跑時,新增的收據要求永遠達不到,只能放棄**
   - 位置:〈做法〉收工:對收據、〈做法〉清單外服務、〈回退〉。
   - 引句:
     引句:「叢集補記那一組,除了照現有規則要 `start` 時刻不早於快照時刻,還要那張收據的版本表裡,這筆每個名字的版本都等於補記記下的版本」
   - 問題:鉤子和 lumos 不是同一份檔,版本很容易分開。
     - 鉤子是 `install.sh` 或 `lumos init` 用 `copy2` 複製到 `~/.claude/hooks/` 的副本。`scripts/lumos:40531` 的 `_GLOBAL_CLAUDE_HOOKS` 列了 `deploy-verify-hook.py`,`scripts/lumos:40630` 在複製。
     - 鉤子找 lumos 靠 `_trusted_lumos()`:先 `which lumos`,再 `LUMOS_HOME`,再 `~/harness/lumos-toolchain`(`scripts/hooks/claude/deploy-verify-hook.py:507-540`)。
     - 所以「新鉤子加舊 lumos」是常態,不是例外。新鉤子裝好後,本機 main 還沒合併或沒更新,就是這個狀態;這份計劃自己的工作樹也是。
   - 這個狀態下的後果:
     - 舊 `_dv_write_receipt`(`scripts/lumos:48543`)不寫 `revisions`,所以每筆叢集補記都對不到收據。
     - 清單外服務的情形,舊 lumos 在清單有列工作負載時忽略 `--workload`,走照清單驗,寫出 `workloads` 為 null 的整區收據(spec 〈回退〉自己承認這點)。新鉤子要的是「指名收據」,也永遠補不出來。
     - 結果是擋下訊息給出的指令跑完仍然擋,唯一出路是 `--waive`。計劃沒有版本握手、能力偵測,也沒有「lumos 太舊就退成只提醒」的退路。
   - 判準:這是常態路徑,也是回退窗口的必經狀態,擋下訊息會誤導 agent 去跑一條產不出所需收據的指令。
severity: major
   - blocking: 是
   - 佐證:
     - file: `scripts/lumos:48543-48556`(舊收據結構沒有 `revisions`)
     - file: `scripts/lumos:48870-48871`(`workloads=state["only"]`,清單有列時為 null)
     - file: `scripts/lumos:40531`、`scripts/lumos:40630`(鉤子是複製的副本)

2. **記帳入口只講了「舊鉤子配新 lumos」,漏了反方向,新鉤子配舊 lumos 會丟帳**
   - 位置:〈做法〉收工:擋下訊息的最後一句、〈做法〉帳。
   - 引句:
     引句:「擋下事件記帳時多帶這一批裡叢集補記的組數(收工擋下記帳那個入口多收一個數字參數,舊鉤子不帶時當 0)」
   - 問題:
     - spec 只定義了舊鉤子不帶參數、新 lumos 當 0 的方向。
     - 新鉤子在 `_record_block`(`scripts/hooks/claude/deploy-verify-hook.py:1718-1736`)呼叫舊 lumos 時,多帶的新旗標在 `scripts/lumos:100139-100141` 的 `deploy-verify` 子解析器裡不存在。argparse 會 rc 2 退出,鉤子只記存活事件「擋下事件記帳結束碼 2」,擋下事件整筆沒進治理帳。
     - 受影響的不只是帶叢集補記的批,而是所有收工擋下,因為只要鉤子一律多帶參數就全中。計劃沒寫「只在值大於 0 時才帶」。
     - 這會讓 RETIRE-IF 和 REVISIT 2027-03-31 的分母(擋下次數)在混跑期間系統性偏低。
   - 判準:丟的是量測用的帳,不會誤擋或誤放,但會讓 RETIRE-IF 的比例失準,而且處理方式只要一句規格。
severity: minor
   - blocking: 否
   - 佐證:file: `scripts/lumos:100139-100141`、`scripts/lumos:100620-100627`

3. **〈回退〉描述的退回後狀態與實際相反,漏掉中間的新鉤子加舊 lumos 窗口**
   - 位置:〈回退〉第二條。
   - 引句:
     引句:「還原這批的提交之後,已安裝的鉤子副本與設定裡送出提示那一條註冊都會留著」
   - 問題:這句話後面緊接著寫「舊版鉤子對送出提示事件過不了預篩、直接結束」,把留下的鉤子副本當成舊版。實際上留下的是新版:
     - `~/.claude/hooks/deploy-verify-hook.py` 是複製出來的,還原提交只還原原始碼,安裝副本不會跟著變。
     - 安裝副本要等重跑 install 才換回舊版。在那之前就是 finding 1 的新鉤子加舊 lumos。
     - 這個窗口裡,每回合送出提示照樣背景開 kubectl,收工照樣比版本,而且擋下的要求已不可能被滿足。
     - 預期「還原即止血」的人,只能靠逐專案把 `deploy_verify.gate` 設成 off。
   - 第一批〈回退〉(`Projects/部署後驗收_計劃.md:270`)講的是兩階段撤除,把鉤子換成空殼。這批的〈回退〉沒有沿用這個機制,也沒說明為何不用,而且 `_RETIRED_STUB_CLAUDE_HOOKS`(`scripts/lumos:40561`)現在是空的。
   - 另外,即使用空殼,也會連第一批的 PostToolUse、Stop 兩段一起停掉,因為是同一支檔。計劃沒有「只停快照那一段」的開關。
severity: major
   - blocking: 是
   - 佐證:
     - file: `scripts/lumos:40531`
     - file: `scripts/lumos:40558-40565`
     - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:270-273`

4. **補記的待驗收在退回後變成孤兒,清理說明只涵蓋快照檔**
   - 位置:〈實務隱患〉已排除「不可逆」、〈回退〉。
   - 引句:
     引句:「快照檔留在快取目錄,7 天後被清;收據多了版本表欄位,舊版不讀、不影響」
   - 問題:
     - 回退段沒提 `via: cluster` 的待驗收。這些行寫在 `<會談>.pending.jsonl` 裡,舊鉤子的 `_read_pending` 會把它們當一般待驗收。
     - 舊鉤子以 `scope:named` 加 `deployments` 加 `ts` 為快照時刻對收據。舊規則只看 `start >= ts`,舊收據(沒版本表)反而會放行,所以多半是漏擋,不是誤擋。
     - 風險小,但「待驗收快取刪掉就回到沒記過」沒被明確列進收拾步驟。收拾不掉的只剩已寫進版控帳的 `via_cluster` 欄位,那是無害的額外欄位。
   - 判準:只剩殘留的文字說明缺漏,不影響放行與擋下。
severity: minor
   - blocking: 否
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1462-1476`

5. **緊急止血只有逐專案一個開關,沒有全機器的快速路徑**
   - 位置:〈回退〉第一條、〈實務隱患〉守衛面。
   - 引句:
     引句:「誤擋時有放棄指令與專案設定 `deploy_verify.gate=warn|off`」
   - 問題:誤擋大量發生時,例如共用叢集上多個流水線同時部署,觸發面變成「清單列的目標裡任何人在這回合部署」。
     - 止血要逐個消費專案改 `.lumos/config.json`,而且這個檔多半是進版控的。
     - 鉤子裡沒有環境變數或全域旗標能整支停用。grep `environ` 只看到 `KUBECONFIG` 與 `PATH` 的處理。
     - `warn` 並不省成本:快照仍每回合背景讀叢集,收工仍重讀最多 6 次、每次 3 秒,只是不擋。
     - 設定裡那條 UserPromptSubmit 註冊,舊合併腳本的 `_prune_dangling`(`scripts/merge-claude-settings.py:376-408`)剪不掉,因為檔案還在。
   - 緩解的部分:同一批只擋一次、放棄指令存在,所以不是無限擋。
   - 判準:使用者單人、專案數少,手動改是可接受的代價,但〈回退〉應寫明沒有全域開關這件事。
severity: minor
   - blocking: 否
   - 佐證:file: `scripts/merge-claude-settings.py:376-408`

6. **兩個會談跑不同版本時,快照與收據的交互沒寫成案例**
   - 位置:〈實務隱患〉併發。
   - 引句:
     引句:「同一會談送出提示比上一個背景子程序寫完還快時,後寫的那個贏,收工比回合編號、對不上就跳過(漏一次,不誤擋)」
   - 問題:這段只講了同一會談內的併發,沒講跨會談、跨版本。
     - 收據是不分會談共用的(`_read_receipts` 讀 `rcpt.*.json`,按 repo 篩),快照與待驗收是分會談的。
     - 新版會談 A 的叢集補記,可被舊版會談 B 在舊 lumos 下寫的收據滿足:舊收據沒版本表就不算,所以 A 一直擋。
     - 這是 finding 1 的另一個入口,同一個根因,修法也相同:能力偵測加退成只提醒。
   - 同族掃描:快照檔、待驗收檔、收據三者的讀寫端我都查了,沒有其他新的格式不相容。收據多欄位舊讀端會忽略;`rcpt` 檔名格式沒變。
   - 判準:根因與 finding 1 相同,補規格就收斂,不需另立機制。
severity: minor
   - blocking: 否
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1479-1496`

## 實務隱患(回滾鏡頭)

- 對外送出:每回合背景多一次對叢集的唯讀查詢,退回窗口內(新鉤子加舊 lumos)仍在跑,見 finding 3。
- 不可逆:全程唯讀。待驗收與收據是本機快取,可刪,見 finding 4。
- 金流:無,不碰付款與帳務。
- 守衛面:觸發面變大,止血路徑偏慢,見 finding 5。
- 版本漂移:鉤子與 lumos 分開部署,見 finding 1、2、6。
- 資源:背景子程序在鉤子被砍後仍可再跑 30 秒,退回時無害。

## 其他節

- 〈為什麼〉、〈名詞〉、〈範圍〉、〈不做〉、〈驗收條款〉、〈預期值表〉、〈依據來源〉:已讀,無 finding。
- 條款缺口:沒有任何條款覆蓋混跑情境,例如新鉤子加舊 lumos 的降級行為。finding 1 與 2 的修法需要補條款與測試。
- 其他旁證:`_read_text(tail=True)` 讀 2MB(`_READ_MAX`,`scripts/hooks/claude/deploy-verify-hook.py:1426`)當去重範圍,對一般會談足夠。這個上限在 spec 裡沒寫,但不構成 finding。

最嚴重 severity:major,blocking 共 2 條(finding 1、3)。
