severity: major

實驗做法(下面各條的 repro 共用):在本席臨時目錄放一份 `scripts/lumos` 複本,`configs` 另複製、其餘用軟連結。每次只改壞一處,載入 `scripts/test_lumos.py` 後把 `GRAPHCTL` 指到複本,直接呼叫下列測試函式。沒有跑 `-k`,也沒有跑整套。未改壞的對照組中,我叫到的 10 支全部 0 紅。臨時目錄已刪。

### F1 補查的指令入口沒有任何測試走過,分派壞掉時雲端恆綠而測試照綠
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:27`
引句:「got, out, err, _f = _cs_run(root, fake, lambda m: m.cmd_choice_ci(args), **kw)」
依據: repro: 把 `scripts/lumos` 分派處的 `return cmd_choice_ci(args)` 改成 `return 0`,呼叫下列測試
```
===== M17_dispatch_returns_0
t_choice_ci_no_skip_no_write checks 3 紅 0 []
t_choice_ci_wired checks 6 紅 0 []
t_choice_ci_step_runs checks 12 紅 0 []
```
所有判定測試都用 `SimpleNamespace` 直接叫 `cmd_choice_ci`。S7 跑流程步驟時,`python` 是假殼,只把參數印回來。因此參數定義(`--diff`、`--push-remote`、`--pushed-ref`、`dest` 名稱)和分派那兩行從來沒被執行。上面的改壞會讓雲端那一步什麼都沒查就回 0。`dest` 打錯字則會在雲端丟例外,同樣沒有測試看得到。

### F2 健檢有沒有真的叫補查提醒,沒有斷言
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:388`
引句:「return m._choice_ci_doctor_lines(root)」
依據: repro: 把 `run_doctor` 裡的 `for _ln in _choice_ci_doctor_lines(_vault_repo_root(env)):` 改成 `for _ln in []:`
```
===== M1_doctor_unwired
t_choice_ci_doctor_hint checks 7 紅 0 []
t_choice_ci_wired checks 6 紅 0 []
```
S11 要求「健檢應印出那一步」,測試只直接叫輔助函式。接線拿掉後,既有專案的 `lumos doctor` 永遠不提,S11 照綠。

### F3 安裝與更新有沒有把工具庫傳進去寫 source,沒有斷言
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:205`
引句:「m._vendored_manifest_write(proj, src)」
依據: repro: 把 `_vendor_toolchain` 裡的 `_vendored_manifest_write(root, src)` 改回 `_vendored_manifest_write(root)`
```
===== M2_install_no_source
t_vendored_manifest_records_source checks 7 紅 0 []
t_choice_ci_step_runs checks 12 紅 0 []
t_choice_ci_doctor_hint checks 7 紅 0 []
```
S6 說的是「安裝或更新 lumos 時記下」,測試只直接叫寫檔函式,S7 與 S11 用手寫的 `vendored.json`。改壞後,`lumos init` 與 `lumos update` 都不寫 `source`,每個接上的專案雲端一律紅,跑幾次 update 都一樣。

### F4 流程那一步漏取 skills 資料夾,假 python 看不出來
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:277`
引句:「*) echo "判定 規則=$(cat "$LUMOS_HOME/configs/mark") 參數=$*"; exit 0;;」
依據: repro: 在 `_CHOICE_CI_STEP` 與 `tail.yml` 兩處把 `sparse-checkout set configs skills` 改成 `sparse-checkout set configs`
```
===== M3_sparse_no_skills
t_choice_ci_step_runs checks 12 紅 0 []
t_choice_ci_doctor_hint checks 7 紅 0 []
```
假 python 只讀 `configs/mark`。真的主程式要從 `skills/csharp-idioms/checks-catalog.md` 這類路徑讀型錄。改壞後,每個雲端都報型錄不在。兩份範本一起改時,逐字比對那條也不會紅。S7 需要斷言 `$LUMOS_HOME/skills` 底下的檔讀得到。

### F5 規則檔的比對漏掉 skills,S6 照綠
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:213`
引句:「(kit / "configs/mark").write_text("髒\n", encoding="utf-8")」
依據: repro: 把 `_TOOLKIT_RULE_DIRS = ("configs", "skills")` 改成 `("configs",)`
```
===== M4_rule_dirs_no_skills
t_vendored_manifest_records_source checks 7 紅 0 []
```
「沒提交」和「沒推」兩個情境都只改 `configs/mark`,沒有改 `skills/x.md`。改壞後,型錄有沒推或沒提交的改動時,仍會記下遠端的舊提交。雲端拿舊型錄判,跟本機不一致,也不會印任何話。這違反 S6 的「規則檔不同或有沒提交的改動時應記空字串」。

### F6 檢查總表用的是假的 core,真的宣告判斷接線沒被驗
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:365`
引句:「choice_declared=lambda r: declared, ci_runs=lambda r: [])」
依據: repro: 把 `_new_project_core` 的 `choice_declared=lambda root: bool(_choice_declared_here(Path(root)))` 改成 `choice_declared=lambda root: False`
```
===== M5_core_declared_false
t_choice_ci_wired checks 6 紅 0 []
```
改壞後,宣告了平台而缺補查的專案,總表永遠不列「選擇點補查」。S10 的這半條沒有守住。需要一條用 `_new_project_core()` 配臨時專案的 `.lumos/config.json` 的斷言。

