severity: clean

第 2 輪沒有找到跟既有做法不一致的地方。我讀了 diff、修補差異,並對照了 `governance/` 底下其他腳本與兩支測試檔的既有寫法。

**1. 分層與依賴方向**

- 腳本端只動了兩支腳本裡原有的 `lock_proc_start` 與 `holder_alive`(autonomous-loop.sh 裡叫 `lock_holder_alive`)兩個輔助函式,呼叫鏈沒變:取鎖段呼叫 `holder_alive`,`holder_alive` 再呼叫 `lock_proc_start`。沒有新增跨層直呼。
- 兩支腳本維持同源複製。`lock_proc_start` 與 `holder_alive` 的新增段兩邊逐字相同,只差縮排與函式名前綴,守衛 `t_daily_wrapper_lock_matches_source` 比對的特徵沒被打破。
- 測試端新增 `_lock_identity`、`_other_identity`、`_fake_skewed_ps` 三個模組層輔助函式,放在使用它們的測試類別或函式之前。位置與既有的模組層輔助函式一致:`scripts/test_autonomous_loop.py:957` 附近的 `_probe_hold_overlaps` 與 `_write_probe`,`scripts/test_lumos.py:75214` 前後的 `_wrapper_sandbox` 與 `_lock_race_hogs`。
- 兩支測試檔各放一份 `_lock_identity` 與 `_fake_skewed_ps`,互不 import。這符合派工詞說的現況,docstring 也寫明了「兩份寫法」。

**2. 命名與錯誤處理**

- 命名:輔助函式帶底線前綴(`_lock_identity`、`_fake_skewed_ps`),新測試叫 `t_daily_wrapper_lock_identity_ignores_clock_step`,都沿用 `t_daily_wrapper_*` 與 `test_lock_*` 的既有慣例。
- 錯誤處理:腳本端「問不出來就印空字串、回 2」的路徑沿用原有的 `|| echo ''` 與 `return 0` 寫法。`/proc` 讀不到時回空字串,與 `ps` 失敗時一致。
- 日誌:腳本沒有新增日誌輸出。測試端斷言的「正在跑」與「身分驗不出」是原有字串。
- 測試略過寫法:`scripts/test_autonomous_loop.py:1320` 用 `self.skipTest`,對得上該檔慣例;`scripts/test_lumos.py` 的新測試用 `raise _SrcOnly(...)`,對得上 `scripts/test_lumos.py:129` 的定義與既有用法。
- 子程序與暫存目錄:兩支檔裡新測試都用函式內 `import subprocess as _sp` 與 `import shutil as _sh`,結尾 `rmtree`,與鄰居一致。

**3. 第二種做法**

- 我在 `governance/*.sh` 與 `scripts/lumos` 搜過 `starttime`、`proc_start`、`lstart`、`boot_id`。`lstart` 只出現在這兩支腳本的鎖段,`boot_id` 只出現在這次新增的段落。`scripts/lumos` 讀 `/proc` 的函式用在別的地方(記憶體與 cgroup),跟鎖身分無關,沒有已存在的鎖身分函式可以重用。
- 沒有出現同一件事兩種寫法並存。腳本裡的舊格式(ps)與新格式(`linux:`)並存,是有意做的升級相容,不是兩套做法。
- 假 `ps` 的做法在兩支測試檔裡是新的,但專案裡原本沒有同功能的輔助函式可以對照。

不對齊共 0 條,其中 major 0 條
