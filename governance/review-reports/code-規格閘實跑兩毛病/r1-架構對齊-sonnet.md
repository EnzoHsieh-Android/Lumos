severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- 新碼都放在鄰居的位置。
  - `_test_ref_hit` 緊接在 `_test_ref_method` 與 `_platform_profile_of` 之後,`scripts/lumos:27939`、`27959`。
  - `_run_no_result*` 緊接在 `_ran_count` 之後,`scripts/lumos:79609` 一帶。
  - `_init_cs_*` 緊貼 Android 的 `_ANDROID_SKELETON_*`,`scripts/lumos:39686`。
- 依賴方向是單向的。
  - 九處呼叫端都往下呼叫 `_test_ref_hit`,沒有跨層直呼。
  - `_run_no_result` 重用 `_choice_cs_no_result`(`scripts/lumos:29848`)和 `_ran_count`,沒有另寫第二份判法。
- 棧別差異沒有散在共用函式裡。
  - C# 的分支只在 `_test_ref_hit` 靠 profile、`_run_no_result` 的 `_bound_is_cs`、`_init_run_cmd` 的 `tp == "csharp-xunit"`。
  - 最後一處的寫法跟既有 Android 的 `tp in ("kotlin-junit","java-junit")` 同形。
  - 沒有新增 `cmd_arch_template` 或 `if stack == "csharp"` 的散點。
- 圖譜筆記寫法跟鄰居一樣。四篇 Systems 的 PITFALL 都有出處、根因、修法、test 鍵。兩篇 Issue 的家和欄位也沒問題。

**2. 命名與錯誤處理:大致對齊,有一處小出入,見 a3。**
- 函式、常數、測試的命名都延續既有慣例。
  - `_RUN_NO_RESULT_TAG` 對照 `_NAME_COLLISION_TAG`。
  - `_CS_SKELETON_*` 對照 `_ANDROID_SKELETON_*`。
  - 測試名是 `t_*`,文件字串帶 `[實跑毛病 N]` 和「應抓到的錯」。
- 說明文字用了 `_kill_esc` 跳脫、截 200 字,跟 `_name_collision_reason` 一樣。
- 弱證據照規格閘既有慣例走 `v, why = "weak", ...`,跟 `_env_missing_why` 同一個寫法。

**3. 第二種做法:沒有 major,有兩處小的,見 a1、a2、a3。**

## finding

### a1 `_test_ref_hit` 宣稱「全檔唯一」,實際還有兩處旁路,守衛測試也看不到
severity: minor
blocking: 否
引句:「★全檔唯一拿綁定名比 methods_for(平台) 的地方★」
file: `scripts/lumos:57367`、`scripts/lumos:57380`、`scripts/lumos:85735`
- 失敗場景:
  - `scripts/lumos:57367` 的 `_mset` 先把 `methods_for(plat)` 存進區域變數。
  - `_judge` 再用 `method in mset else method.rsplit(".", 1)[-1]` 自己取方法段。
  - 這是原本就有的另一套取方法段做法,不在這份 diff 裡。
  - `t_test_ref_hit_cs_dotted` 的結構檢查正規式是 `\bin (?:self\.)?methods_for\(`。有人寫成「`mset = methods_for(p)` 再 `n in mset`」,測試照綠。
  - 所以「又有人寫整串比這條會紅」只對一種寫法成立,docstring 和 PITFALL 的「一律走它」說大了。
- 建議:docstring 改成「條款綁定與錨點比對走它」,並註明 `_judge` 的例外。⚠ 鄰居本身就不一致,是否要把 `_judge` 也收進入口,交編排者裁。

### a2 `_run_bound_tests` 帶出資訊的旁路出現第二種機制
severity: minor
blocking: 否
引句:「noresult = getattr(tails, "noresult", None)」
file: `scripts/lumos:79898`(簽名 `tails=None, reasons=None`)、`scripts/lumos:80319`
- 既有做法是每條旁路各一個明確參數。`reasons=` 就是顯式參數,`scripts/lumos:80319` 的 `_cs_why` 這樣傳。
- 新的 `noresult` 改成掛在 `tails` 的 dict 子類 `_BtTails` 上,再用 `getattr` 偷偷取。
- 失敗場景:呼叫端傳普通 `tails={}` 想要 noresult,不會報錯,只是靜默沒有這個旁路,而且 C# 結束碼非 0 時也不讀結果檔。
- 派工詞說「簽名不變」是刻意的取捨。所以只列 minor,維持現狀可以接受。
- 建議:至少在 `_run_bound_tests` 簽名旁的說明標明 tails 要傳 `_BtTails` 才有 noresult。

