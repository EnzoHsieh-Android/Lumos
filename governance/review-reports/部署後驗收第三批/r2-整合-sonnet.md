severity: major

審查範圍:整合與知識同步鏡頭,逐節讀完 `r2-snapshot.md` 全文,並對照 `deploy-verify-hook.py`、`scripts/lumos`、`merge-claude-settings.py`、`_hookevent.py`、`_hookshared.py` 與 `test_lumos.py` 實際查證。路徑都在 `/Users/enzo/harness/lumos-toolchain-驗收第三批/` 底下。

## 逐節結果

- 開頭白話、為什麼、PRIOR-ART、RETIRE-IF、名詞:已讀,無 finding。內部交叉引用(第二批〈要人裁〉第 1、2 項、第一批〈實務隱患〉已知限制、`Systems/部署後驗收`、`Systems/hook逾時預算`)目標都存在。
- 範圍 1、2、3、5、不做:finding 5、8、9 與 10 落在這幾節。
- 範圍 4 與〈清單外服務〉:finding 1、4。
- 〈收工:比、補記、寫基準〉:finding 3、5。
- 〈說明同步〉、〈會翻紅〉:finding 6、7。
- 〈帳〉:finding 11。
- 預期值表:finding 9。
- 驗收條款、要人裁、依據來源、回退、審計修正紀錄:已讀,除上列外無 finding。

## Findings

**1. 叢集補記對「沒有清單」目標要整區收據,但擋下訊息印的指令只能產生指名收據,照抄永遠過不了**
severity: major
blocking: 是(照抄指令跑完仍被擋,這是第一批已修過的同一個坑再發,屬功能性錯誤)
- spec 段:〈收工:對收據〉第 3 條與〈清單外服務〉的收工比對。
- 引句:「挑收據時,版本是篩選條件、不是挑完再檢查:這一組要驗的每個叢集補記名字」
- 引句:「收工比對(只改清單有列工作負載的目標那一組;其他情形不變):」
- 問題:
  - 第 94 行說「沒有清單的」用整區收據,第 107 行又說清單沒列工作負載的目標「其他情形不變」,兩處矛盾。
  - 現況是 `_verify_cmds` 對 `workloads: []` 的目標、且待驗收都有名字時,會印 `--workload deployment/<名>`。照抄跑出來的是指名收據(`workloads` 非 null)。
  - 叢集補記每筆都帶名字,所以走進這條路。要是照第 94 行只認整區收據,這張收據永遠不算數。
  - 第 112 行只定義了清單內有列工作負載的目標的擋下訊息,`workloads: []` 目標的訊息怎麼印沒有定義。
  - 守檔筆記 `Systems/部署後驗收.md` 第 57、63 行的兩個 PITFALL(比對與產生指令必須問同一支判斷函式)正是這型。
- 佐證:
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1615-1632`(`_verify_cmds` 對沒有清單工作負載的目標帶 `--workload`)。
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1524-1541`(`_latest` 目前對非整區的組接受涵蓋名字的指名收據)。

**2. 「放行訊息註明沒核對版本」在鉤子的放行路徑上沒有輸出出口,「用到舊版收據」的範圍也不明**
severity: major
blocking: 是(S8 D、S10 C 的預期值照字面做不出來;範圍若取寬會讓既有放行測試翻紅)
- spec 段:〈收工:對收據〉第 4 條,S8 D、S10 C。
- 引句:「舊版收據:照第一批只看時刻的規則算,而且舊版整區收據照第一批也涵蓋清單外的名字;用到舊版收據放行時,放行訊息與擋下訊息都註明」
- 問題:
  - 放行(`not probs`)時 `_on_stop` 直接 `return 0`,什麼都不輸出。目前只有「還有沒對到的組」才會 `_emit` 一行 systemMessage。
  - 所以「放行、訊息含沒核對版本」沒有地方可以出現,spec 沒有定義新輸出通道(例如放行時另發 systemMessage、格式、是否算進批指紋)。
  - 「用到舊版收據」沒限定只在叢集補記的組。若指所有組,既有 `_DsLab.rcpt` 造的收據都沒有 `revisions`,`t_deploy_stop_passes_with_receipt` 等「放行應無輸出」的測試會翻紅,而〈會翻紅〉沒列。
