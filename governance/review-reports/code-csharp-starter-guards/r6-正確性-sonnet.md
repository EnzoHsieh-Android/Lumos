severity: minor

### F1 「夾帶就判不出」的測試只試了插在前面,接在後面沒人守
severity: minor
blocking: 否
引句:「("那一步夾帶別的檢查", real.replace(loop, "          python scripts/lumos code-loop check\n" + loop))」
file: `scripts/lumos_tests/test_merge_pr.py:412`
依據: repro: 在複本把 `merge_pr.py` 的內容比對改成只比開頭,再跑 `python3.14 scripts/test_lumos.py -k t_merge_pr_reads_real_workflow`
```
MUT: not (s.get("uses", "") + s.get("run", "")).strip().startswith(GATE_STEPS[s["name"]])
40 passed, 0 failed
```
1. 現行程式是整段比對,沒有問題。我在迴圈那行之後接一行檢查,結果是判不出。
2. 四個案例的夾帶都插在原內容前面,或另開同名的一步。
3. 比對改成只認開頭後,在 `run` 區塊末尾追加檢查會安靜讀過,測試仍全綠。
4. 我評 minor,因為看不出有什麼自然的理由會改成只比開頭。⚠ 若照「守衛唯一驗證抓不住具體改壞」那條嚴格判,要升一級,交編排者決定。補一個「接在迴圈後面」的案例就守住了。

歸因:未判定。這段比對與測試是這批新增的,上一版 `6068b6cd1` 沒有 `GATE_STEPS`(`git show <版>:scripts/merge_pr.py | grep -c GATE_STEPS` 得 0,`d33e3d93a` 得 4),不屬於回歸或原有漏查。

### F2 筆記說「內容要完全一樣」,實際只比 uses 與 run
severity: minor
blocking: 否
引句:「名字與內容都要完全一樣,改了那一步的內容要一起改」
file: `scripts/merge_pr.py:847`
依據: repro: 改壞的流程檔用 `merge_pr.read_workflow` 讀(腳本 `/tmp/lumos-seat-work/code-csharp-starter-guards/r6-correctness/x/probe.py`)
```
F1 C# 步 if 改成 always: 讀得過 14 步
F2 C# 步 env 加 BASH_ENV: 讀得過 14 步
F3 .NET 步 with 改版本: 讀得過 14 步
F5 C# 步 continue-on-error: 讀得過 14 步
```
1. 照筆記的說法,改了 `if`、`env`、`with` 應該判不出,實際照常讀過。
2. 這三步本來就不重跑,我沒找到因此漏掉主線位置檢查的實際途徑。`env` 塞 `BASH_ENV` 要刻意才做得出來。
3. 只需要把筆記寫準:比的是 `uses` 與 `run`。

歸因:未判定(這句是這批新增的文字,查證命令同 F1)。

## 甲、不重跑名單實跑結果
原樣的流程檔讀得過 14 步。

| 改壞方式 | 結果 |
|---|---|
| 裝工具步、.NET 步各自同一步加 `run:` | 判不出 |
| C# 步在迴圈前、迴圈後、同一行尾夾帶 | 判不出 |
| 裝工具步改名 | 判不出(沒講 `only:`) |
| .NET 步改名 | 判不出(認不得的現成動作) |
| C# 步改名 | 讀得過 15 步,改名那步會照跑 |
| .NET 步、C# 步同名同內容出現兩次 | 讀得過 14 步,兩個都略過 |
| 同名不同內容(插前、接後、裝工具步) | 判不出 |
| 三步之間插新步驟(有名字或沒名字) | 讀得過 15 步,新步驟照跑 |
| 真關卡改名成名單上的名字(兩種) | 判不出 |
| `if`、`env`、`with`、`id`、`continue-on-error` 被改;裝工具步加 `with: only` | 讀得過 14 步(見 F2) |
| C# 步加 `working-directory` 或 `shell` | 判不出 |
| 行尾空白、區塊內空行、區塊外註解、`uses` 行尾註解 | 讀得過 14 步 |
| 區塊內加註解、詞間多一個空白 | 判不出 |
| 區塊後接縮排更深的步驟 | 判不出 |

