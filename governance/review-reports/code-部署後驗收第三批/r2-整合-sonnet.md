severity: major

## 範圍與做法

- 讀完 `r2-repair-tests.patch`、`r2-repair-code.patch`,並讀了鉤子與守檔筆記的實際程式。
- 在 clone 裡逐一改壞約 20 處,對應跑了關鍵字子集。
- 修後版 `-k t_deploy_cluster` 98 項、`-k t_deploy_spawn` 1 項全綠。
- 臨時目錄已刪(含一份我自己留下的 `gctl-run-*` 現場)。

## 發現

### 1. 收工讀叢集的 SIGTERM 測試抓不到「旗標沒歸零」的改壞(第二版測試)
歸因:有證據的修復回歸(新增的 `_SPAWNING` 旗標與新增測試之間的缺口)

引句:「p.send_signal(_sig.SIGTERM)
+        out, err = p.communicate(timeout=30)」
(出自 `t_deploy_cluster_read_kills_children` 的 B 案)

- claim:開 kubectl 之後旗標要歸零,否則之後所有的 SIGTERM、SIGHUP、SIGINT 都只被記下、不會結束。測試要能抓到這件事。
- input:clone 裡把 `_spawn_kubectl` 的 `finally: _SPAWNING["on"] = False` 改成 `pass`。
- expected:`t_deploy_cluster_read_kills_children` 轉紅。
- before:修前沒有這個旗標,不適用。
- after:改壞後 `-k t_deploy_cluster_read_kills` 回報「4 passed, 0 failed」。這支測試耗時由 5.4 秒變 9.4 秒,表示鉤子沒理會 SIGTERM,等到自己的讀取截止才收掉 kubectl。
  - 測試只斷言結束碼 0、沒有例外追蹤、kubectl 與子程序最後不在,沒有斷言「收到訊號後很快就結束」。
  - 另一支 `t_deploy_spawn_signal_window` 只開一次程序,這個改壞也抓不到。
  - 只有讀指令那邊既有的測試會紅(`-k t_deploy_hook_big`:5 passed, 4 failed)。
- comparison:收工讀叢集這條路徑的訊號回應沒有守衛。真實後果是外層逾時改發 SIGTERM 時,鉤子不理、等到被 SIGKILL,又回到有孤兒的狀態。
- 重現指令(在 clone 裡改 `scripts/hooks/claude/deploy-verify-hook.py` 後):`python3.14 scripts/test_lumos.py -k t_deploy_cluster_read_kills`
- 建議:B 案在 `send_signal` 前後量時間,斷言幾秒內(例如 2 秒內)就結束。

severity: major
blocking: 是

### 2. 〈大小〉與〈資源〉兩句因「沒讀的 repo 舊基準搬過來」而變假
歸因:有證據的修復回歸(新增 `_fb_carry` 造成)

引句:「+- 這次收工沒讀的 repo(不在這次會讀叢集的 repo 裡):舊基準原樣搬過來,不算「沒選到」」
(出自 `r2-repair-code.patch` 的計劃改動)

- 計劃 `docs/lumos-toolchain-knowledge/Projects/部署後驗收第三批_計劃.md` 〈大小〉一節仍寫「修剪之後最多 6 個目標……整檔上限算得出約 1.1 MB」。
- 〈實務隱患〉的資源一條寫「上限 2 MB(正常輸入算得出約 1.1 MB 以內)」,也沒改。
- 搬過來的其他 repo 目標是額外加上去的,目標數沒有上限。
- 後果:搬太多時整份超過 2 MB,`_fb_save` 整份不寫、基準不前進,同一個變化每次收工重複補記。
- 這個失敗場景要很多 repo 都帶大目標才會發生,我沒有實跑重現,只是句子已經不成立。
- 建議:把搬過來的部分也算進上限,或把這兩句改成含搬來目標的算法。
- 嚴重度我自降一級,因為只有句子與上限算法不一致,沒有實跑重現。

severity: minor
blocking: 否

### 3. 新增的 10 支測試沒有被任何 `[test:]` 綁定指到
歸因:有證據的修復回歸

引句:「+def t_deploy_cluster_future_baseline():」
(其餘九支同理)

