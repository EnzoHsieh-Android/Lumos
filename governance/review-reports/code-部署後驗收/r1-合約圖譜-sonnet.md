severity: major

鎖 `/Users/enzo/.cache/lumos/dispatch-lens/272768f14c93ad13f17e19bdbe1ba9206b3fb04dec2b56539cd56010cd9f0caf.json.warming` 不存在,我沒動它。

**做法**
- 我複製了一份 repo,在臨時目錄裡把程式改壞,再跑對應的 `-k` 子集,看測試紅不紅。
- 計劃裡 `[S1]` 到 `[S31]` 的 `[test:]` 指到的測試都存在。
- 我讀過的幾支測試判準都獨立於實作。
- 兩篇新筆記的 `lumos lint` 都是 0 問題。
- 我對照過計劃、系統筆記、`04` 指令說明裡講行為的句子,跟 `scripts/lumos`、鉤子逐項核對。結束碼、門檻秒數、檔名、旗標、擋下訊息的字、放棄規則都對得上,只有下面 G6 一處不一致。

### G1 結束碼合併順序 2 對 3 沒有測試守
severity: major
blocking: 是
引句:「`start` 做部署完成與擴展規則兩項,任一項是 1 就寫沒過收據、不記基準;沒有 1 而有 2 或 3,照優先序結束」
file: `scripts/lumos:47330`
1. 條款 S27 與系統筆記都寫「1 > 2 > 3 > 0」。
2. 我把 `_dv_combine` 的 `for c in (1, 2, 3):` 改成 `(1, 3, 2)`。
3. 跑 `-k t_deploy_verify_`,結果 115 passed, 0 failed。只有 1 對 2(S27 E)和 1 對 3(S19 H)有測試,2 對 3 沒有。
4. 一旦順序錯了,「驗不了」與「還能再等」會互換,代理就會誤判該重試還是該停。
重現:改一行,115 條全綠。

### G2 佇列計數倒退只測兩個都倒退,條款寫的是「任一」
severity: major
blocking: 是
引句:「當任一佇列的送入或處理增量為負,而沒有別的檢查判出沒過時,`finish` 應以結束碼 2 結束、印「計數倒退」,且不寫收據」
file: `scripts/lumos:47462`
1. S22 的測試只造 publish 100→5、ack 100→5,兩個一起倒退。
2. 我把 `if dp < 0 or da < 0:` 改成 `and`。
3. 跑 `-k t_deploy_verify_`,115 passed, 0 failed。
4. 只有一邊倒退的情形(broker 重啟後只有 ack 歸零)會被誤判成 1 或 0。
重現:改一行,115 條全綠。

### G3 最少副本 0 時「消費者 0 不判沒過」沒有測試
severity: major
blocking: 是
引句:「但有寫 `scaledobject` 且它的 `minReplicaCount` 是 0 或沒寫(KEDA 預設 0)時這項不判,只看下一列」
file: `scripts/lumos:47480`
1. 我把 `elif cur["consumers"] == 0 and da == 0 and not zero_min:` 的 `and not zero_min` 拿掉。
2. 跑 `-k t_deploy_verify_`,115 passed, 0 failed。
3. S17 的 A 是 `minReplicaCount=1`,B 是沒寫擴展規則,縮到 0 的情形(S17 C/D/E)走的是更前面的分支,所以「最少副本 0、消費者 0、這條佇列閒置」從沒被測。
4. 我用測試總檔的 `_dv_ready_lab` 造了反例:擴展規則沒寫 `minReplicaCount`,`orders` 有流量處理 +5,`refunds` 消費者 0 且沒流量。原程式結束碼 0,改壞後結束碼 1,印「佇列 refunds 沒有人接(消費者 0)」。也就是縮到 0 的閒置佇列會讓整個驗收誤判沒過。
重現:上面的改動加那個場景,0 變 1。測試全綠。

### G4 放棄理由「不到 4 個字」只測了 2 個字
severity: major
blocking: 是
引句:「理由不到 4 個字拒收」
file: `scripts/lumos:47621`
1. S14 的測試只用 `"跳過"`(2 字)當太短的例子。
2. 我把 `_DV_NOTE_MIN = 4` 改成 3。
3. 跑 `-k t_deploy_verify_waive`,16 passed, 0 failed。3 個字的理由就能放棄正式環境的擋下。
4. 4 這個邊界在筆記、計劃、指令說明、`--help` 四處都寫了,沒有任何測試守它。
重現:改一行,16 條全綠。