- 佐證:
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1738-1766`(`_on_stop` 放行回 0 且不輸出)。
  - file: `scripts/test_lumos.py:198627`(`rcpt` 輔助函式不帶 `revisions`)。

**3. S12「補記不被丟」只按名字個數(20)拆,沒按位元組拆,名字長一點就整筆被丟**
severity: major
blocking: 是(宣稱的不變量對合法輸入不成立,而且靜默失效)
- spec 段:〈收工:比、補記、寫基準〉補記,S12。
- 引句:「一筆最多 20 個名字,超過就拆成多筆(每筆都在一行上限內)。」
- 引句:「全部寫進待驗收檔,沒有任何一筆因為超過一行上限被丟掉」
- 問題:
  - 一行上限是 `_LINE_MAX = 3500` 位元組。Deployment 名最長可到 253 字元(`_K8S_NAME` 的 `{0,251}`)。
  - 20 個名字只在 `deployments` 欄位就約 5000 位元組,再加 `revisions` 同樣一份名字。
  - 現有 `_fit` 只會先截 `command`,再把 `deployments` 清空;它不認識 `revisions`。清空後還是超過就 `return None`,`_write` 記 error 沒寫,這筆補記整個消失,不會被擋也不會有警示。
  - S12 只用 40 字元名字,測不到。60 到 70 字元、版本註記滿 20 字元時就已逼近或超過上限。
  - 就算 `_fit` 只清空 `deployments`、`revisions` 保留,補記也會變成沒有名字的待驗收,走進第一批「讀不出部署了誰」的整區規則,語意整個變掉。
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1321-1332`(`_fit`);file: `scripts/hooks/claude/deploy-verify-hook.py:615`。

**4. 「已知限制標成已處理」說過頭,未記名字的待驗收仍然被整區收據放行**
severity: major
blocking: 是(這批照做後,前兩批文件會留下一句變假的「已處理」)
- spec 段:〈說明同步〉第一批計劃一條,範圍 4。
- 引句:「已知限制那段標成已處理。」
- 引句:「清單外不是空的:要一張有效的指名收據,`workloads` 涵蓋全部清單外的名字(或一張舊版整區收據)。」
- 問題:
  - 範圍 4 只處理「待驗收記到名字、且名字在清單外」的情形。
  - 第一批已知限制的原話是「同一個 namespace 沒列的 Deployment 壞了,收據照樣放行」。目前待驗收若沒記到名字(讀不出部署了誰,例如 `apply -f 目錄`),清單有列工作負載的目標只要有一張整區收據就放行。而清單目標的整區收據只驗清單宣告的 Deployment(lumos 的 `wanted` 只取 `declared`)。
  - 這條路徑在這批後原樣保留,spec 沒處理也沒列為殘留限制。
  - 叢集補記雖然總帶名字,但保底只在專案開 `cluster_fallback` 時才有。
- 佐證:
  - file: `scripts/lumos:48660-48668`(`wanted` 只取宣告的 Deployment)。
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1609-1612`(`_whole`)。

**5. 基準檔只有一個 `ts`,卻讓讀不到的目標保留舊資料,收據時刻比對會假擋**
severity: minor
blocking: 否(只會多擋、不會漏,重驗或放棄即可;且只在讀叢集暫時失敗時才發生)
- spec 段:〈收工:比、補記、寫基準〉寫基準;S5。
- 引句:「把這次讀到的寫成新基準:讀得到的目標換成這次的內容,讀不到的保留舊的;`ts` 換成這次讀叢集開始的時刻。」
- 問題:
  - 流程:stop0 讀到 n2 是 a=3;之後 agent 部署成 a=4 並驗收,收據 `start` 為 t1;stop1 讀 n2 失敗,基準 `ts` 更新成 stop1 時刻但 n2 資料仍是 a=3;stop2 讀到 a=4,補記 `ts` 取 stop1 的時刻,晚於 t1。
  - 第 94 行要求收據 `start` 不早於 `ts`,這張驗過 a=4 的收據被判不算,agent 被迫重驗。
  - S5 C 只測「補記後擋下」,沒有這個「已驗過仍被擋」的反例。
  - 要補每目標各自的 `ts`,或明說這是接受的代價。
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1548-1587`(`_problems` 以組內最大 `ts` 當 `since`)。

