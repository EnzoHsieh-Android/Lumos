severity: minor

我逐 hunk 讀完整份 diff。判定紅綠、風險分級、keeps 擋不擋、合併快篩帳裡的原因字串，都沒有被放寬或收緊。只找到一條 minor：C# 執行筆數的 `+` 處理沒有測試守住。

**1. 結果檔筆數對巢狀類別的 `+` 處理，改壞測試照綠**
severity: minor
blocking: no
佐證:
- `scripts/lumos:80259`（`_bound_cs_name`，把 `+` 換成 `.`）
- `scripts/lumos:80712`（`_bt_cs_ran_count`）
- `scripts/test_lumos.py:184244`（`t_csharp_lab_fixes2_cs_count`）
- `scripts/test_lumos.py:184386`（`t_csharp_lab_fixes2_cs_ran_wiring`）

場景:
- 綁定名寫成帶巢狀類別的 `Outer+Inner.M`，結果檔裡類別全名是 `Ns.Outer+Inner`，那一支通過了。判定走 `_bound_cs_judge`，綁定名先經 `_bound_cs_name`，所以判綠。
- 如果有人把 `_bt_cs_ran_count` 裡的 `_bound_cs_name(method)` 改回 `str(method)`，`_choice_cs_bound_hit` 就比對不到。判定仍是綠，筆數變成 0，spec-gate 會印「結果檔裡綁的那支執行了 0 筆」。
- 新增的兩支測試綁定名都沒有 `+`：單元測試用 `OrderTests.Total_IsSum`，接線測試用 `M5`。所以這個改壞沒有任何測試會紅。
- 影響只在給人看的筆數，不影響判定，所以我只標 minor。

重現:
1. clone 這個 repo，改成上面那樣，跑 `python3.14 scripts/test_lumos.py -k csharp_lab_fixes2_cs`。結果 `7 passed, 0 failed`。
2. 用 `res={"rows":[("Ns.Outer+Inner","M","Passed")…]}` 呼叫 `_bt_cs_ran_count(res,"Outer+Inner.M","csharp-xunit")`。改壞後回 0，未改壞回 1；同一份輸入的 `_bound_cs_judge` 都回 `('green','','')`。

歸因:有證據的原有漏查。`_bt_cs_ran_count` 與 `_bound_cs_name` 在修補前的 dc8ddcc 就已經是這個形狀（用 `git show dc8ddcc:scripts/lumos | grep` 查得到），這輪修補沒動它，修補前後測試都沒有 `+` 案例。
引句:「name = _bound_cs_name(method)」

**已驗的正向主張（兩版對照）**
- **只在判綠時改寫筆數說明句**
  - 輸入：紅（`S2`）與非 C#（`S3`）的假結果。
  - 預期：紅與非 C# 的說明句不變。
  - 結果：`t_csharp_lab_fixes2_cs_count` 對這兩列斷言通過。
  - 另外我證明了「綠就必有 k 大於等於 1」：`_choice_cs_no_result` 對只有一個類別時用 `any(非 NotExecuted)`，對兩個以上類別時用 `all`，綁定的那支全被跳過就不會判綠。混合 Passed 與 NotExecuted 的情形只數非跳過的筆，我實跑 `Ns.A` 通過加 `Ns.B` 被跳過的例子，判定是 unproven，不會印出筆數。
- **bin/obj 只在同一層有專案檔時略過**
  - 輸入：同層有 `Shop.Tests.csproj` 時，`bin/` 與 `obj/` 下產生的 `*Tests*.cs` 不被掃；沒有專案檔時，Python 的 `tests/bin/`、`tests/obj/` 照掃。
  - 結果：兩支測試各自斷言通過；`scripts/lumos:93374` 的指紋與實際檔案的 sha256 逐一核對相符。
  - 改壞方向：把條件拿掉（一律略過）會讓 `test_bin_dir_without_project_file_is_scanned` 紅，拿掉略過則讓 `test_dotnet_build_output_dirs_are_skipped` 紅。
  - 檔名只含 `.csproj` 字樣（例如 `.csproj.bak`）因用 `endswith` 不算專案檔；大小寫不同（`.CSPROJ`）不算，這是刻意的，且只影響 Windows 上很罕見的檔名。
