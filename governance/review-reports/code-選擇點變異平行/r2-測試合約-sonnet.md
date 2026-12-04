severity: major

審查席:code-選擇點變異平行/r2/測試合約-sonnet。範圍是 r2-pack-test1.patch(測試檔前半)與 r2-pack-notes.patch,修補差異讀 r2-repair-notes.patch。實驗在臨時目錄用 `git clone --shared` 複本做,基準版是 50fe9fdcb。clone 有 `skills/` 目錄,基準版全綠。每次改壞前清過 `__pycache__`。我沒有改 repo,也沒有做「子程序不再開子程序」那類防遞迴的改壞。收尾的刪除指令已跑。

## T1 修補新加的「壞法數少於設定值時不印 CPU 只夠」沒有測試守
severity: major
blocking: 是
file: `scripts/lumos` 的 `_choice_shard_count`;計劃〈範圍〉1 份數那一條(修補差異 r2-repair-notes.patch 約第 41 行)。

具體失敗場景:這一輪修補把條款改成「份數只因壞法數少於設定值而變小時不印(那行字講的是 CPU,壞法不足時印它反而不實)」。把判斷式 `cap < min(want, mutants)` 改回 `cap < want`,輸入 (設定 3、壞法 1、可用 10 核、每份 5 核) 就會印「要求 3 份,CPU 只夠 2 份」。這是 CPU 沒有不夠卻謊報瓶頸,而且正是這輪修補要擋的錯。

重現:在臨時複本改壞後跑 `python3.14 scripts/test_lumos.py -k choice_kill_parallel`,結果 158 passed, 0 failed(跑了 8 分鐘);另跑 `-k choice_kill_shares`,23 passed, 0 failed。
- `t_choice_kill_shares_cap` 只斷言 `_choice_shard_count(3, 1, 16, 5)[0] == 1`,沒看 `why`。這組輸入的 cap 是 3,本來就不會觸發那行字。
- 沒有任何測試用 cap 小於設定值、但 cap 不小於壞法數的輸入。

歸因:有證據的修復新增行為,缺測試。修補前沒有這條行為,所以不是回歸。

建議:在 `t_choice_kill_shares_cap` 補 `_choice_shard_count(3, 1, 10, 5)` 並斷言 `why == ""`。

引句:「份數只因壞法數少於設定值而變小時不印(那行字講的是 CPU,壞法不足時印它反而不實)」

## T2 S19 同時追加的測試用固定睡 1.5 秒當起跑柵欄,抓「逐段寫」不穩
severity: minor
blocking: 否
file: `t_gate_event_concurrent_append`(測試前半),引句:`_time.sleep(1.5)   # 三支都載完模組再一起開跑`

失敗場景:程序載入慢過 1.5 秒或機器忙時,三個程序不同時開跑,「逐段寫」的改壞抓不到。
- 實測:把 `_ledger_write_once` 改成每 1000 位元組一次 `os.write`,連跑 9 次,8 次紅,1 次 `7 passed, 0 failed` 照綠。
- 方向是只會漏抓,不會誤紅。

建議:改成每個子程序載完模組就寫就緒檔,父程序等三個檔都出現再放行。

## T3 S3 沒釘子程序指令裡的 `--max-seconds` 值
severity: minor
blocking: 否
file: `t_choice_kill_shard_slices`,`scripts/lumos` 的 `_choice_shard_cmd`。

把 `"--max-seconds", f"{max(1.0, secs):.3f}"` 改成固定 `"1.000"`,`-k choice_kill_shard_slices` 16 passed, 0 failed。程式註解說這值只當備援,實際以 `LUMOS_CHOICE_SHARD_SECS` 為準,所以只算覆蓋可以更完整。

## T4 筆記小處
severity: minor
blocking: 否

1. 預期值表 S5 列寫「另案批次編號 xyz」,測試實際用的是 `1/2:abc` 與 `0123456789ab`(對照組)。表與測試的輸入對不上,屬措辭問題。
2. 條款 S25 說「`_choice_shard_cpus` 應一次都沒被呼叫」。測試用的是兩次 plan 共用的累計計數,斷言 `len(calls) == 1`,也就是 0 次加 1 次。結論成立,但判準綁了呼叫順序。

筆記格式與引用:計劃與系統筆記新增的 WHY 行都有 `[出處:]` 與 `[因:]`,REVISIT 行格式正確。計劃裡所有 `[test:]` 指到的測試函式都存在於測試檔,沒有缺漏。

## 對照紀錄(逐條驗收的改壞結果,都在臨時複本做)
下列改壞都讓目標測試紅,是有效守衛。

- **S28(`t_choice_kill_parallel_ledger_short_write`):**
  - 不核寫入長度:3 條紅。
  - 新檔 mode 改 0o600:權限條紅。
  - 開檔例外改成不接 OSError:例外那條紅。
- **S12(`t_gov_choice_stats_batch`):**
  - interrupted 改成取全部:紅。
  - secs 改加總:2 條紅。
  - 拿掉型別檢查 `ok(ck)`:丟例外而紅。
- **S2(`t_choice_kill_shares_cap`):**
  - 不取 min:4 條紅。
  - cap 不取整:2 條紅。
- **S33(`t_choice_kill_parallel_net_secs_line`):**
  - 拿掉份號齊全檢查:5 條紅。
  - 拿掉 ran ≥ 5:2 條紅。
  - 拿掉排除 interrupted:2 條紅。
  - 淨秒數取和不取大:紅。
- **S25(`t_choice_kill_parallel_shares_inputs`):**
  - 設定 1 也讀資源:紅。
  - 份數用截斷前的壞法數:2 條紅。
- **S3(`t_choice_kill_shard_slices`):**
  - 分疊改成連續段:紅。
  - 子程序指令掉 `--no-infect`:2 條紅。
- **S19(`t_gate_event_concurrent_append`):** 「逐段寫」9 次中 8 次紅(見 T2)。

引句:「S28 _gate_event 短寫 → False」(S28 測試斷言原文)

機器忙時偶發紅:前半沒有看到時間門檻或 sleep 造成的誤紅風險。S19 的 1.5 秒只會漏抓,S4 的時間重疊判準在每份跑 3 個壞法、各約 1 秒的條件下寬鬆。

三問回答:
- ①原問題修復效果:T1 之外,修補在筆記的改寫(時限提示、`_ChoiceShardSafeOut`、記憶體提醒末句)與測試能對上。記憶體末句有斷言 `cgroup 記憶體限額為準`。
- ②相鄰路徑:S1(兩個區塊)、S12、S33(份號不齊四種)的測試都在。
- ③同案例前後版本:T1 只在修後版有行為。修前版沒有「壞法不足時不印」這條,所以未判定回歸,只確認缺守衛。

未驗範圍:測試後半(S5 之後的中斷、轉印、停止類測試)與 `r2-pack-code.patch` 的實作正確性。

最嚴重 severity:major;blocking 共 1 條
