severity: major

審查 `r1-code.patch` 的資源鏡頭,結果是 1 條 major、1 條 minor,另有固定席說明與最壞時間量測。固定席節點這次沒附(鏡頭計算超時),所以固定席的逐條判定只能照派工詞第 4 點本案鏡頭答。

量測用假 `kubectl`(`sleep 100`,另叫起一個子程序)與 6 個目標的清單。數字都是我在隔離目錄實跑的。

**實測**
- **只讀叢集、6 支全卡住:** 收工共 4.6 秒,收掉後沒有任何 `kubectl` 或其子程序殘留。
- **最壞路徑:** 6 支全卡住,加上已有叢集補記的待驗收而擋下。假 `lumos` 在收到 `--via-cluster` 時睡 4.9 秒再以結束碼 2 回,第二次不帶旗標的記帳卡到逾時。
  - 總共 10.7 秒,低於外層 15 秒。
  - 擋下輸出在記帳之前就寫出去了。
  - 基準檔是用暫存檔加換名寫的,不會寫一半。
- **訊號:** 讀叢集 1.5 秒時分別送 SIGTERM、SIGINT、SIGHUP,結束碼都是 0、程序都收乾淨。
- **比對成本:** 500 個名字比對 400 張收據,每組約 0.11 秒。`_fb_lines` 切 500 個名字約 0.03 秒,沒有二次方問題。

**1. 收掉 kubectl 的守衛沒有任何測試,改壞照綠**
severity: major
blocking: 是
- 位置:`deploy-verify-hook.py` 的 `_fb_read`,在 diff 的 759 到 762 行。
- 場景:有人刪掉 `except BaseException: _kill_groups(live, _FB_GRACE); raise` 和逾時後的 `_kill_groups([p for p in live if p.poll() is None], _FB_GRACE)`。這是「逾時、收到訊號、例外時不留孤兒」的唯一機制。
- 為什麼測試抓不到:`t_deploy_cluster_fail_open` 的 E、F 兩段只量耗時、事件種類、基準沒動,沒有檢查 kubectl 是否還活著。收工那邊沒有任何測試檢查 kubectl 是否被收掉,也沒有 SIGTERM 測試。只有讀指令那邊的 `t_deploy_hook_kustomize_timeout_kills_children` 有檢查子程序死活。
- 重現:我在 scripts 的複本裡把這兩段拿掉,跑 `python3.14 scripts/test_lumos.py -k deploy_cluster`,結果 `65 passed, 0 failed`。同一份被改壞的鉤子對 6 支卡住的假 kubectl 收工後仍有 12 個程序存活(6 個 `sh` 加 6 個 `sleep`),手動清掉後確認歸零。
- 引句:「    _kill_groups([p for p in live if p.poll() is None], _FB_GRACE)」
- 修法方向:加一條測試,對假 kubectl 記下 pid 與子程序 pid,逾時後和送 SIGTERM 後都用 `os.kill(pid, 0)` 確認已不在。

**2. 登記進 `live` 之前的空窗**
severity: minor
blocking: 否
⚠ 沒能重現。
- 位置:diff 的 748 到 752 行,`_spawn_kubectl` 回來到 `live.append(proc)` 之間,加上 `Popen` 內部等 exec 的那幾毫秒。這段內收到 SIGTERM 會變成 `SystemExit`,`Popen` 的例外清理不會殺剛生出來的子程序,`live` 也還沒登記它。
- 另一個類似的空窗:762 行的收掉本身在 `try` 之外,那一刻來訊號就跳過收掉。
- 孤兒的存活上限:`--request-timeout=3s` 只管連線與請求,管不到憑證外掛卡住,所以不保證 3 秒內就死。
- 引句:「                live.append(proc)                    # 開出來就登記:中途收到訊號也收得到它」

**固定席與本案鏡頭判定**
- **「內層明顯小於外層」:仍成立。**
  - 內層是 15 × 0.7 = 10.5 秒。
  - `_left_secs()` 沒有 1 秒下限,讀取窗口是 `min(5, 剩餘 − 6)`,不到 1 秒就整段不讀並記 timeout。實測最壞 10.7 秒,離外層 15 秒還有餘裕。
- **「逾時走自己的 fail-open」:仍成立,只要每一層都走自己的逾時。**
  - 外層沒被觸發過,擋下輸出先寫出去,記帳逾時只記存活事件。
  - 記帳重試走 `_inner_budget`(下限 1 秒),所以第二次記帳最多 1 秒。
- **讀指令那段改用抽出的共用函式:** 時間行為沒變。`_left_secs` 與原來的 `_left` 公式一字不差,`_read_capped` 的邏輯一樣,`_kill_group` 多一個「先送訊號、再等 2 秒」的拆法,對單支沒差。
- **記憶體:** 6 × 4 MB 同時在記憶體(含 `b"".join` 約 48 MB),`_fb_parse` 一次只處理一個。屬於可接受的上限內,不算洞。

**統計:** max severity 是 major,blocking 1 條(第 1 條),另有 1 條 minor 不擋。

審查材料:`/Users/enzo/harness/lumos-toolchain-驗收第三批/governance/review-reports/code-部署後驗收第三批/r1-code.patch`。我的臨時目錄 `/tmp/lumos-seat-work/code-部署後驗收第三批/資源-sonnet` 已照字面指令刪掉。
