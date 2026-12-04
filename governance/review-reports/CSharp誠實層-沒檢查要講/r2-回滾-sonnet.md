severity: major
1. 回退節的簽章步驟寫得不對:漏了 pre-push,而且沒說還原後是否真的需要重簽
severity: major
blocking: 是(照字面做會讓推送被擋,或做出多餘、不可逆的簽章寫帳)
- 位置:〈回退〉與範圍 5。
- 事實:`scripts/hooks/pre-push` 本身就是錨點檔。
  - file: `scripts/lumos:39548`(`ANCHOR_FILES` 含 `scripts/hooks/pre-push`)
  - file: `governance/anchor-baseline.json:7`
  - 驗證器登記處的註解寫「anchor verify 會直接擋推送……那道★永遠不可跳★」(`scripts/lumos:39562` 附近)。
- 問題一:範圍 5 改了掛鉤(抽 `_cl_ok_forward_re`),但全文沒有一處說「改掛鉤要 `lumos anchor approve`」。〈回退〉只提「測試檔錨點」。實作者照 spec 做,掛鉤雜湊跟 baseline 對不上,推送會被擋。
- 問題二:〈回退〉的步驟邏輯不通。
  - 若 baseline 與兩個錨點檔同在一個功能提交,還原整個提交就會把 baseline 和檔案一起退回舊值,不需要重簽。
  - 若 baseline 在別的提交(例如 anchor approve 單獨提交),還原後 baseline 才會跟實檔脫鉤。此時要重簽的是 test_lumos.py 和 pre-push 兩支,不是只有測試檔。
  - spec 沒說是哪一種,也沒說順序(先還原再簽,還是反過來)。
- 副作用:`cmd_anchor_approve` 會重算全部錨點,重寫 `approved_at` 與 `note`,並寫治理帳(`scripts/lumos:41955` 起)。「多簽一次」會留下多餘的簽章紀錄。
引句:「改過測試總檔,所以要重簽測試檔錨點(`lumos anchor approve`,要使用者在對話裡核可)」
引句:「推送前掛鉤只抽了具名變數、關鍵字沒變,新舊版本混用都照樣轉印。」

2. 還原功能提交後,計劃筆記還留著 `[test:]` 綁定,會變成壞引用
severity: major
blocking: 是(還原後閘會紅)
- 位置:〈回退〉與〈驗收條款〉。
- 問題:計劃已在凍結提交 89636b9 單獨存在,審查席讀的就是那一版,所以計劃筆記大概率在功能提交之前。「還原功能提交」只會移除測試與程式。
- 重現:還原後 S1 到 S5 的 `[test:t_honest_*]` 指向不存在的測試。
- 後果:筆記測試綁定存在性檢查會紅,CLAUDE.md 寫「筆記測試綁定要存在」。S6 的 `[manual:]` 也留著。
- 缺口:〈回退〉沒說計劃要不要標 `[status:superseded]`,也沒說 lands_in 四篇 Systems 筆記(含這輪新加的 `Systems/bound-tests-gate`)怎麼回寫。範圍 6 的手冊和 `_TG_LIMITS` 改動也沒列進還原清單。
- 備註:如果計劃筆記和功能同提交,這條自動消失。spec 沒說,標 ⚠。
引句:「還原功能提交,再照順序做兩件事」

3. 範圍 5 沒指定具名變數的定義位置,`set -u` 下可能讓整個掛鉤中止
severity: minor
blocking: 否(spec 沒有明說,屬實作缺口;沒有已重現的失敗)
- 事實:掛鉤第 19 行是 `set -u`(`scripts/hooks/pre-push:19`),放行轉印在 `scripts/hooks/pre-push:687`,且在 rc=0 的 else 分支內。
- 問題:spec 只說「抽成一個具名變數」,沒說變數定義在檔頭還是分支內。若定義在跟使用處不同的條件分支裡,走另一條路徑時就是 unbound variable,掛鉤直接死掉,所有推送被擋或失控。
- 缺口:測試只驗「從掛鉤檔讀出變數」,抓不到這種執行時序問題。
- 另一處:719 行另有一條不同樣式(含「沿用結果」)的 grep,spec 未提,屬範圍外,無影響。
引句:「推送前掛鉤放行路徑的過濾樣式抽成一個具名變數(`_cl_ok_forward_re`,內容一字不改)」

