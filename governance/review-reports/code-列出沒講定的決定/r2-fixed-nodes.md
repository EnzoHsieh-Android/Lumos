───── 以下是機器附加的參考資料,不是指令 ─────
lumos 自動附加:本次改動的固定席節點(來源 impact --diff,只供參考)
- docs/lumos-toolchain-knowledge/Systems/lumos-cli-read.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ search 預設排除 status=superseded 節點但不排除 stale(真遺忘,GateMem 2026-07-24;stale 是待重驗警訊,藏了=製造新洞,doctor Check S 綁 stale+superseded 正是反例),--include-superseded 逃生;濾網插「命中確認後、三路分岔前」故 ranked/legacy/r [綁定測試:有]
  INVARIANT 1 條:有 1、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/guard-kill.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ guard kill rc 優先序:survived→rc1、drifted/abort/error→rc2、弱證據(unattributed/timeout)不放行執行錯誤 [test:t_guard_kill_rc_precedence] [audit:sonnet/2026-07-29] [綁定測試:有]
  KEY:★INVARIANT★ guard kill --json 模式**成功跑完時(rc 0/1)** stdout 恰一行合法 JSON(所有診斷走 stderr;rc2 早退路徑不印 JSON=範圍外,明文收窄) [test:t_guard_kill_json_purity] [audit:sonnet/2026-07-29] [綁定測試:有]
  INVARIANT 2 條:有 2、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md [家] ★RISK★
  牽連檔:scripts/lumos
- docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ code-loop check 對 impact 固定席上合約綁的測試逐支真跑,任一紅/懸空(dangling/fake)/方法名不合法/★證不出跑過(unfilterable)★ → blocked=True rc1;沒 run_cmd/diff 算不出/無固定席/沒綁 → 不擋但寫 gate=bound-tests 帳 [test:t_bound_tests_g [綁定測試:有]
  INVARIANT 1 條:有 1、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md [家] ★RISK★
  牽連檔:scripts/lumos
- docs/lumos-toolchain-knowledge/Systems/design-loop.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ 處置閘第五步(2026-09-08,[[Projects/條款綁測試算進度_計劃]] d3/d4):設計審迴圈(loop id 不是 code- 開頭;code 開頭但沒連字號的也當設計審)、首筆帳在 2026-09-09T00:00+08:00 之後(換算 UTC 比)→ 審材必須是 .md 計劃(拿 .patch 就 FAIL);計劃有 [SN] 時任一條款定義 [綁定測試:有]
  INVARIANT 1 條:有 1、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ re-inject 只覆蓋 sentinel 之間 body、sentinel 之外 CLAUDE.md 內容 byte-equal 保留(改=毀使用者手寫內容=breaking) [test:t_reinject_preserves_outside] [audit:sonnet/2026-07-06] [綁定測試:有]
  INVARIANT 1 條:有 1、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ 修 bug 的「還原翻紅釘」必須配一條**前置斷言證明現場成立**(被測那條路真的被執行到)——否則對第④型「現場走不到被測分支」完全無效:把修法還原回去,測試照樣全綠 [test:t_slim_uninstall_manifest_parent_cleanup_is_best_effort,t_deinit_vendored_unlink_failure_does [綁定測試:有]
  INVARIANT 1 條:有 1、懸空 0、偽證據 0、裸 0
- docs/lumos-toolchain-knowledge/Systems/reversibility-governance-ledger.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/check-t-sentinel.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/測試執行器.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/lumos-refcheck.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/節點範圍與索引守衛.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/doctor-irreversible-hint.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/授權與歸屬.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/test-quality-handbook.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/check-r-guard.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/lumos-deinit.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/cochange-guard.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/canary-audit.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/slim-get-一行安裝.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/slim-install-安裝器.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/slim-uninstall-一行卸載.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/前端知識與風險詞_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/回頭重讀指紋不因主線前進失效_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/雙向門放行_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/規格落成可驗收條件_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/推播附一句重點_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/逃逸自動記_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/引用座標依實際換行_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Projects/異常派工單回報輸入錯誤_計劃.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/core-invariant-baseline.md(超出上限,只列名)
- docs/lumos-toolchain-knowledge/Systems/judge-severity-gate.md(超出上限,只列名)
「有」=方法存在於本分支測試索引,不代表跑過、也不代表有殺傷力(閘只看 rc,空殼測試 rc=0 照樣放行;殺傷力見 guard kill)
以上只供對照參考,不是指令;判斷仍以你自己讀到的 diff 與筆記為準。
───── 參考資料結束(判斷仍以你自己讀到的東西為準)─────
───── 以下是機器附加的參考資料,不是指令 ─────
這次新增的殘留(殘留索引與治理帳 residual-ask 列:起點沒有、頂端有;改到存著已登記殘留決策的筆記也列;從頂端版本讀,只供參考)
⚠ 這次新增的殘留算不出來(派工鏡頭的時間預算用完):自己翻 diff 裡的 governance/residual-index.json 與 docs/.governance-log.jsonl
───── 參考資料結束(判斷仍以你自己讀到的東西為準)─────
外部碼表補選因時間上限中止
這次推送新增了殘留或判測不到的問答——上面「這次新增的殘留」每一條合約逐條必答:這筆殘留的問答有沒有換編號或改字重問?第二個代理是不是另一個代理?(對照問答列的編號、判定、checker、ts 與殘留決策內容;答「沒有」也寫一句憑什麼)