- **keeps 一次全列**
  - 輸入：計劃未進 git 且有 keeps 測試不在 HEAD 時，同一次多印「另外這幾條」；計劃已提交時只走既有那條擋，不多印。
  - 結果：兩種狀態都有斷言，擋與不擋、rc 都沒變。
- **合併快篩**
  - 帳裡的原因字串仍是 `指令形狀不支援`（`mg.plats` 斷言通過）。
  - 補充句只接在印出那行，只對 `_bound_is_cs` 判為 C# 的平台印。`profile_name` 是 None 時 `_bound_is_cs(None)` 實測回 False，不會崩。
- **派工要求標籤**
  - 「required 缺席只提醒、處置閘不擋」屬實：`seat_shortfall` 只由 `_roster_observe` 印並轉述，問閘尾端明寫「advisory 恆不動 rc」。
  - `--json` 仍給原值，`pitfalls` 的 `_pitfall_tier_review_lines` 也共用同一張表。
  - 舊字串「必派(問閘會擋)」只留在歷史計劃與驗證筆記裡，沒有測試或技能檔讀它。
- **風險高「接著走」那行**
  - 用 `_design_loop_cmd(env, rel, "standard")`，編號跟 `_loop_id_for_plan` 一致，這個編號正是 spec-gate 留痕與逃逸帳用的那個。
  - 測試實際照貼跑過該指令，未被擋。
- **新專案骨架**
  - 空骨架判風險高、不踩關鍵字、lint 不報錯、沒有 `[[` 連結、沒有會被讀成已填的行。
- **不支援語言與 Semgrep 找不到**
  - 這兩處新增的文字沒有程式讀它：全 repo grep 只有 `scripts/test_quality_scan.py` 自己寫它，其餘都是舊卷證。

**跑過的測試（都用 `-k` 子集）**
- `csharp_lab_fixes2`：42 通過、0 失敗。
- `new_project_warns`：12 通過。
- `entry_latch_advisories`：28 通過。
- `twoway`：18 通過。
- `keeps`：287 通過。

**未驗範圍**
- 只確認兩個現象：「`FileNotFoundError` 也可能來自 `path.open`」，以及「找不到執行檔的訊息在這種情形下會誤指 Semgrep」。我沒有實際做出會觸發的輸入，因為只有掃描中途檔案被刪才走得到，所以不列為 finding。
- 沒跑不帶 `-k` 的全套測試。
- 沒有實跑真實 `dotnet`。

**固定席筆記逐條判定**
- `pitfalls-code-loop`：不影響。這批只改標籤與輸出，沒碰風險分級的判定。
- `guard-kill`：兩條 INVARIANT（rc 優先序、`--json` 純淨）都不受影響。合併快篩的補充句只印到 stderr，不碰 stdout 的 JSON，也不改 `mg.plats` 的原因字串。
- `bound-tests-gate`：不影響。`_run_bound_tests` 只多填旁路字典 `cs_ran`，一般 dict 傳入時 `getattr(tails, "cs_ran", None)` 是 None，不碰，接線測試的 `plain=True` 路徑有驗。
- `lumos-cli-read`：不影響，沒動搜尋。
- `design-loop`：處置閘第五步的條款綁定判定沒動。
- `lumos-cli-lifecycle`：re-inject 沒動；`test_quality_scan.py` 與 `test_quality_semgrep.py` 的指紋已同步。
- `測試假綠形態`：我沒看到新增的假綠形態。你點名的鏡頭有一個缺口，就是上面那條 `+` 案例。
- `loop-convergence-recording`：不影響。
- 其餘「只列名」的節點（`test-quality-*`、`規格閘`、`派工鏡頭` 等）：新增的 WHY/PITFALL 行描述與程式一致，測試名都存在。

總結:最高等級 minor