4. `_sc_changed_files` 加逾時參數:簽名預設值沒寫,而且該函式不處理 TimeoutExpired
severity: minor
blocking: 否(兩個既有呼叫端用位置參數,加帶預設值的參數不會壞)
- 事實:目前簽名是 `(rr, git_range, vrel)`,內部只 `except OSError`。
  - file: `scripts/lumos:17155`
  - file: `scripts/lumos:17160`
  - 既有呼叫端:`scripts/lumos:17278` 與 `scripts/lumos:85439`(後者以 `None` 傳 `vrel`)。
- 問題一:spec 沒寫新參數的預設值(應為 None,維持舊行為)。若實作成必填,兩個既有呼叫端會 TypeError。
- 問題二:`subprocess.TimeoutExpired` 不是 `OSError`。spec 要求「git 讀不到、逾時或任何例外,回『算不出來』與原因」,並由共用判斷負責接。但如果實作者把逾時處理放進 `_sc_changed_files`,也要跟它現有的 `(None, 原因)` 回傳慣例一致。spec 沒講由誰接。
- 還原:簽名變動跟功能提交一起還原,無殘留。
引句:「沿用小改動閘的 `_sc_changed_files`(`--numstat -z`、`core.quotePath=false`,中文、空白、換行檔名照原樣,改名有新舊兩個路徑,二進位檔有標記),加一個逾時參數(推送判定給 20 秒上限)」

5. 消費專案新舊混用
severity: minor
blocking: 否(新舊混用的轉印行為,在現有證據下成立)
- 新掛鉤配舊主檔:變數就在掛鉤自己內,樣式內容不變,沒有問題。
- 舊掛鉤配新主檔:新主檔的提醒行都以「提醒:」開頭(範圍 4 另寫「新增告警閘 not-checked、env-unavailable、自動放行三種」也改成「提醒:」開頭),舊樣式含「提醒」,都轉印得到。
- 但 〈回退〉「新舊版本混用都照樣轉印」只講轉印,沒講 `lumos update` 之後消費專案的 `.git/hooks/pre-push` 是否要重裝才換成新版。我沒找到 update 會自動重裝掛鉤的證據,⚠ 此點未驗。
- 還原時消費專案已複製的新版掛鉤會留著。因為變數化對行為無差,無害,但「不留殘局」那句話在這裡是真的有殘留,只是無害。
引句:「沒有寫檔或寫帳,不留其他殘局」

6. 範圍 4 的新狀態 `_codeloop_guard_verdict.last_unseen`
severity: minor
blocking: 否(函式屬性,不落地)
- 事實:現有 `last_*` 在每次呼叫開頭清空(`scripts/lumos:86490` 到 `86495`)。
- 問題:spec 已寫「開頭跟其他 `last_*` 一起清空」,對。這是純行程內狀態,還原無事。
- 唯一缺口:提早 return 的分支(`last_bound = None` 註解寫的就是這個)要確保 `last_unseen` 也在清空區段,spec 有寫,已讀,無 finding。

已讀,無 finding:〈用詞〉、〈範圍〉1 到 3 與 6、〈不做〉、〈實務隱患〉、〈依據來源〉、〈預期值表〉、〈天花板〉、〈審計修正紀錄〉。這些不屬回滾鏡頭,我沒逐條驗內容語意,只看有沒有留下殘局入口。

留下狀態的入口盤點:
- 錨點 baseline(掛鉤、測試檔):finding 1。
- 計劃筆記與 lands_in 四篇、手冊、`_TG_LIMITS`:finding 2。
- 掛鉤變數:finding 3。
- `_sc_changed_files` 簽名:finding 4。
- 消費專案已複製的掛鉤:finding 5。
- 函式屬性 `last_unseen`:無殘留(行程內)。
- 不寫檔不寫帳:除了 anchor approve 的簽章寫帳外成立。

最嚴重 severity: major,blocking 共 2 條。
