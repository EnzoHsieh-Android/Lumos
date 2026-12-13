severity: blocker

整體判斷:這份投稿的主設計(回合開始記快照、收工比版本)可以做出來,但整合面有 4 個大洞,另有一批次要問題。4 個大洞是:要同步的句子沒列全、既有決策被推翻卻沒講、會翻紅的既有測試沒列、收據與補記的欄位對不上。下面逐條列。

## 1. 範圍 5「說明同步」漏列會變假的句子,而且搜尋詞命中不到
severity: blocker
blocking: 是(照字面搜詞改文件,收尾後前兩批計劃、守檔筆記與逾時預算筆記仍有直接相反的現行句子,屬於文件與現實對不上的核心洞)

- 問題:範圍 5 叫人用「清單沒列」「保底」「版本」「只讀本機快取」「送出提示」五個詞搜出要改的地方。但會變假的句子大多不含這五個詞,照這個搜法漏掉:
  - 守檔筆記 `Systems/部署後驗收.md` 摘要一條 WHY:「鉤子只開兩種不連叢集的 kubectl…」。
  - 守檔筆記另一條 WHY:「收工鉤子不連叢集,不知道叢集上實際有哪些 namespace」,它的「不選」寫的是「收工時連叢集列 namespace」。這批就是在收工時連叢集,等於推翻這條決策卻沒標示。
  - 守檔筆記正文「同一支鉤子也掛在收工事件上:這個會談沒有待驗收檔就直接結束」。
  - 守檔筆記正文「有清單的目標只驗清單宣告的工作負載,收據照樣涵蓋整個 namespace」。這句寫的是「沒寫進清單的」,搜「清單沒列」命中不到。
  - 第一批計劃:〈做法〉「鉤子只跑不連叢集的 kubectl」、收工「待驗收檔不存在就直接結束(不讀別的檔、不開子程序)」。
  - 第一批計劃:登記點「三個事件共用」、S18 條款與預期值表「三個事件」。
  - 第一批計劃:S23 條款「收工時本會談沒有待驗收檔,鉤子應不輸出…不開任何子程序、不寫任何檔」。
  - 第一批計劃:〈已排除:不可逆〉「不連 API 伺服器(S29 守)」、〈效能〉「收工時沒有待驗收檔直接結束」、〈依據來源〉「鉤子不連叢集」那一列。
  - `Systems/hook逾時預算.md` 的 WHY「命中時最多開幾個不連叢集的 kubectl,內層 10.5 秒用完…」。spec 只在〈不做〉連到這篇,範圍 5 沒列。
  - 第一批計劃有兩條叢集相關 REVISIT。一條是 2027-01-31 的「要不要另外要一張指名它的收據」,另一條是同日期的「要不要比叢集版本」。範圍 5 只寫「那條叢集版本 REVISIT」,單數,漏掉前一條。
  - `scripts/lumos` 存活檢查清單旁的註解「只在預篩命中…才記事件,平常顯示 stale」。這批之後每個回合都會有事件,這句也變假。
