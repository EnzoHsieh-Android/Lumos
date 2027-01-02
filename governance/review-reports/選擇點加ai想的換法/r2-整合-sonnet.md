severity: major

### F1 「已經有一個在跑」這件事,choice-kill 現在沒有任何東西可以查
severity: major
blocking: 是(照字面做不出來,除非改 choice-kill,但計劃說它不變)
引句:「就講誰在跑、不開第二個。回傳碼:至少一個換法有結論」
- `cmd_choice_kill`、`_choice_kill_main`、`_choice_kill_body` 這條路上沒有「執行中」的鎖或標記。
- 主程式現成的鎖是寫入鎖 `_vault_write_lock`(只包讀改寫,等 60 秒)、耗時表刷新鎖和鏡頭鎖,沒有一個代表 choice-kill 正在跑。推送排隊只在工具鏈本 repo 生效。
- 情境:`choice-ai --run` 在背景跑,做事的 AI 又跑 `choice-kill`(推送前本來就要跑)。choice-ai 查不到 choice-kill,choice-kill 也不會看 choice-ai,兩邊同時跑兩套建置和測試。時限與逾時互相拖累,結果變成逾時或沒結論。
- 要做到得在 choice-kill 開跑處加鎖,還要處理它的平行子程序和殘留鎖。這跟〈白話〉「唯一動到它的是 C#」衝突,驗收條款也沒有一條守這句。
file: `scripts/lumos:119050`
file: `scripts/lumos:43350`

### F2 走現有的放行指令,choice-ai 的帳收不到「不用管」
severity: major
blocking: 是(照字面做,處置數會少算,提示照樣掛著,放行被算到別道閘)
引句:「AI 放的會標出來,人看得到、可以退回,跟機械換法同一套。」
- `choice-ai:<編號>` 不以 `choice:` 開頭,`_lint_waive_prep` 會走一般新增告警那條路。它不驗編號存不存在,不驗 `<類別>`(計劃也沒定義有哪些類別),規則與檔案都空白。
- 記的事件是 `lint-new` 的 `waived`,不帶 scope,不是〈提示與記數〉說的「處置一次記一筆」`choice-ai` 事件。
- 所以照現有指令放行後,`gov --stats` 的「處置幾個」不會增加。〈之後怎麼決定〉的「處置不到兩成就拿掉」會吃到偏低的數字。
- 這筆也會算進新增告警閘的統計和提醒,並被 `lint-waive --ack --all` 一起標看過。機械換法的放行有自己的 scope 與標籤,所以「同一套」不成立。
- 要改 `cmd_lint_waive`(前綴分支、類別檢查、記帳),或讓推送前那一行與統計去讀 `.lumos/lint-waivers.json`(推送前要讀被推版本那份)。兩種做法計劃都沒寫。
file: `scripts/lumos:58459`
file: `scripts/lumos:58479`

### F3 試連線和 C# 篩選要「測試類別」,現有零件只給方法名
severity: major
blocking: 是(綁定名是裸方法名時,分類別和填「類別.方法」都沒有資料來源)
引句:「一次指令跑每個測試類別的第一支。這一次要從頭建置」
- 守的測試清單只有平台、名字、條款(`_choice_guard` 的 `tests`)。`_choice_test_blobs` 只再給所在檔的物件編號,沒有類別。
- 條款常寫裸方法名(`[test:Refund]`,你們的 S8 那一列就是)。C# 的比對函式 `_choice_cs_bound_hit` 對裸名只比方法名。類別全名要跑完讀結果檔才知道。
- 但試連線是第一次跑,要先知道類別才能「每類別挑一支」。第 4 步「前一種填『類別.方法』」也一樣。
- 結果是 S9(一個類別 7 支只試 1 支)照現有零件做不出來。另一條路是從原始碼解析類別(巢狀類別、同名方法、一檔多類別),計劃沒把它列在「要新寫的」裡。
file: `scripts/lumos:115001`
file: `scripts/lumos:115367`
file: `scripts/lumos:37885`

### F4 `--run` 沒有範圍參數,現有的守衛測試零件要靠範圍
severity: minor
blocking: 否
引句:「隔離工作樹、要跑哪些測試、兩段式中斷(收程序、收工作樹)」
- `_choice_kill_guard` 與 `_choice_kill_base` 都要 `rng`。`--run` 的語法沒有 `--diff` 或 `--branch`,答案檔列的欄位也沒記起點。
- `--template --diff` 用了自訂範圍時,`--run` 只能走預設範圍,兩邊看的可能不是同一段。預設範圍在主線上或已併入主線時回原因、rc 2。
- 現有零件給的是這段範圍碰到的所有進行中計劃的測試,不是指令上那一份計劃的。要哪一種該寫明。
file: `scripts/lumos:113682`

### F5 「跟預期值表引句下限一樣」與程式不符
severity: minor
blocking: 否
引句:「少於四個字當沒講,跟〈預期值表〉引句的下限一樣。」
- 〈預期值表〉引原話的下限是 2 個實字(`_es_quote_kind`)。4 個字是來源格與回應引句的下限。
- 照「沿用」去接現成的引句判定,S3 的「免運」會被判成有講。比對只能借 `_so_flat` 和原話清單,下限要自己寫。
file: `scripts/lumos:23505`

### F6 為存活新增的測試沒綁進條款,永遠記不到「補了測試」
severity: minor
blocking: 否
引句:「再跑一次變成被抓到,而且正式碼沒變、測試檔變了,自動記。」
- 跑的只有計劃條款綁的測試。做事的 AI 看到提示後新寫一支測試、沒加 `[test:]`,重跑仍然存活。
- 這會讓「補測試」與「真漏洞」偏低。提示文字要講明新測試要綁到條款上。

最嚴重的是 major:blocking 共 3 條(F1、F2、F3),另有 3 條 minor。以上全部只靠讀計劃快照和程式碼得出,沒有跑任何測試或建置。
