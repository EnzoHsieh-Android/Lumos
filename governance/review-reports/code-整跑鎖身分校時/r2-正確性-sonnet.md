severity: minor

### F1 讀不到 boot_id 時整把鎖失效,沒有退回 ps
severity: minor
blocking: no
依據: file: `governance/daily-governance.sh:92-96`
位置:`governance/daily-governance.sh` 的 `lock_proc_start`,`governance/autonomous-loop.sh` 同一函式。
失敗場景:`/proc/self/stat` 可讀,但 `/proc/sys/kernel/random/boot_id` 讀不到(例如 /proc 只掛一部分的 chroot 或沙箱)。這時 `[ -z "$b" ]` 成立,函式回空字串。`write_pid` 看到空字串就 `return 1`,整份腳本永遠拿不到鎖。修前的 `ps lstart` 在這種機器上是能用的,所以這是新增的失效面。
歸因:未判定。我沒有能在 Linux 上遮掉 boot_id 的環境,**未能重現**,所以不升級。這是依程式推出的路徑,不是跑出來的結果。
引句:「[ -z "$s" ] || [ -z "$b" ] && { echo ''; return 0; }」

## 沒有 finding 的項目

**邊界(逐項走過)**
- 程式名含空白或右括號:`${s##*) }` 取最後一個 `") "`,後面全是數字欄位,第 22 欄是 `f[19]`,索引正確。
- `a || b && c` 的優先順序是 `(a||b) && c`,在 `set -euo pipefail` 下不會誤觸 errexit。
- pid 在 `kill -0` 與 `cat` 之間死掉:`s` 為空,回 2,走鎖齡兜底。
- `read -r -a` 的輸入有換行,回傳碼是 0。

**新舊互讀**
- 新程式讀舊 ps 格式的鎖:回 2,走鎖齡兜底。
- 反向(舊程式在 Linux 讀新格式的鎖):格式不等,回 1,會搶鎖。這只會在降版與持鎖者並存時發生,而且鎖目錄是跟著工作樹走的,所以我不報。

**兩支腳本同源**
- 兩份 diff 逐字一致,縮排除外。
- `t_daily_wrapper_lock_matches_source` 新增兩項,各檢查 `boot_id` 與 `"$wk" = "$gk"` 這兩個字串。

**其他測試與讀這兩支腳本的檔案**
- 我搜了 `start` 的寫入點:`scripts/test_autonomous_loop.py` 與 `scripts/test_lumos.py` 的全部寫入都已改用 `_lock_identity` 或 `_other_identity`。
- `scripts/lumos` 與 `scripts/scenario_probe.py` 只提到腳本名稱,不寫身分格式。
- `t_daily_wrapper_health_and_lock` 的 recycled-pid 那段不寫 `start`,靠鎖齡 7200 秒走兜底,不受格式影響。

**測試時序**
- 新測試用 `hold=4` 秒,中間依序跑兩個子行程。在 Docker 實測 4.1 秒跑完,沒有失敗。重負載下會不會超時,我沒測。

## 三問與案例證據

**① 原問題的修復效果有何行為證據?**
- Linux 上,修前 `1f32a3342` 的腳本配新測試:
  - 自主迴圈測試檔的 `-k lock` 跑 20 條,紅 2 條:`test_lock_identity_ignores_clock_step` 與 `test_lock_blocks_concurrent_run`。
  - `t_daily_wrapper_lock_identity_ignores_clock_step` 紅:持鎖者還活著,卻出現「發現殘鎖…,接管」。
- 修後 `5a4b22dad`:
  - `python3 -B -m unittest scripts.test_autonomous_loop` 整支 195 條,OK(skipped=1)。skip 的那條是「root 繞過權限位」,與這次無關。
  - `scripts/test_lumos.py -k t_daily_wrapper` 47 passed、0 failed。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 修補差異 `928387cbf→5a4b22dad` 只動測試,沒動腳本:
  - 把「鎖記的是別人」那幾處的假身分改成 `_other_identity`。
  - 把 `_fake_skewed_ps` 抽成共用函式。
- 修前 `928387cbf` 的腳本在 Linux 上讀到 `Mon Jan  1 …2001` 這種 ps 格式的假身分,會回 2、走鎖齡兜底而不接管。修補後的 `test_lock_not_yielded_to_recycled_pid` 與 `test_recycled_pid_is_detected_by_start_time` 改寫成 `linux:<boot>:0`,走到「確定不是」,在 Linux 修後綠。
- 修補差異的 `928387cbf` 腳本本身已含主修,所以拿 `928387cbf` 腳本配新測試不會紅,這是預期結果。
- macOS 修後本機跑 `-k lock` 20 條 OK,`t_daily_wrapper_lock` 24 passed。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- F1 沒有可重現的案例,修前、修後都是未判定。

**案例證據**

repair 案例:
- claim: Linux 上「鎖記的是另一個行程」要走到「接管」。
- input: 持鎖者 pid 活著、鎖齡 30 秒,`start` 寫成 `linux:<boot>:0`,檔案是 `test_recycled_pid_is_detected_by_start_time` 與 `test_lock_not_yielded_to_recycled_pid`。
- expected: 輸出「接管」。
- case_source: 作者既有案例,我有重跑。
- before(`928387cbf`,Linux): 這兩條測試在修前版本寫的是 ps 格式假身分,腳本會當成「認不出來」讓行,所以會紅。我沒有逐條單跑,屬推論。
- after(`5a4b22dad`,Linux): 20 條 OK。
- comparison: 修後通過是事實,「修前紅」只是依程式推論。
- attribution: 未判定。

preserve 案例:
- claim: 真正的持鎖者仍被認出來而讓行。
- input: `test_lock_blocks_concurrent_run`、`test_lock_identity_ignores_clock_step`。
- expected: 輸出「正在跑」,不拿到鎖。
- case_source: 作者既有案例,我有重跑。
- before: `1f32a3342` 的腳本在 Linux 上兩條都紅;`928387cbf` 的腳本在 Linux 上綠。
- after: Linux 與 macOS 都綠。
- comparison: 與預期一致。
- attribution: 未判定,沒有發現回歸。

**manifest**:`pitfalls` 與 `pitfalls-stack` 都是 0 筆,`lint` 與 `secret-scan` 沒檢查,所以沒有落在改動行上的條目。

**圖譜**:沒附固定席節點,所以沒有逐條必答項。我讀了 `docs/lumos-toolchain-knowledge/Systems/autonomous-iteration-loop.md`:d11 已標 `superseded_by` d13,正文與程式一致。d13 寫的「修前 60 輪 54 輪雙開」我無法獨立驗證。

總結:整份最高嚴重度為 minor,只有 F1 一條,而且未能重現。
