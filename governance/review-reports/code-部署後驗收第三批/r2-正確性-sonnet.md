severity: minor

審查範圍:`D/r2-repair-code.patch` 的鉤子部分,在修後版 5eed1329 上讀完整函式。修前版 5c04c604 沒有另跑。

可執行的證據只有一項:`python3.14 scripts/test_lumos.py -k deploy_cluster` 在修後版是 98 passed、0 failed。這證明現有案例過關,不證明修復有效。

我想在臨時目錄實跑大小重現,但席位的 Bash 防護攔下了指令,所以 finding 1 只有算術,沒有實跑。

## Finding

1. 搬過來的舊基準讓叢集基準檔可能超過 2 MB,基準就停住不前進。

severity: minor
   blocking: 否

   引句:「new.update(_fb_carry(old, repos, start))」

   - 位置:``file: `scripts/hooks/claude/deploy-verify-hook.py` 的 `_cluster_fallback` 與 `_fb_save`(修後版約 2155-2210 行,上限常數在 1531 行)``。
   - 失敗場景:
     - 這次沒讀的 repo A、B,舊基準各有 6 個目標、每目標 500 個 Deployment、名字 253 字元。
     - 每個 repo 約 1 MB。這次收工讀 repo C 時,carry 把 A、B 原樣搬進 `new`。
     - 檔案超過 `_FB_BASE_MAX`(2 MB),`_fb_save` 回「整份沒寫」。
     - C 這次的補記已經寫進待驗收,基準卻沒前進。
     - 下一次收工又比出同樣的變化,又附加一筆同 `ts` 的重複補記。
   - 合約衝突:計劃〈大小〉寫「修剪之後最多 6 個目標、整檔約 1.1 MB」。搬過來之後上限變成「repo 數乘 1.1 MB」,文字沒更新。修前沒有 carry,A、B 會被整個修剪掉,所以不會發生。
   - 歸因:有證據的修復回歸。carry 是這次新增,修前整個 repo 被修剪,檔案不會累積。實際發生需要極端輸入,一般規模(每個 repo 數十到數百個短名字)遠低於 2 MB。
   - 查證:只做算術(3000 個名字、每筆約 330 位元組,約 1 MB 一個 repo)。實跑重現沒做,所以按規則不當 major。
   - 修法方向:carry 之後先檢查大小,超過就丟最舊的 repo,或把計劃的大小上限改成 repo 數乘 1.1 MB。

## 三問的回答

### ① 原問題的修復效果有何行為證據

以下各項我只做靜態走讀。修前與修後都沒有逐案跑,所以修前結果記為「未判定」。

| 修復項 | claim | input | expected | case_source | before | after | 歸因 |
|---|---|---|---|---|---|---|---|
| 開程序期間的訊號 | 開 kubectl 到登記之間收到的訊號,不會留下孤兒程序 | 訊號落在 `Popen` 與 `into.append` 之間,或 `Popen` 與 `_SPAWNING` 重設之間 | 該支群組被收掉,結束碼 0 | 走讀 `_spawn_kubectl`、`_bye`、`_fb_read`、`_Recorder._kubectl` | 未判定 | 兩個時間窗都走過:程序已在 `into` 內,`except BaseException` 會收;若訊號被記下,`_spawn_kubectl` 當場 kill 再 `SystemExit(0)`。成立 | 修後走讀成立;修前未判定 |
| 基準時刻在未來 | `prev["ts"] > start` 不補記,基準改成這次 | 基準 ts 為未來、版本已變 | 不補記、基準推到 start | `_fb_record`;`t_deploy_cluster_future_baseline` 通過 | 未判定 | 成立 | 修後走讀成立;修前未判定 |
| 沒讀的 repo 基準 | 舊基準原樣搬過來,只搬 7 天內且不在未來的目標 | 基準 repo A 的目標時刻是 1 分鐘前、8 天前、1 小時後各一 | 只剩 1 分鐘前那個 | `_fb_carry` 的條件式 | 未判定 | 條件式成立,與預期值表 S2 補一致。大小副作用見 finding 1 | 修後走讀成立;修前未判定 |
| 補記不帶 KUBECONFIG | `kubeconfig_env` 寫 None,長環境變數不再讓補記寫不出來 | 鉤子環境 KUBECONFIG 4000 位元組、一個名字版本變了 | 補記寫成功、擋下 | `_fb_lines`;`_verify_cmds` 只取讀指令記的那幾筆 | 未判定 | 成立。唯一讀者 1823 行(`_verify_cmds`)只看 `cmd_recs`,補記帶不帶都沒有讀者 | 修後走讀成立;修前未判定 |
| 怪型別補記 | `context` 或 `namespace` 不是字串時,不查 `seen`、整筆照留 | `context` 是 list、`namespace` 是 dict,另有名字清單夾 list 或全非字串 | 不丟 TypeError、照常要收據 | `_fb_keep`;`t_deploy_cluster_odd_record_types` 通過;`_problems` 對非字串走 unknown 分支 | 修前:原本拿 list 查 dict 會丟 TypeError,被 `swallow=True` 吞成放行 | 照留且要收據。成立 | 有證據的修復效果(原問題由程式碼推得,未跑修前) |

### ② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立

- `_spawn_kubectl`:找不到 kubectl(`missing`)、`OSError`、一般路徑三種都走 `finally` 重設 `on`;訊號旗標只在 `sig` 為真時才丟。
- `_Recorder._kubectl`:`proc` 為 None 時 `got` 是空的,`_close_stdout` 無事。逾時與超量走 `got[0]`,只有 `_spawn` 把程序放進 `got` 才安全;正式路徑成立,沒有不傳 `into` 的呼叫端。
- `_close_stdout`:只接 `OSError`,關已關的管道是 no-op,成立。
- `_fb_read`:`into=live`,中途例外收全部 `live`,成立。
- `_fb_keep`:空名字清單現在整筆照留,修前是丟掉。這與計劃「一個字串名字都沒有的整筆照留」一致。正式流程不會產生空清單,只可能來自檔案被改壞。
- `_fb_record` 與 `_fb_carry`:同回合收工兩次時,第二次 `prev["ts"]` 小於或等於 `start`,正常比對。時鐘倒退時只漏比、不誤擋,是計劃接受的取捨。
- NaN 與 inf:`_fb_load` 用 `_num`,含 `isfinite`,讀進來就擋掉,時刻比較不會被 NaN 騙過。
- 單一目標讀不到時 `slot[key] = prev` 保留舊資料。這條路徑 `_fb_carry` 沒動。

### ③ 新發現的同一案例在修前、修後各是什麼結果

- finding 1:修前沒有 carry,未讀的 repo 被整個修剪,不會累積超過 2 MB。修後依算術會超過,但沒有實跑。
- 修前、修後都沒有逐案實跑,歸因欄寫的是走讀結論。

## 未驗範圍

- 沒實際送訊號驗證孤兒程序。
- 沒有逐 hunk 比對測試補丁 `D/r2-repair-tests.patch` 與預期值表的每個補充輸入,只看了通過狀態。
- 圖譜鏡頭:`LUMOS-IMPACT` 沒附固定席筆記,依指示略過。
- 角色鏡頭:
  - 對外 API 相容:鉤子輸出格式沒變。待驗收新增行的 `kubeconfig_env` 由字串變 null,舊版鉤子讀它仍是 `.get()` 可空,不影響。
  - 授權:本批沒有新增或改動端點,不適用。

總結:最高等級 minor,會擋下的 0 條