### G5 90 秒總時限沒被測到
severity: minor
blocking: 否
引句:「F 整段不到 90 秒」
file: `scripts/lumos:46973`
1. S27 F 的假 kubectl 在第一個呼叫逾時後就中止,整段本來就只花幾秒。
2. 我把 `_DV_TOTAL = 90.0` 改成 200.0,跑 `-k t_deploy_verify_error_classes`,11 passed, 0 failed。
3. 「一段不超過 90 秒」這條沒有被任何測試驗到,要驗得靠注入時鐘。

### G6 預期值表 S28 的 B 案例寫的筆數跟測試不符
severity: minor
blocking: 否
引句:「A、B、C 放行,輸出 JSON 有 systemMessage,含「2 筆」「kind-lab/dev 沒驗」「kind-lab/prod 沒過」」
file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md`
1. B 案例先造了三批 `ns0` 到 `ns2` 的待驗收,再加 dev、prod,總共 5 筆。
2. 測試斷言的是「5 筆」,表上寫的是「2 筆」。
3. 照表自己重做 B 的人會對不上。

### G7 原始指令只留 1000 字的上限沒被測到
severity: minor
blocking: 否
引句:「原始指令先截到 1000 字,整行以 UTF-8、不逃脫非 ASCII 字元序列化後超過 3500 位元組」
file: `scripts/hooks/claude/deploy-verify-hook.py:575`
1. S29 C 用 1500 個中文字,3500 位元組那條限制先把指令截得比 1000 字短。
2. 我把 `_CMD_KEEP = 1000` 改成 2000,跑 `-k t_deploy_hook_`,109 passed, 0 failed。
3. 只用 ASCII 的長指令(1500 個英文字母)才會真的卡在 1000,測試沒造。

### G8 積壓門檻「大於 0」只測了 40 筆
severity: minor
blocking: 否
引句:「`messages_ready`=40」
file: `scripts/lumos:47468`
1. 我把 `cur["ready"] > 0` 改成 `> 5`,跑 `-k t_deploy_verify_`,115 passed, 0 failed。
2. 有 1 到 5 筆積壓而完全沒被處理時,會漏印「N 筆積壓」,改印「沒有流量」加「送測試訊息」的提示。

### 改壞後測試會紅的(有效守衛)
- 基準 30 分鐘過期、正式環境預設值、排不進節點 5 分鐘、漂移比對剩 20 秒才做、收據在結束碼 3 時也寫、無代理的 opener,改壞都會紅。
- 鉤子端的 `--dry-run=none` 照算、無效 gate 值當 block、`ready-only` 收據算對到,改壞也會紅。

### 筆記寫法
- 新增的 `WHY`、`PITFALL`、`FACT` 行欄位齊全,`[test:]` 指的測試都存在。
- 沒有把程式查得到的現況寫成事實行。
- `FACT` 的 `[來源:外部]` 與 `[recheck:3月]` 通過 lint。
- 整份 diff 沒有 `RULE:` 行,所以 `[依據:]`、`[since:]`、`[retire:]` 的檢查不適用。

### 假資料的形狀
- 我拿卷證 `aks-real-cluster-run.md` 對照過。假 kubectl 與假管理介面的欄位形狀跟真的一致:`message_stats` 缺欄位時當 0、`consumers`、`messages_ready`、`status.hpaName`、revision 註記、Secret 的 base64。
- AKS 實跑裡出現的「0 台擴到 4 台、2 台可用時直接通過」,對應 S17 的 availableReplicas 不為 0,程式與計劃一致,沒有矛盾。

### pitfalls 檢核清單 5 條
- 鉤子第 87 行 `global _BUDGET_START`:單程序的計時起點,不是共享狀態,誤報。
- 鉤子第 962、1186 行 `open(...)`:都在 `with` 裡,誤報。
- 鉤子第 1082 行 `os.open`:`finally` 裡有 `os.close(fd)`,誤報。
- `scripts/lumos` 第 47262 行 `opener.open(...)`:在 `with` 裡,有 10 秒逾時,誤報。

### 圖譜鏡頭
- 這次沒附固定席節點,不逐條答。
- 這份 diff 動到的筆記是新增的 `Systems/部署後驗收` 與 `Projects/部署後驗收_計劃`,以及 `codex-harness`、`hook信任邊界`、`hook逾時預算` 各加一行 `WHY`。
- 這三個舊節點只是新增行,沒有改到既有合約文字,看不出會破壞它們宣稱的行為。

四條必要行為的邊界(2 對 3 優先序、單邊計數倒退、最少副本 0 的消費者判斷、放棄理由 4 字)有一行就能改壞、測試仍全綠,所以整體是 major。