**回答:** 在上面這些改法裡,我沒找到會安靜漏掉主線位置檢查的。安靜略過的只有內容相同的重複步驟,以及三步本身的周邊欄位。

旁邊的舊問題(與這次改動無關,minor):`prep` 的 `PREP_STEPS` 仍只認名字。在「SyntaxWarning 歸零閘」前插一個同名、內容是 `code-loop check` 的步驟,照樣讀得過 14 步。

## 乙、沒裝 .NET 的測試
紅與綠的原因確實是沒裝 .NET。三支是 `t_vuln_unknown_is_said`、`t_dotnet_checks_block_and_unknown`、`t_starter_never_half`。

| 改法 | 第一支 | 第二支 | 第三支 |
|---|---|---|---|
| 只有 git 的資料夾多放假 `dotnet`(版本回 6.0.100,SDK 清單回 10) | 紅 1 條 | 紅 1 條 | 紅 1 條 |
| 改掉「找不到可用的 dotnet」訊息,並讓「建置不了」提示永不印 | 紅 1 條 | 紅 1 條 | 紅 2 條 |
| 找不到 `dotnet` 時當成通過(兩道檢查) | 紅 3 條(rc=0) | 紅 1 條(rc=0) | 54 全過 |

第三支在最後一種改法下全過是正常的,那次沒有動到初始化的提示。主程式找 `dotnet` 只看 `PATH`,沒有其他固定位置可退。

## `nowatch=False` 拿掉之後
實跑 `_kill_run` 比對子程序環境,只多了兩個變數:

```
GRADLE_OPTS None -> '-Dorg.gradle.vfs.watch=false'
JAVA_OPTS None -> '-Dorg.gradle.vfs.watch=false'
```

使用者原本有值的話是接在後面。`dotnet` 本身不讀這兩個變數,我沒看到實際影響。這一點是推論,因為依規定沒跑 `dotnet`。

## 證據包
誤報: E44f2e0583bd4, E312632f2e388 理由:兩處的檔案開啟都用 `with`,離開區塊就關閉。

## 固定席節點(分組)
- **bound-tests-gate:** 筆記改成「最後一步才裝齊工具」,跟 `ci.yml` 一致。合約測試閘的程式這批沒動。
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle、測試假綠形態:** 這批只改 `_DnRun.dotnet` 一行和測試現場,沒碰它們的合約路徑。`t_kill_nowatch` 為 32 過 0 紅。
- **pitfalls-code-loop、合併指令:** 只有 `GATE_STEPS` 相關,見甲與 F2。
- **測試執行器與只列名的其他節點:** 沒看到受影響的行為;只列名的我沒逐篇打開。

## 最後三問
1. **四件修好了嗎:**
   - 第 1 件:修好,`t_merge_pr_reads_real_workflow` 40 過 0 紅。
   - 第 2 件:修好,見乙。
   - 第 3 件:該測試 24 過 0 紅。但本機沒驗「裝了真 .NET 的機器不再逾時」。
   - 第 4 件:`t_kill_nowatch` 32 過 0 紅。
2. **弄壞別的或夾帶無關改動:** 沒發現。`INDEX.md` 只是縮短文字。
3. **跟旁邊同類做法一不一樣:** `GATE_STEPS` 認名字加內容,比只認名字的 `PREP_STEPS`、`NOT_RERUN` 嚴。新的 `_css_no_dotnet` 跟旁邊造暫存資料夾的寫法一樣。

## 沒驗的
- 沒跑 `dotnet`,也沒跑整套測試。
- 沒看線上 GitHub 的結果。
- 沒掃其他測試是否還默認機器沒裝 .NET。
- `governance/anchors/` 與 `reread-verdicts/` 只掃過。

我的臨時目錄是 `/tmp/lumos-seat-work/code-csharp-starter-guards/r6-correctness`。複本裡的改壞都已還原,`git status` 乾淨。測試可能在系統暫存目錄留下 `gctl-*` 資料夾,我沒清。

最高等級:minor
