# 首輪派審前編排者自我變異(code-代碼審收尾順序 r1)

做法:在 git clone --shared 的副本上逐條改壞這次新寫的判斷分支,跑對應 -k 子集;存活的補斷言後在副本上重跑確認翻紅。驅動腳本與原始輸出留在編排者 scratchpad,這裡只留結果。

## 第一次(補斷言前)
```
M1 bj fallback 覆蓋目標分支票 [blind_judge_follows] :: SURVIVED rc=0 ['7 passed, 0 failed'] []
M2 evidence 不平移 [kt_sit_carry] :: KILLED rc=1 ['6 passed, 4 failed'] ["✗ ③平移後 77 落在新段 52-72 之外:清空、note 要重填  {'applies': True, 'variant': 'main', 'evidence': 'a.kt:65'}", "✗ ④對照:材料起點差 12、平移後 67 在新段內 → 平移、不加 note  {'applie
M3 不查舊材料範圍 [kt_sit_carry] :: KILLED rc=1 ['9 passed, 1 failed'] ["✗ ②b evidence 75 不在舊材料 60-70(平移 -18 後 57 雖在新段內):照樣清空、note 要重填  {'applies': True, 'variant': 'main', 'evidence': 'a.kt:57'}", '✗ FAILED t_kt_sit_carry_clea
M3b 不查新段範圍 [kt_sit_carry] :: KILLED rc=1 ['9 passed, 1 failed'] ["✗ ③平移後 77 落在新段 52-72 之外:清空、note 要重填  {'applies': True, 'variant': 'main', 'evidence': 'a.kt:77'}", '✗ FAILED t_kt_sit_carry_clears_unknown_where(1 條斷言)']
M4 carried_from 不驗來源分支 [blind_judge_follows] :: KILLED rc=1 ['6 passed, 1 failed'] ['✗ ⑤carried_from 指到沒有表態紀錄的分支:rc2、講來源分支沒有表態紀錄  [lumos] 情境題出處的生效日被環境變數覆寫為 9999-12-31(LUMOS_KT_SIT_SPEC_SINCE;原本是 2026-11-13)', '✗ FAILED t
M4b carried_from 同分支不拿掉 [blind_judge_follows] :: SURVIVED rc=0 ['7 passed, 0 failed'] []
M5 已在主線改 fail-open [codeloop_check_local_range] :: SURVIVED rc=0 ['9 passed, 0 failed'] []
M5b 本機主線不排除自己 [codeloop_check_local_range] :: KILLED rc=1 ['8 passed, 1 failed'] ['✗ ③在主線上、遠端沒有主線:本機與推送都從空樹算  local=None push=4b825dc642cb6eb9a060e54bf8d69288fbee4904..fa855befd4f09025977af8cfa1f364b8eb854ef5', '✗ FAILED
M5c 不加本機主線 [codeloop_check_local_range] :: KILLED rc=1 ['8 passed, 1 failed'] ['✗ ⑥本機 main 領先遠端:本機起點是本機 main  local=2a369a4196b7ea8e3a0c7d3d33b96dafb2bf3962..HEAD lm=adc34696', '✗ FAILED t_codeloop_check_local_range_matc
M6 push 解析不比分支名 [codeloop_check_local_range] :: SURVIVED rc=0 ['9 passed, 0 failed'] []
M6b 不讀 @{push} [codeloop_check_local_range] :: SURVIVED rc=0 ['9 passed, 0 failed'] []
M7 增量不問 push-range [prepush_incremental] :: KILLED rc=1 ['2 passed, 2 failed'] ["✗ ①一般增量:範圍是 遠端舊值..頂端、問過 push-range  ['be5008cb940e37a1ff29de703bc5f9c9d1b4fe8b..6019191e2f1e64638d0f37fb48f52cc602bcd50e'] ['python-path', 
M7b 找不到舊值也問 push-range [prepush_newbranch_tip_on_main] :: KILLED rc=1 ['2 passed, 1 failed'] ['✗ ⑤遠端舊值本機找不到:照舊空樹,擋  anchor: 還沒有基準線,驗證器防竄改檢查未啟用——建立後才生效:', '✗ FAILED t_prepush_newbranch_tip_on_main(1 條斷言)']
M8 簽出比對反向 [prepush_warns_checkout] :: KILLED rc=1 ['2 passed, 2 failed'] ['✗ ①簽出 f、推 main:印簽出與被推版本不同  anchor: 還沒有基準線,驗證器防竄改檢查未啟用——建立後才生效:', '✗ ②簽出 f、推 f:不印  anchor: 還沒有基準線,驗證器防竄改檢查未啟用——建立後才生效:', '✗ FAILED t_prepush_warns
M8b 刪除也提醒 [prepush_warns_checkout] :: KILLED rc=1 ['3 passed, 1 failed'] ['✗ ④刪除遠端分支:不印  anchor: 還沒有基準線,驗證器防竄改檢查未啟用——建立後才生效:', '✗ FAILED t_prepush_warns_checkout_mismatch(1 條斷言)']
M8c 標籤也提醒 [prepush_warns_checkout] :: KILLED rc=1 ['3 passed, 1 failed'] ['✗ ③推標籤:不印  查員之前,先看這次改動牽連到哪些筆記(出過事故、帶硬合約,或是改到的檔的家,一定要看):', '✗ FAILED t_prepush_warns_checkout_mismatch(1 條斷言)']
M9 首推合併不講 [merge_side_first_push] :: KILLED rc=1 ['1 passed, 1 failed'] ['✗ ①合併提交、範圍從空樹算:擋下原因講遠端還沒有這個分支、給 --carry --branch  擋下:這次改動有 2 題效能檢核適用,但表態不完整(1 處)——分支 main,版本 85d185d0。', '✗ FAILED t_merge_side_first_push_says_wh
M9b 非合併也講 [merge_side] :: KILLED rc=1 ['30 passed, 1 failed'] ['✗ ②一般提交:照擋、不多那句  ⚠ code-loop check: BLOCKED——這次高風險改動還不能推(分支 main,版本 f5d04cf3):tier=high 且無留痕(尚未跑 code-loop pass/skip);推送範圍從空樹算(遠端還沒有這個分支),認不了合進來那一側;在這個分支用 `
M10 測試檔判法恆假 [fix_check_test] :: KILLED rc=1 ['7 passed, 1 failed'] ['✗ ①只改測試、at 填產品碼:原因接 test-gap 提示  [fix-check] code-fx r1:✗ 沒過:record(0.2s)(修正前 12520788 → 修正後 c8e1a698)', '✗ [record] 組 G1 第 1 條路徑:標了已修,但 prod.py 在 base
M10b 測試檔判法恆真 [fix_check_test] :: SURVIVED rc=0 ['8 passed, 0 failed'] []
M11 點名不截 [record_expired] :: KILLED rc=1 ['3 passed, 1 failed'] ['✗ ②七支非簿記檔:列 5 支、還有 2 支  記錄 sha 8e144337 之後動了代碼(非純簿記增量):m1.py、m2.py、m3.py、m4.py、m5.py、m6.py、m7.py', '✗ FAILED t_record_expired_names_files(1 條斷言)']
M11b 簿記夾程式檔不點名 [record_expired] :: KILLED rc=1 ['3 passed, 1 failed'] ['✗ ③簿記資料夾裡的程式檔照列  記錄 sha 3e7d2bd9 之後動了代碼(非純簿記增量):', '✗ FAILED t_record_expired_names_files(1 條斷言)']
M11c 點名不跳脫 [record_expired] :: SURVIVED rc=0 ['4 passed, 0 failed'] []
M12 過期判定恆假 [finish_order] :: KILLED rc=1 ['8 passed, 2 failed'] ['✗ ⑤表態後改筆記再 check:過期訊息含收尾順序、你在第 4 步  擋下:這次改動有 2 題效能檢核適用,但表態不完整(1 處)——分支 feat,版本 e22f9262。', '✗ ⑥code-loop pass 因表態過期擋下:含收尾順序、你在第 6 步  擋下:這次改動有 2 題效能檢核適用,但表
M12b 過期判定恆真 [finish_order] :: SURVIVED rc=0 ['10 passed, 0 failed'] []
M13 預設報告名 [reread_record_default] :: KILLED rc=1 ['0 passed, 3 failed'] ['✗ ①prepare 印預設報告路徑  ude-501/-Users-enzo-orca-workspaces-lumos-toolchain-shearwater/abe4deee-64ee-43ea-85c3-2a647e0b825a/scratchpad/tmp/gctl-run-ko
M13b 預設報告不在不擋 [reread_record_default] :: SURVIVED rc=0 ['3 passed, 0 failed'] []
M14 carried_from 條件反向 [blind_judge_follows] :: KILLED rc=1 ['5 passed, 4 failed'] ['✗ ①樣板的情境題寫 carried_from: feat/sit  None paces-lumos-toolchain-shearwater/abe4deee-64ee-43ea-85c3-2a647e0b825a/scratchpad/tmp/gctl-run-3s
M14b 不沿用舊 carried_from [blind_judge_follows] :: SURVIVED rc=0 ['9 passed, 0 failed'] []
M15 空表態不提示 [disp_template_carry_empty] :: KILLED rc=1 ['1 passed, 1 failed'] ['✗ ①讀不到那個分支的表態:stderr 提示加 --branch  要答的題 2 題(status 留空的那些);其餘已自動記未觸發。填完:lumos code-loop dispositions <這個檔>', '✗ FAILED t_disp_template_carry_e
M16 note 不清 [kt_sit_carry] :: SURVIVED rc=0 ['10 passed, 0 failed'] []
M17 bj 讀取不傳 fallback [blind_judge_follows] :: KILLED rc=1 ['7 passed, 2 failed'] ['✗ ③功能分支只判了段一:段二照擋缺盲判、段一不擋  `(只印還缺第一盲判的段;段多時分份,stderr 會說共幾份,其餘每份寫到各自的檔:`lumos code-loop blind-judge --template --missing --part 2 --branch
M18 阻擋時不印收尾順序(重讀) [finish_order] :: KILLED rc=1 ['9 passed, 1 failed'] ['✗ ④回頭重讀擋下:擋下訊息含收尾順序、你在第 2 步  rc=1 擋下:回頭重讀:這次改到的程式,有 1 篇守檔筆記這次也改了、還沒對照過這一版程式(已對照 0 篇)——前面的舊句可能被這次改動弄得不成立:', '✗ FAILED t_finish_order_hint_printers(1
M19 空樹起點不換 repo 空樹 [codeloop_check_local_range] :: SURVIVED rc=0 ['14 passed, 0 failed'] []
```
(M7b 第一次用 -k prepush 跑 109 支逾時,改 -k prepush_newbranch_tip_on_main 重跑,結果在上面。)

## 補斷言後重跑存活者
```
M1 bj fallback 覆蓋目標分支票 [blind_judge_follows] :: KILLED rc=1 ['8 passed, 1 failed'] ["✗ ⑥目標分支自己有票的段照用自己的票、不混後備的仲裁;整段沒票的段才用後備的票  {'aaaaaaaaaaaaaaaa': {'D-1': {'first': {'applies': False, 'reason': 'feat-a'}, 'arbiter': {'a
M4b carried_from 同分支不拿掉 [blind_judge_follows] :: KILLED rc=1 ['8 passed, 1 failed'] ['✗ ⑦carried_from 等於寫入分支:rc0、紀錄不留 carried_from  [lumos] 情境題出處的生效日被環境變數覆寫為 9999-12-31(LUMOS_KT_SIT_SPEC_SINCE;原本是 2026-11-13)', '✗ FAILED
M5 已在主線改 fail-open [codeloop_check_local_range] :: KILLED rc=1 ['13 passed, 1 failed'] ["✗ ⑦頂端已在主線上:起點是頂端、範圍 None、說明講已在主線  (None, None, '頂端已在主線(refs/remotes/origin/HEAD)上——沒有新東西')", '✗ FAILED t_codeloop_check_local_range
M6 push 解析不比分支名 [codeloop_check_local_range] :: KILLED rc=1 ['13 passed, 1 failed'] ['✗ ④b @{push} 指到別的分支:不拿它當舊值,起點照舊是分岔點  local=216c2dda237f60c07023965357f97195569e968d..HEAD m0=d187c63c m1=216c2dda', '✗ FAILED t_codelo
M6b 不讀 @{push} [codeloop_check_local_range] :: KILLED rc=1 ['13 passed, 1 failed'] ['✗ ⑤b pushRemote 指 fork:本機起點是 fork/f(推送目標的舊值),不是主線分岔點  local=1684df72bd639b9e18aa688a94a2871285d26f56..HEAD o1=5e435222 m0=1684df72', '✗
M10b 測試檔判法恆真 [fix_check_test] :: KILLED rc=1 ['8 passed, 1 failed'] ['✗ ③改到的檔沒有測試檔 → 不算;有 tests/test_x.py → 算', '✗ FAILED t_fix_check_test_only_hint(1 條斷言)']
M11c 點名不跳脫 [record_expired] :: KILLED rc=1 ['4 passed, 1 failed'] ["✗ ③b 檔名帶 ESC:原因句不含原始控制碼、改印 \\u001b  '記錄 sha 6cd5da43 之後動了代碼(非純簿記增量):e\\x1bx.py'", '✗ FAILED t_record_expired_names_files(1 條斷言)']
M12b 過期判定恆真 [finish_order] :: KILLED rc=1 ['10 passed, 1 failed'] ['✗ ⑦從沒表態擋下:不是過期、不印收尾順序  擋下:這次改動有 2 題效能檢核適用,但表態不完整(1 處)——分支 feat,版本 8521c197。', '✗ FAILED t_finish_order_hint_printers(1 條斷言)']
M14b 不沿用舊 carried_from [blind_judge_follows] :: KILLED rc=1 ['9 passed, 1 failed'] ['✗ ②b 在 main 上再 carry:樣板照帶 carried_from: feat/sit  None paces-lumos-toolchain-shearwater/abe4deee-64ee-43ea-85c3-2a647e0b825a/scratchpad
M16 note 不清 [kt_sit_carry] :: KILLED rc=1 ['10 passed, 1 failed'] ["✗ ④b 舊答案帶著上一輪的 note、這次平移成功 → 不留舊 note(編排者首輪自我變異:不清 note,上面照綠)  {'applies': True, 'variant': 'main', 'evidence': 'a.kt:67', 'note': '上一輪要重填的註記'}", '✗ FAI
M19 空樹起點不換 repo 空樹 [codeloop_check_local_range] :: KILLED rc=1 ['14 passed, 1 failed'] ['✗ ③b SHA-256 repo 在主線上、沒有遠端:從這個 repo 的空樹算  local=4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD e256=6ef19b41225c5369f1c104d45d8d85
```

## 統計
共 34 個變異:補斷言前殺掉 23、存活 11;補斷言後 10 個翻紅。剩 M13b(預設報告不在時不先擋)判等價:跳過那道會落到下一步讀檔失敗,同樣 rc2 並印出同一個路徑,行為沒差。