### a3 init 的 C# 佔位提示與 Android 的寫法分成兩種形狀
severity: minor
blocking: 否
引句:「def _init_cs_warn(cs_note, cfg_path):」
file: `scripts/lumos:39828`、`scripts/lumos:39829`
- Android 只在 `_init_config_skeleton` 裡一行 `note += _ANDROID_SKELETON_NOTE`,不另印提醒。
- C# 新增了 `_init_cs_note` 和 `_init_cs_warn` 兩個函式,另外多印一行 `⚠`。
- 派工詞說「比照 Android」,但出現了兩種形狀。
- 失敗場景:沒有,結果正確。只是下一個棧要補佔位時沒有單一範本可比。

### a4 測試另寫了一個 `_rrf_init`,既有的 `_init_skel` 已有同功能
severity: minor
blocking: 否
引句:「def _rrf_init(files):」
file: `scripts/test_lumos.py:116481`(`_init_skel`)
- `_init_skel` 已經是「寫檔、`_init_config_skeleton`、讀設定」。
- `_rrf_init` 多了兩個差異:要抓 stdout、跑完刪暫存夾。
- 這兩個差異本身有理由,而且 `_init_skel` 還會漏刪暫存夾。
- 失敗場景:沒有。只是同一個夾具有兩份。建議給 `_init_skel` 加一個可選的抓 stdout 做法,再收成一份。
- `_rrf_cs_repo` 和既有的 `_bcs_repo`(`scripts/test_lumos.py:178930`)形狀相近但用途不同(要 `.gitignore`、`kg` 夾、不改檔)。`_bcs_push_escape_case` 本來就自己另鋪一份,所以這條 ⚠ 判不準,交編排者。

## 圖譜鏡頭固定席(逐條必答)

- **Systems/bound-tests-gate(★INVARIANT★ 合約測試閘逐支真跑)。** 不影響。
  - 合約測試閘不傳 `_BtTails`,`noresult` 是 None,`read_nonzero=False`。
  - 結束碼非 0 仍不讀結果檔,判定與原因碼不變。
  - 沒有動 INVARIANT 的行為,只是比對綁定名時多認 `類別.方法`。
  - 這點跟派工詞「合約測試閘兩種都擋」一致。
- **Systems/lumos-cli-lifecycle(re-inject 保留 sentinel 外內容)。** 不影響。改的是 `_init_config_skeleton` 和設定骨架,不碰 re-inject。
- **Systems/guard-kill、lumos-cli-read、design-loop、測試假綠形態、pitfalls-code-loop。** 不影響。
  - diff 沒有碰 guard kill 的離開碼優先序與 `--json`、search 的過濾、處置閘第五步。
  - 測試假綠形態那條「還原翻紅釘要有前置斷言」:新測試都有 `★前置★` 的紅綠斷言,且 `_bcs_push_escape_case` 補了 Failed 結果檔,方向相符。
- **Systems/測試執行器。** 對齊。新增 PITFALL 描述的鋪設陷阱,並指向 `t_spec_gate_cs_broken_cmd_not_red`。
- **殘留與外部碼表。**
  - 殘留的算出來超時,我無法逐條答。
  - 我從 patch 看到的:這份 diff 沒有動 `governance/residual-index.json`,也沒有新增殘留問答列。唯一的治理檔變動是 `docs/.governance-log.jsonl` 與 `governance/anchor-baseline.json`。
  - 我沒有驗到這兩個檔案的細節。

## 已驗與未驗

- 已驗:九處呼叫端都改走 `_test_ref_hit`;`scripts/lumos` 裡 `in methods_for(` 的直接寫法已清空(grep 只剩入口內那一處);圖譜 PITFALL 欄位齊全。
- 未驗:沒有跑測試,也沒有做改壞實驗,因為本席只管一致性。圖譜 Issue 兩篇的全文只掃了摘要行。