**6. 範圍 6 的逐處清單有漏,漏的句子會變假;`lands_in` 也沒列要改的節點**
severity: major
blocking: 是(spec 自稱「逐處列、不靠搜尋詞」,所以清單漏列就是會留下過期句)
- spec 段:範圍 6,〈做法〉說明同步。
- 引句:「下面這些地方在同一個提交改成現況,逐處列在〈做法〉說明同步一節,不靠搜尋詞。」
- 引句:「不是就照舊直接結束(不開子程序、不寫檔、不記存活事件,第一批 S23 的行為不變)」
- 沒列、但這批後會變假或需對照的句子:
  - 第一批計劃第 185 行 S23 條款與第 230 行預期值表 S23 B:原文是無條件的「收工時本會談沒有待驗收檔 → 不開任何子程序、不寫任何檔(含存活事件)」,開了保底的專案現在不成立。
  - 第一批第 191 行 S29 條款與第 236 行預期值表 S29。
  - 第一批第 255 行〈守衛面〉「只在消費專案生效(S23)」。
  - 守檔筆記 `Systems/部署後驗收.md` 第 26 行 WHY(預篩與是不是消費專案排在存活事件前,出處 S23、S29)。
  - 同一筆記第 53、57、63 行:「只認沒有限定工作負載的收據」「指名工作負載的驗收」「超過 10 個就不指名」這幾條,在範圍 4 後語意要重寫(清單內改要整區、清單外改要指名)。spec 只點名第 94 行與第 127 行附近兩句。
  - `Systems/hook逾時預算.md` 第 23 行 WHY 末尾的 `[test:t_deploy_hook_local_only_budget]` 綁定要重新確認。
  - `scripts/lumos:43632` 的註解整句「只在預篩命中且在消費專案裡、或收工時這個會談有待驗收才記事件」現在是錯的。spec 只說「補」一句。
  - `scripts/lumos:98956` 的 `HELP_WHEN["deploy-verify"]`(第二批還把它當成要同步的兩處說明之一)沒提。
  - spec 的 `lands_in` 只有 `Systems/部署後驗收`,但範圍 6 要改 `Systems/hook逾時預算`,違反 CLAUDE.md 鐵則 5 的 `lands_in` 寫法。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:185`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:191`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:255`
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:26`
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:57`
  - file: `scripts/lumos:43632`

**7. 〈會翻紅〉指名的測試其實不會翻紅,而且沒說清楚哪些會翻**
severity: minor
blocking: 否(不影響實作方向,只是測試清單不實)
- spec 段:〈會翻紅、要跟著改的既有測試〉。
- 引句:「擋下記帳入口、放棄事件 extra 的既有測試:補新欄位的案例,舊案例不帶新旗標照綠。」
- 問題:
  - `t_deploy_hook_local_only_budget` 整支只送工具呼叫後事件,從頭到尾沒有送 Stop,所以收工開 `get deployment` 不會讓它翻紅。它綁的第一批 S29 條款本身只講工具呼叫後鉤子。
  - 真正需要核對的是 finding 2 提到的「放行應無輸出」那一批收工測試,以及任何取清單有列工作負載、待驗收記清單外名字、再靠整區收據放行的既有案例。
  - spec 沒做這個盤點。我自己讀 `t_deploy_stop_*` 時,這類案例的 checklist 多半是 `workloads: []`,應該不翻。
- 佐證:file: `scripts/test_lumos.py:198441-198543`。

**8. 開關寫錯沒有任何回饋**
severity: minor
blocking: 否(只是誤設時無提示,可從單次輸出看出)
- spec 段:範圍 1。
- 引句:「值不是布林算清單格式錯(照第一批:驗收指令結束碼 2、印欄位)。沒寫或 false 時這批的叢集保底完全不跑。」
- 問題:
  - 清單驗證只有 `deploy-verify start|finish` 才會跑,而且 `_dv_validate_checklist` 對未知頂層鍵不報錯。
  - 寫成 `cluster_fallbacks: true` 或 `"true"`,鉤子靜默不開,專案以為保底已開,沒有指令或 doctor 可以確認狀態。
  - spec 沒說鉤子怎麼讀這個值(只認 `is True`?)、也沒說有沒有地方回報「這個專案保底開著」。
  - 回退節說「拿掉那一行就停」,但沒有對應的「確認真的停」或「確認真的開」的辦法。
- 佐證:file: `scripts/lumos:47777-47800`(只驗已知鍵)。

**9. 預期值表兩處輸入無法照字面造出**
severity: minor
blocking: 否(測試設計問題,實作者會自己發現)
- spec 段:S2、S11 預期值。
- 引句:「列 8 個目標依序 c1/n1、`-bad`/n0、c1/n2 到 c1/n7」
- 引句:「B:同 S3 A 但另有讀指令記的 c2/prod 沒收據、沒有叢集補記的那批」
- 問題:
  - 驗收清單是 `contexts → 叢集代號 → namespaces` 巢狀物件,`c1` 的 namespaces 一定連在一起,造不出 c1/n1、`-bad`/n0、c1/n2 這個交錯順序。
  - 把 `-bad` 放在 c1 後面,先取 6 個再濾和先濾再取 6 個結果一樣(都是 n1 到 n6),測不到第 72 行「先濾再取」的順序。測得到的做法是 `-bad` 排最前。
  - S11 B 說「同 S3 A」(含叢集補記)又說「沒有叢集補記的那批」,兩者矛盾。同一次收工的所有擋下組是一批,含 S3 A 就一定帶 `--via-cluster`。
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1511-1521`(`_listed` 的結構)。