### F7 挑壞法那一段不吃總時限,S9 照綠
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:334`
引句:「check("S9 補查 → 三支都判", rc == 1 and _ckc_count(out) == ["3"] and "沒查成" not in out, out)」
依據: repro: 把 `_choice_compute` 的 `pick_dl = end if end is not None else deadline ...` 改成 `pick_dl = deadline ...`,使補查退回推送前的挑壞法合計
```
===== M6_pick_not_total
t_choice_ci_total_budget checks 6 紅 0 []
t_choice_ci_slower_machine checks 4 紅 0 []
t_choice_ci_exits_make_sense checks 11 紅 0 []
```
測試只讓掃描變慢,挑壞法瞬間完成,所以它用哪個合計時限都一樣。改壞後,大分支挑壞法超過推送前的 60 秒時,雲端會報「沒輪到」並擋下。這就是 S9 要防的情況。需要一條把挑壞法弄慢、或直接驗截止時間的斷言。

### F8 時限的另外三個機制沒有守衛
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:315`
引句:「check("S8 倍數就是計劃寫的 4", m._CHOICE_CI_FACTOR == 4 and m._CHOICE_CI_TOTAL == 600.0」
依據: rule:Projects/選擇點雲端補查_計劃〈時限〉
下面三種改壞,`total_budget`、`slower_machine`(前兩種另含 `exits_make_sense`)都是 0 紅:
- 拿掉整批 60 秒封頂(`_CHOICE_CI_BATCH`),一支卡住的檔會先吃掉約 300 秒。
- 對照樣本不乘 4 倍(`_choice_sample_check(self.rr, x)`),慢機器上樣本超過 10 秒就擋。
- `recheck` 的 `end` 不用 `self.end`,重驗不受總時限管。

### F9 下一步說法表有幾列沒有斷言,離開碼 2 也沒驗
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:431`
引句:「[雲端補查 S13] 補查擋下的每一種原因,只給雲端做得到的下一步」
依據: rule:Projects/選擇點雲端補查_計劃〈下一步的說法〉
下面各項改壞後,相關測試都是 0 紅:
- 子模組那句改回 `git submodule update --init`(表裡要的是 `submodules: recursive`)。
- 拿掉單一檔查不了時的「重跑這個工作,還是這樣就把檔拆小」。
- 拿掉「本機的工具庫可能是別的版本」那句(〈規則檔與工具〉要求多印)。
- 參數不對時 `return 2` 改成 `return 0`(〈指令〉的離開碼)。
- 流程步驟拿掉 `git fetch -q origin "$BEFORE"`(〈看哪一段〉的取回舊值),`step_runs` 仍 0 紅。

### F10 標籤照推送前規則這一支沒有測試
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:113`
引句:「check("S3 合併請求的 ref → 看整條分支,不當成標籤"」
依據: rule:Projects/選擇點雲端補查_計劃〈看哪一段〉
把 `if site == "ci" and not str(push[1]).startswith("refs/tags/"):` 改成 `if site == "ci":`,`range_rules` 與 `whole_branch` 0 紅。改壞後,推標籤會走分支算法,不再看遠端有沒有那個提交。

### F11 逐檔要求裡查不了的檔那兩支沒有測試
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:483`
引句:「check(f"S14 {label} → {'要求' if want else '不要求'}", ("csharp" in req) is want」
依據: rule:Projects/選擇點雲端補查_計劃#S14
把 `mine` 裡的 `info.get("bad")` 與 `list(extra).count(lang)` 都拿掉,`need_per_file` 0 紅。改壞後,一支沒有計劃、又讀不了的新檔(編碼不對、太大、檔名對不回來),混著舊計劃的檔推上去時不會要求處置,也不會點名。

### F12 S1 註解宣稱的翻紅釘,S1 自己抓不到
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_cloud.py:47`
引句:「翻紅釘:補查不讀帳 → 第一條紅;流程那一步不補本機主線 → 排除那條紅。」
依據: file: `scripts/lumos_tests/test_choice_cloud.py:70`
S1 沒有執行流程那一步,是自己下 `git branch --track main origin/main`。拿掉步驟裡那一行,S1 不會紅,真正守它的是 S7 的「自己補本機主線」。預期值表寫的是「跑過那一步的準備」,測試用的是手寫替身。

### 其他查過的項目
- **機器快慢的斷言**:2.5 秒、3 秒、15 秒和 0.2 秒那幾組,慢的一側都遠超時限,快的一側有數倍到數十倍餘裕。我沒找到會假紅或假綠的具體情境。
- **既有測試期望值**:`t_choice_single_skip` 改的兩處字串跟新訊息一致,`_CHOICE_SKIP_HOW` 那條仍禁止「雲端會擋」。`_SUITE_LOOKUP_KNOWN` 只加一列。沒看到放鬆。

### 固定席逐條
- **`Issues/code-loop守衛main-direct盲區`、`Systems/pitfalls-code-loop`**:這份測試 diff 沒動代碼審判定與主線直推守衛。新的主線判斷只用在 `site="ci"`,不破壞。
- **`Systems/專案檢查總表`**:只在宣告了平台時多要求一步,行為沒被破壞;接線的測試缺口見 F6。
- **`Systems/lumos-cli-lifecycle`(re-inject 合約)**:diff 沒碰重新注入區塊的邏輯。安裝流程只改寫 `vendored.json` 那一行,缺口見 F3。
- **`Systems/bound-tests-gate`**:合約綁定測試的跑法沒動。
- **`Systems/guard-kill`(兩條合約)**:離開碼優先序與 `--json` 純淨度的程式沒動。
- **`Systems/lumos-cli-read`(search 預設排除)**:沒動。
- **`Systems/測試執行器`**:只新增一支分檔並改一列清單,載入方式不變。
- **只列名的其餘節點**:我沒有逐篇打開。就這份測試 diff 看,它只新增測試和改兩處期望字串,不改任何產品行為。
- **新增殘留**:`lens.txt` 裡沒有新增殘留的提問,diff 裡也沒有新的殘留索引或問答列,答「沒有新增」。

最高等級:major(F1–F7)