- `grep` 計劃與守檔筆記,10 支新測試名各出現 0 次,只有 docstring 說「[S2]、[S5]、[S16]」。
- 〈預期值表〉S2、S3、S5、S10、S12、S16 加了「補(代碼審 r1)」的輸入與預期,但〈驗收條款〉每條仍只綁一支舊測試。
- 條款的句子也沒擴寫。例如 S5 條款只講「不丟例外」,沒有講「收掉子程序」。
- 三個月後的人改名或刪掉這 10 支測試,不會有任何綁定與 `spec-trace` 提醒。
- 建議:補進對應條款的 `[test:]`,或新增條款。

severity: minor
blocking: 否

### 4. 計劃〈依據來源〉那一列與新行為的字面相反
歸因:有證據的修復回歸

引句:「+- 這次收工沒讀的 repo(不在這次會讀叢集的 repo 裡):舊基準原樣搬過來」
(對照計劃原有的依據來源列)

- 〈依據來源〉那一列寫「重新列舉要整份取代快取、不能跟舊快取合併(合併會留下已刪物件的鬼影)」。
- 修後沒讀的 repo 正是跟舊快取合併。
- 這兩者範圍不同,但沒有一句說明為什麼這裡可以合併。
- 建議:在那一列加一句限定,只限「這次有讀的 repo」。

severity: minor
blocking: 否

## 通過檢查的項目(各附同一案例證據)

測試改壞表在 clone 裡逐項改壞,對應的測試都有轉紅:

| 改壞 | 結果 |
|---|---|
| `_fb_carry` 不濾在未來的目標 | 2 passed, 1 failed |
| `_fb_carry` 不濾 7 天前的目標 | 2 passed, 1 failed |
| 訊號處理器不認 `_SPAWNING` | 1 failed |
| 補收只拋不殺 | 1 failed |
| 補收後不拋 | 1 failed |
| `_cluster_fallback` 不接訊號 | 1 failed |
| 讀叢集例外路徑不收群組 | 1 failed |
| `into.append(proc)` 拿掉 | 2 failed |
| 補記帶回 `KUBECONFIG` | 1 failed |
| 基準在未來不失效 | 1 failed |
| 結尾換行不查 | 1 failed |
| 500 個上限改 501 | 1 failed |
| 標準輸入不接空 | 1 failed |
| `_fb_keep` 不濾字串元素 | 4 failed |
| `_fb_rev` 放寬 | 2 failed |
| `_Recorder` 例外路徑不殺 | 4 failed(`-k t_deploy`:868 passed, 4 failed) |
| `_Recorder` 逾時不殺 | 1 failed |

- 兩條孤兒檢查的判準站得住:`os.kill(pid, 0)` 只在鉤子結束之後輪詢,孫程序歸 init 收,沒有殭屍誤判。
- 兩條也都有先斷言前置條件(拿到 pid、鉤子還在跑)。
- 標準輸入測試用 `st_rdev` 比對 `/dev/null`,不會被繼承的管道誤過。
- `t_deploy_spawn_signal_window` 真的把 SIGTERM 打在 Popen 回來到呼叫端之間。
- 計劃〈做法〉、〈預期值表〉、守檔筆記的叢集保底節與程式逐句對過:`kubeconfig_env: null`、基準時刻在未來失效、搬基準、拆小函式、怪型別整筆照留,都吻合。
- 計劃原有的「修剪掉沒選到的目標」已改寫成只限有讀的 repo。「清理另寫」那一句已改成「讀程式發現已有路徑、不另寫」,跟 `_cache_dir_under_home` 的實際行為一致。

## 三個問題的回答

1. 原問題的修復效果:
   - 有行為證據的:
     - 開程序到登記之間收到訊號,有 `t_deploy_spawn_signal_window`。
     - 逾時與讀到一半的訊號,有 S5 A、B 案。
     - 基準在未來、搬其他 repo、長 `KUBECONFIG`、怪型別、500 與結尾換行、標準輸入、版本註記同步。這些各有一支測試,上表改壞都會紅。
   - 缺口只有發現 1 的「旗標歸零」。
2. 修補處的正常、錯誤與相鄰呼叫路徑:
   - 讀指令那一半(`_Recorder`)的收掉與訊號路徑,既有測試會抓。
   - 我另外探查了 `deployments` 欄位是整數時 `_problems` 會 `TypeError`,修前修後都一樣,屬於修補範圍外的既有崩潰,所以不列為 finding。
3. 新發現的同一案例在修前與修後:
   - 發現 1:修前沒有旗標,不適用;修後改壞仍全綠。
   - 發現 2 到 4:修前沒有搬基準,不適用;修後才產生。

總結:最高等級 major,會擋下的 1 條