**10. 聯集 repo 沒說明 `gate=off`、`warn` 與簽章流程**
severity: minor
blocking: 否(實作細節可補)
- spec 段:〈收工:進入與條件〉、〈說明同步〉。
- 引句:「有待驗收檔時,叢集保底用待驗收裡記的 repo 與事件 cwd 的 repo 的聯集,每個 repo 各看自己的清單。」
- 問題:
  - 事件 cwd 的 repo 用 `_consumer_root`,它對 `gate=off` 回 None,所以會濾掉。但待驗收裡記的 repo 沒有同樣的 gate 過濾說明。現況 `_on_stop` 對待驗收 repo 是用 `_gate_of != "off"` 過濾,spec 沒說叢集讀取是否也沿用。
  - `gate=warn` 的專案照樣每個收工都讀叢集、補記,擋不了卻還付連線成本。這點要明說還是要略過。
  - 這批要改 `deploy-verify-hook.py` 與 `test_lumos.py`,兩者都在 `governance/anchor-baseline.json`,推送前要簽章;鉤子檔有 10 筆以 hash 綁定的 `.lumos/lint-waivers.json` C901 與 RUF002 放行,大幅重寫後 hash 會失效。spec 兩者都沒提。
- 佐證:
  - file: `governance/anchor-baseline.json:19`
  - file: `.lumos/lint-waivers.json:4176-4260`

**11. RETIRE-IF 與 REVISIT 要數 `via_cluster` 件數,但沒有任何指令負責數;範圍 4 的新擋沒有計量**
severity: minor
blocking: 否(回頭條件的可執行性問題)
- spec 段:〈帳〉第 3 條,範圍 4。
- 引句:「RETIRE-IF 與 REVISIT 一律數事件件數(擋下事件 `via_cluster` 大於 0 的件數、放棄事件 `via_cluster` 大於 0 的件數),不混用組數與筆數。」
- 引句:「收工比對時,待驗收記到清單外服務的,要一張涵蓋它們的指名收據,整區收據不再涵蓋它們(舊版整區收據除外);擋下訊息附上那一行指令。」
- 問題:
  - 範圍裡沒有讀治理帳按 `via_cluster` 統計的工具。doctor 只會唸日期型 REVISIT,「連續 8 週」要手算。
  - 範圍 4 對所有有清單有列工作負載的專案立刻生效,不受 `cluster_fallback` 開關管。它造成的新擋下沒有帳上標記,RETIRE-IF 和 REVISIT 都量不到。專案要擋掉只剩 `gate=warn|off`。
  - 第 118 行已承認 `gate=warn` 量不到,這條沒有。