- 引句:「都在同一個提交改成現況(動手時搜」
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:25`
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:34`
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:127`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:73`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:100`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:106`
  - file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md:185`
  - file: `docs/lumos-toolchain-knowledge/Systems/hook逾時預算.md:23`
  - file: `scripts/lumos:43632`

## 2. 推翻「收工與鉤子內不連叢集」的既有理由,卻沒處理當初的風險
severity: major
blocking: 是(實務隱患漏了一個守衛筆記早就點名的失敗模式,而且每個使用者提示都會觸發)

- 問題:守檔筆記記的理由是「AKS 的憑證外掛還可能在鉤子裡觸發登入」。這批在每次送出提示開背景 kubectl(最多 6 個目標),收工時再開最多 6 個。
- 風險:使用者的 kubeconfig 若用 exec 憑證外掛(kubelogin、gke-gcloud-auth),權杖過期時,背景程序可能跳出裝置登入或瀏覽器視窗。
- 缺口:〈實務隱患〉的「對外送出」只寫「唯讀查詢、用本機身分」,沒處理互動登入、逾時鎖住、每個提示都打 API 伺服器的負載。〈為什麼〉也沒說這是有意推翻舊決策,下一個人讀守檔筆記會看到兩份互相矛盾的決策。
- 引句:「對外送出:回合開始與收工各對清單列的叢集送唯讀查詢」
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:25`
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1062`(`_spawn` 的註解說明不連叢集的原因)

## 3. 「存活事件」的種類與頻率跟共用寫入器對不上
severity: major
blocking: 是(S5 的驗收照字面做不出來,或把正常路徑記成錯誤)

- 問題:
  - 共用的存活事件寫入器只有 `ok / timeout / error` 三種,而且 `mark` 只有一個格子、後寫的蓋掉先寫的(`_hookevent.py` 的 KINDS 與 MARKED)。
  - spec 要「沒比的原因」「幾個沒比」各記一筆存活事件。快照回合編號對不上、收工事件沒帶編號,是背景喚醒回合的常態路徑(守檔筆記 FACT 已寫:背景子代理結束後主會談再收工、帶新的 prompt_id),沒有對應的種類。
  - 只能記成 `error` 或 `timeout`,這支鉤子在存活檢查裡就被判成失敗,`_hook_recent_ok` 只認 `ok`。
  - 一次收工要同時記「讀不到」和「沒比完」,單一格子留不住兩筆。
- 頻率:
  - 現況只有「會談有待驗收」時 Stop 才進 `_guard` 並記 `ok`。
  - 新設計是「待驗收檔或快照檔任一有就往下」,所以每個有清單的消費專案每回合結束都記一筆。
  - 守檔筆記第 26 行明寫「每次都寫存活事件會把別的鉤子的紀錄擠出視窗」。
- 未定:送出提示成功叫起子程序時記不記 `ok`、子程序自己有沒有包 `_guard`,spec 沒寫。
- 引句:「來不及比、或讀失敗的目標記一筆存活事件(逾時)說明幾個沒比」
- 引句:「否則記一筆存活事件說明沒比的原因、跳過這段」
- 佐證:
  - file: `scripts/hooks/claude/_hookevent.py:160`
  - file: `scripts/hooks/claude/_hookevent.py:176`
  - file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:26`

## 4. 會因行為改變翻紅的既有測試與註冊守衛沒列
severity: major
blocking: 是(照 spec 實作後推送閘會紅,且 spec 沒有列這些測試要改)

- 問題:
  - `t_codex_entries_skip_deploy_verify` 的 S18 斷言 Claude 註冊表上這支恰好是 `["PostToolUse","PostToolUseFailure","Stop"]` 三個事件。加送出提示後翻紅。第一批計劃 S18 條款與預期值表的「三個事件」同理。
  - 註冊必須是獨立的一筆 `UserPromptSubmit` 條目。`_equivalent` 比對 matcher 加腳本名集合,併進 stop-lint 那筆會被當成不同條目、觸發遷移。spec 沒寫。
  - 入口守衛 `t_r5path_hooks_verbatim` 要求 `__main__` 區塊的第一句是 `_clean_path_env()`。spec 只說「讀標準輸入之前先看 `--snapshot`」,沒定順序。
  - 逾時預算那段是逐字複本。新抽的不帶下限剩餘秒數函式要放在預算複本標記之外,不然 `_dh_verbatim` 與預算複本守衛翻紅。
  - 〈驗收條款〉沒有任何一條改寫既有測試。S1 到 S11 全是新測試,既有被改的行為沒有對應的翻案條款。
- 引句:「Codex 不接:這支鉤子本來就只給 Claude」
- 佐證:
  - file: `scripts/test_lumos.py:198582`
  - file: `scripts/test_lumos.py:155838`
  - file: `scripts/merge-claude-settings.py:408`

## 5. 收據版本表與快照的「沒有版本註記」寫法不一致
severity: major
blocking: 是(照字面做,沒有版本註記的 Deployment 永遠無法用驗收放行)

- 問題:
  - 快照規定沒有註記記空字串 `""`。
  - 收據版本表從 `_dv_rollout_one` 回傳的 `rev` 取值,沒有註記時是 `None`,寫進 JSON 是 `null`。補記比對要求「版本等於補記記下的版本」,`""` 不等於 `null`。
  - 預期值表 S2 自己就造了「b 沒有版本註記」的案例,S10 沒有對應案例。這種目標只能用放棄指令放行。
  - spec 沒寫收據那側要把缺值正規化成 `""`。
- 引句:「沒有這個註記記空字串。」
- 佐證:
  - file: `scripts/lumos:48016`
  - file: `scripts/lumos:48543`

## 6. 補記待驗收一行超過長度上限時整筆丟掉,等於繞過保底
severity: major
blocking: 是(保底最該抓的情境是「腳本一次部署整個 namespace」,偏偏最容易超限)

- 問題:
  - 補記要抽共用寫入函式,但 `_fit` 只會截 `command`,再把 `deployments` 清空。新欄位 `revisions` 不會被截。
  - `_LINE_MAX` 是 3500 位元組。`deployments[:50]` 加 `revisions` 的名字重複一次,幾十個 Deployment 變動就超限。
  - 超限時 `_fit` 回 `None`,印「待驗收一行超過上限,沒寫」。這次變化就沒有待驗收,收工放行。
  - 若只是 `deployments` 被清空而 `revisions` 還能塞下,`_whole(g)` 會翻成要整區收據,spec 沒寫這時版本比對該用哪一份名單。
  - 前兩批的待驗收一行只含 `deployments`,所以這個洞是新欄位帶來的。
- 引句:「寫檔把現在寫待驗收那段(序列化、截長、附加寫入)抽成模組層函式」
- 佐證:
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1321`
  - file: `scripts/hooks/claude/deploy-verify-hook.py:615`

## 7. 同一目標混著補記與讀指令記的待驗收時,版本比對沒定義;舊補記會永遠卡住
severity: major
blocking: 是(兩條條款 S3、S10 的實作路徑在混合情形各自可以有不同讀法)

- 問題:
  - `_problems` 以 (repo, 叢集, namespace) 合成一組,取 `since = max(ts)`,用 `_latest` 挑「寫入最晚且符合條件」的一張收據。
  - spec 說「叢集補記那一組…還要那張收據的版本表…」。同一組裡有讀指令記的那筆時,「叢集補記那一組」指什麼不明。
  - 版本表是用來挑收據的篩選條件,還是挑完最新一張之後的事後檢查,也沒定。兩種做法,同一批收據會得出相反的放行結果。
  - 跨回合的情形:第一回合補記 a 是 rev4 而沒處理(同批只擋一次、或 `gate=warn`)。第二回合 a 又部署成 rev5,新補記 rev5。舊補記仍在待驗收檔裡要求版本 4。
  - 只有 rev5 的收據,若按「每筆」比對會永遠卡在舊筆,若按「每組取最新」又沒定義。放棄指令預設只放棄清單明寫非正式環境的目標,正式環境得指名。
- 引句:「叢集補記那一組,除了照現有規則要 `start` 時刻不早於快照時刻」
- 佐證:
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1524`
  - file: `scripts/hooks/claude/deploy-verify-hook.py:1548`

## 8. 帳的單位對不上,而且 `gate=warn` 時 RETIRE-IF 量不到
severity: minor
blocking: 否(不影響功能,影響回頭看的判準)

- 擋下事件記「組數」,放棄事件記「筆數」。RETIRE-IF 與 REVISIT 拿「放棄筆數」除以「擋下次數」,三個單位混在一起,一筆放棄可以對應多組。
- `gate=warn` 時不擋,沒有擋下事件。只提醒的專案的叢集補記量不到。
- 放棄可以發生在從沒被擋過的補記上(同批只擋一次或超過三批的上限之後)。分子不一定對得上分母。
- 引句:「放棄事件的帳應記叢集補記的筆數」
- 佐證:file: `scripts/lumos:49015`

## 9. 記帳入口新參數沒命名,新鉤子配舊主程式時帳會掉
severity: minor
blocking: 否

- 問題:
  - spec 只寫「多收一個數字參數」,沒給名字。主程式的 argparse(`--count`、`--prompt` 旁邊要再加一個)、`HELP_WHEN`、`--record-stop-block` 說明文字、`--workload` 的 help(目前寫「沒有驗收清單時只驗這幾個」,這批之後變假)都要改。
  - 技能速查 `skills/lumos-project-notes/commands/04-自檢與健康.md` 第 8、9 列也沒列進範圍 5。
  - 「舊鉤子不帶時當 0」只處理新主程式配舊鉤子。新鉤子配舊的已安裝主程式(本機的 lumos 指令是安裝版)時,argparse 拒收未知旗標,結束碼不是 0,鉤子只記 `error` 並丟帳。
- 引句:「收工擋下記帳那個入口多收一個數字參數,舊鉤子不帶時當 0」
- 佐證:
  - file: `scripts/lumos:100139`
  - file: `scripts/lumos:100620`
  - file: `skills/lumos-project-notes/commands/04-自檢與健康.md:8`

## 10. 回合中途又送出提示會重寫基準,先前的部署被當成開始狀態
severity: minor
⚠(判不準 Claude Code 在回合中途插話時 Stop 帶哪個 `prompt_id`)
blocking: 否

- 問題:
  - 〈併發〉只講「比上一個背景子程序寫得還快」的競態。
  - 若使用者在回合進行中插話會再觸發送出提示,新快照在 agent 已部署之後才讀,把已發生的變化寫成基準,保底漏掉。
  - 〈實務隱患〉「誤判風險(漏)」只列「快照在背景讀搶在部署之前」,沒列這條。
- 引句:「同一會談送出提示比上一個背景子程序寫完還快時,後寫的那個贏」
- 佐證:file: `scripts/test_lumos.py:146938`(stop-lint 對「插話」有專門案例,這支沒對應)

## 11. 快照輸入的邊界沒定
severity: minor
blocking: 否

- `kubectl get deployment -o json` 帶完整 Pod 範本。大 namespace 輕易超過 `_OUT_MAX`(4 MB)或 8 秒。
- spec 的失敗列表(結束碼非 0、逾時、不是 JSON)沒列「輸出超限」,實作會走 `_OutputTooBig`。這種目標的處理沒有定義。
- 只取 uid 與一個註記,jsonpath 或 custom-columns 就夠,不必拉全文。
- 快照檔名用的 `<會談>` 要走 `_mark_name` 消毒,spec 只寫子程序拿會談編號當命令列參數、沒寫消毒。
- 引句:「每個目標一次 `kubectl --context <叢集代號> -n <namespace> get deployment -o json`」
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1075`

## 12. 讀取收據時沒要求正規化 `revisions` 的型別
severity: minor
blocking: 否

- 問題:
  - `_read_receipts` 對 `pending`、`workloads` 都先正規化型別。`revisions` 若是損毀或舊版收據的非字典值,比對時丟例外。
  - `_guard(swallow=True)` 吞掉後整個收工檢查 fail-open。spec 只寫「沒有版本表的收據不算」,沒寫型別不符。
- 引句:「沒有版本表的收據(這批之前寫的)不算。」
- 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1479`

## 逐節覆蓋

- 各節沒有列出 finding 的部分,已讀,無 finding:
  - 〈為什麼〉、〈名詞〉的其餘定義、〈不做〉的其餘條目。
  - 〈回退〉:「舊版鉤子對送出提示過不了預篩」屬實,舊 `entry` 在非 Stop 事件上會因事件名不在 `PostToolUse/PostToolUseFailure` 而返回 0。
  - 〈依據來源〉:外部連結本席沒有逐個開。
- 範圍 3 與〈清單外服務〉:
  - 對 `--workload` 的新規則(清單有列且不空時,全在清單外走只驗指名,任一在清單裡結束碼 2)改變了現行「清單有列時 `--workload` 被忽略」的行為。
  - 既有測試未見依賴舊行為,因此不另列 finding。
  - 該改動應在範圍 5 的「驗收子指令說明文字」裡明列。
- 預期值表 S2 的目標計數(8 個目標、濾掉 `-bad`、取前 6 個,即 n1 到 n6)核對無誤。

固定席節點判定:
- `Systems/回合結束寫法檢查`:不影響。這批只借用「送出提示記回合起點、收工比」的形狀,不寫 stop-lint 的回合起點檔。
- `Systems/hook信任邊界`:本席只讀了與本批相關的 WHY(逐字複本守衛)。「逐字複本」有被動到的風險,見第 4 條。
- `Systems/部署後驗收`:會被破壞,見第 1、2 條。
- `Systems/hook逾時預算`:會被破壞,見第 1 條。15 秒時限那條 WHY 的「不連叢集」前提不再成立。

最嚴重 severity:blocker;blocking 共 8 條(第 1 到 7 條與下列對應者:第 1 條 blocker、第 2 至 7 條 major),其餘 4 條 minor。
