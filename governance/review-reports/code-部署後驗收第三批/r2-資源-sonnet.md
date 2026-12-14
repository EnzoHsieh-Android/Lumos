severity: clean

這輪修補在資源鏡頭下沒有找到會擋下的洞。我用假 kubectl 實際量過,修補前有孤兒程序,修補後沒有。

**實驗做法**:用 `git clone --shared` 放在我的臨時目錄,修前版是 `5c04c604c`、修後版是 `5eed13295`。假 kubectl 會開一個忽略 SIGTERM 的子程序再睡 60 秒,清單設 8 個叢集(收工只讀前 6 個目標)。每輪在鉤子啟動後 80 到 400 毫秒之間送 SIGTERM,共 40 輪,事後逐個 pid 檢查是否還活著。

**發現**:沒有達到 minor 以上的 finding。有一個我判為不標的觀察:

- 開程序期間收到訊號並記下,但 `Popen` 丟的不是 `OSError`(例如 `ValueError`)。這時 `_spawn_kubectl` 會在 `finally` 後直接往外丟,走不到 `if _SPAWNING["sig"]` 那行,訊號被吞掉。
- 我用 `/tmp/lumos-seat-work/.../swallow.py`(已隨臨時目錄刪除)重現過:`_SPAWNING` 留在 `{'on': False, 'sig': True}`,程序繼續跑。
- 之後只要再開一支 kubectl,那次開完就會補收並結束。
- 要觸發得讓 `Popen` 丟 `ValueError`,例如參數或 cwd 帶 NUL。目標的叢集代號與 namespace 經過字元規則過濾,我找不到實際進得來的路徑,所以不標。

**逐項回答鏡頭 1**

1. **訊號被吞掉的風險**
   - 記下之後 `Popen` 丟 `OSError` 或找不到 kubectl:都會走到補收那行,直接 `SystemExit(0)`,不會繼續跑到 15 秒被砍。
   - 連續兩個訊號:第二個在開程序期間也只是再記一次。開完補收後 `SystemExit` 往外走,`_fb_read` 與 `_kubectl` 的 `except BaseException` 會再收一次群組,重複 `kill` 無害。
   - 讀指令那半各種提早 return:`left<=0.2` 與 `kubectl==""` 都在開程序之前,不會留下程序。`_spawn` 回 `None` 時 `got` 是空的,`finally` 的 `_close_stdout(got)` 安全。
2. **逾時路徑的收群組對象**:`_kill_group(got[0])` 與 `proc` 是同一支,因為 `got` 在 `_spawn_kubectl` 內開完當場放進去。
3. **最壞收工時間**
   - 6 個目標全卡住、`--budget 15`,整支鉤子實測約 4.6 秒結束,12 個 pid 全收掉。
   - 讀叢集上限 `min(5, 10.5-6)` 沒變,修補只在送訊號的路徑多一次 `_kill_group`(最多等 2 秒)。
   - 內層預算 ×0.7 與逾時走自己的放行路徑都沒動。

**配對案例對照**

| claim | input | expected | before(`5c04c604c`) | after(`5eed13295`) | 歸因 |
|---|---|---|---|---|---|
| 開程序期間收到 SIGTERM 不留孤兒 | 6 目標假 kubectl,啟動後 0.08–0.4 秒送 SIGTERM,40 輪 | 0 個存活 pid | 2/40 輪留孤兒(i=5、i=35),各 2 個存活 pid | 兩次各 40 輪都是 0 個孤兒、0 次卡住 | 有證據的修復效果 |
| 6 目標全卡住,時間與清理 | `--budget 15`,kubectl 忽略 TERM 並留子程序 | 時間遠小於外層 15 秒、無殘留 | 沒另外量,這條路徑修補沒動 | 約 4.6 秒、12 個 pid 全收掉 | 沒有回歸 |

我另跑了 `python3.14 scripts/test_lumos.py -k deploy_spawn_signal_window` 與 `-k deploy_cluster_read_kills_children`,都通過。

**三問**

- **原問題修復效果**:有,見上表 2/40 對 0/40,另有 `t_deploy_spawn_signal_window` 的單點測試。
- **正常、錯誤與相鄰呼叫路徑**:讀指令那半(`_kubectl`)與讀叢集這半(`_fb_read`)都仍成立。差別是 `_fb_read` 不再自己 `live.append`,改靠 `into=live` 登記。
- **新發現案例的前後結果**:只有上面那個 `ValueError` 吞訊號的觀察。修前沒有 `_SPAWNING` 機制,所以這個案例不適用;修後見上面所述,不標。

**測試守衛的改壞檢查**:我沒有實際改壞程式再跑測試,下面是讀測試後的判斷。

- 把處理器改回在開程序期間直接丟例外:`wrap` 在 `Popen` 回來後才送訊號,會讓那支變孤兒,測試會紅。
- 拿掉 `into.append`:逾時路徑的 `got[0]` 會 `IndexError`,`_fb_read` 的 `live` 也收不到,`t_deploy_cluster_read_kills_children` 的逾時案例會紅。
- 只有「`finally` 之後到補收那行之間」那一點窗口沒有確定性測試,也講不出具體會讓測試放過的改壞。

**圖譜鏡頭**:這次派工沒有附固定席筆記,`LUMOS-LENS` 寫明沒附節點,所以沒有逐條可判的筆記。

**鎖**:`/Users/enzo/.cache/lumos/dispatch-lens/56734d59197ecdbc87ef7f0122228d4078fedf7b2706e73fbb252645c683bbde.json.warming` 不存在,沒有可刪的鎖。

我已照指令刪除自己的臨時目錄。修前版實驗留下的孤兒 `sleep` 在我開始清理時已經不在了。

總結:最高等級 clean,會擋下的 0 條