- 佐證:file: `scripts/lumos:49015-49029`(`_dv_record_stop_block` 目前只收 `count` 與 `prompt`,沒有擴充點)。

**12. 待驗收新欄位 `revisions`、`via` 沒有讀端規範**
severity: minor
blocking: 否(寫端只有這支鉤子,實際觸發要檔被壞)
- spec 段:〈收工:對收據〉第 5 條、〈收工:比、補記、寫基準〉補記。
- 引句:「讀收據時 `revisions` 不是物件、或裡面的值不是字串的,整個欄位當成沒有(當舊版收據)。」
- 問題:這條只管收據,待驗收檔的 `revisions`(補記帶的)與 `via` 沒有同樣的讀端規範。`_read_pending` 只驗 `id`、`repo`、`ts`,`revisions` 若是清單或值非字串,`_problems` 會丟例外,被 `guard(swallow=True)` 吞掉。結果是整個會談的收工靜默放行、只記一筆 error,與「版本不一致時退回舊規則」的設計意圖相反。
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1462-1476`(`_read_pending`)。

## 固定席節點逐條判

- `Systems/hook信任邊界.md`:不影響。新增函式放在逐字複本區塊外,`t_deploy_hook_verbatim_copies` 與預算複本守衛(正則從 `_BUDGET_RATIO` 比到 `return max(_BUDGET_FLOOR`)的比對範圍都不碰。唯一風險是新函式若插進該區塊中間就會翻紅,spec 已寫明「放在區塊之外」。
- `Systems/hook逾時預算.md`:會受影響,已列入說明同步。內層 15×0.7=10.5 秒、讀叢集截止 `min(5, 剩餘−4)`、`_record_block` 的 5 秒上限,三者相加不超過外層 15 秒,算術成立。
- `Issues/hook卸載殘留註冊.md`:不影響。只改 `merge-claude-settings.py` 的註解,不動註冊表與事件名。
- `Systems/lumos-cli-lifecycle.md`(INVARIANT:re-inject 只覆蓋 sentinel 之間):不影響,這批不碰 CLAUDE.md 注入。
- `Systems/design-loop.md`、`Systems/bound-tests-gate.md`、`Systems/canary-audit.md` 的 INVARIANT:不影響,這批沒碰處置閘、綁定測試判定與 canary 記帳。
- Codex 轉換:不影響。`_CODEX_SKIP_SCRIPTS = ("deploy-verify-hook.py",)` 依檔名整支跳過,新增的收工行為不會漏進 Codex 註冊表。

## 實務隱患逐類

- 對外送出:有。開保底專案每次收工對叢集讀 `get deployment`。spec 寫了標準輸入接空、逾時 3 秒與 5 秒截止,但瀏覽器登入型憑證外掛已承認擋不住。另外 spec 沒說讀叢集用哪個 kubeconfig:鉤子只拿環境變數 `KUBECONFIG`,清單沒有 kubeconfig 欄位,靠 `--kubeconfig` 旗標才連得上的專案每次都「讀不到」。這點可併入 finding 8 補一句。
- 不可逆:無。全程唯讀,基準檔與補記在本機快取,刪掉回到沒記過。
- 金流:無,不碰付款與帳務。
- 守衛面:有,見 finding 1、2、5、10。誤擋出口有放棄指令、`gate=warn|off` 與拿掉清單那一行。
- 資源:基準上限 1 MB 與 500 個 Deployment 的上限彼此沒對齊(6 個目標 × 500 × 長名字可超過 1 MB,此時不寫會讓舊基準與舊 `ts` 一直留著,下次收工一次補記一大批),屬 finding 3 同族,僅提醒。
- 併發:兩個開保底的會談各有基準檔,A 會談部署會讓 B 會談收工被擋。spec 的「不分辨是誰改的」已涵蓋,不另列。
- 版本不一致:spec 〈實務隱患〉已寫新鉤子配舊 lumos。放行訊息的輸出問題見 finding 2。

最嚴重 severity:major;blocking 共 4 條(finding 1、2、3、4;finding 6 的 blocking 也是「是」,所以合計 5 條:1、2、3、4、6)。
