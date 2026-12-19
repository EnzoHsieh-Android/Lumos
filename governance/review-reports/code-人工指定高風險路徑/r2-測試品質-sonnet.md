severity: major

## t1 補讀的版本讀不懂、而主要那一版沒有宣告檔,這一組沒被測到
severity: major
blocking: 是 補讀版本讀不懂時該升 high,這段判斷被改壞後整套測試仍全綠,是「該升沒升」方向
引句:「if res["state"] != "unreadable":」
- 改壞處:`_risk_paths_merge_extra` 裡把 `if res["state"] != "unreadable":` 改成 `if res["state"] == "ok":`。
- 改壞後主要那一版是 missing、補讀那一版是 unreadable 時,`state` 會停在 missing,不再升 high。
- 跑 `python3.14 scripts/test_lumos.py -k t_risk_paths_union_range_start`:`27 passed, 0 failed`。
- 再跑 `-k t_risk_paths_union_mainline_tips`:`42 passed, 0 failed`。兩支都沒紅。
- 原因:S50 讀不懂那組,主要那一版都是 ok(分岔點版有清單)。S51 讀不懂那組,孤兒分支終點版是空清單,也是 ok。
- 缺的輸入:本機 main 落後、分岔點版沒有宣告檔,而範圍起點版或主線頂端版的宣告檔是壞的。
- 計劃 `人工指定高風險路徑_計劃.md` 第 92 行寫「任一版讀不懂就整體照讀不懂處理」,這組輸入在規則範圍內。
- 這是修補造成的。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81706`

## t2 清單列的是簿記檔或卷證資料夾時,命中的檔被排除,這一組沒被測到
severity: major
blocking: 是 計劃明寫命中清單不套簿記豁免,把豁免放寬到命中判斷後測試全綠,屬「該升沒升」
引句:「hits = [f for f in names if _glob_first_match(nfc(f), paths) is not None]」
- 改壞處:`_risk_paths_match` 的 hits 加上 `not (f in _BOOKKEEPING_FILES or f.startswith(_BOOKKEEPING_DIRS)) and`。
- 跑 `python3.14 scripts/test_lumos.py -k t_risk_paths_`(整組 t_risk_paths_ 開頭的測試):`324 passed, 0 failed`,沒有任何一支紅。
- 計劃第 288 行寫「命中清單與改清單本身不套這個豁免」。
- 所有測試的清單樣式都是 `src/Payments/**` 或 `src/Catalog/**`。沒有任何一支把清單設成 `governance/**` 或 `docs/.governance-log.jsonl`,再只改這類檔。
- 後果:專案若宣告 `governance/**` 為敏感路徑,改了卷證卻不升級,測試看不出來。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81648`

## t3 範圍有改到清單檔本身,但算不出分岔點、淺層複製、git 讀不出、本機沒有主線這四條路,list_changed 的判斷沒被測到
severity: major
blocking: 是 在這四條路上把清單刪掉或清空,改壞後仍全綠,是「該升沒升」方向
引句:「if why != "no-base" and names is not None and _RISK_PATHS_REL in names:」
- 改壞處:改成 `if not why and names is not None and _RISK_PATHS_REL in names:`,也就是只有算得出分岔點時才算「改了清單」。
- 跑 `-k t_risk_paths_`:`324 passed, 0 failed`。
- 缺的輸入:no-common-ancestor、shallow、git-failed、no-mainline 這四種,範圍裡有刪掉或清空宣告檔的提交。
- 這四條路現有的案例,範圍裡都沒動到宣告檔本身。
- 實際後果:孤兒分支刪掉清單時,fallback 只看終點版。終點版沒有宣告檔,就判成不升。
- 計劃 S40 寫的是「這次範圍修改、刪除宣告檔」,沒有限定哪一種讀版本的路。
- 不是修補造成的,是這一包測試本來就沒蓋到。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81739`

## 已查過、無發現
- 其餘改壞後都有紅或與現有斷言對得上。
  - 範圍起點等於分岔點時不重複讀。
  - 補讀的版本多帶樣式才講「另併」。
  - 兩版都讀不懂時,理由講的是主要那一版。
  - 主線頂端與終點同一個提交時只讀一次。
  - 候選剛好 8 個照常、第 9 個改看終點版。
  - 同一個提交的候選只算一個。
  - 遠端底下更深一層的 main 或 HEAD 不算主線。
  - 補讀時 git 失敗改看終點版。
  - 懸空符號連結算讀不懂。
  - 工作目錄的宣告檔檔案代號有關。
  - 超深巢狀的 JSON 算讀不懂。
  - 256 KiB 邊界。
  - 200 條邊界。
  - 簿記豁免的近似路徑(`docs/` 與 `governance/` 底下不是帳本的檔)。
  - 兩個回傳點都接了敏感路徑結果。
- 這幾項我沒有實際改壞跑過,只讀過程式與測試後判斷有對應斷言:
  - 以上除了 t1、t2、t3 與標明跑過的幾項,其餘靠讀斷言對照。
  - 每一類「該升而沒升」的缺口,我只挑了最可能的路徑實跑。
- 穩定性沒發現問題:
  - 測試用的 git 呼叫沒有依賴時間或機器速度。
  - 建臨時專案用 `init -b main`,不受 CI 預設分支名影響。
  - 檔名含 NFD 與 `\u2028` 的案例,都是直接寫進索引,不靠檔案系統正規化。
  - `chmod(0)` 那組有判斷是否為管理者。
  - 最慢一支約 40 秒,上限 180 秒,餘裕約 4 倍。
- 圖譜固定席節點:這次沒附,不適用。
- 清理狀況:
  - 臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r2-測試品質` 已刪。
  - 我第一次紅燈留下的測試現場 `gctl-run-hgkrwi2f` 已刪。
  - 後續另一次紅燈(我跑了兩次同一個壞法)還留了一份 `gctl-run-*`,但那個資料夾和別的會談的混在一起,分不出哪個是我的,所以沒刪。
