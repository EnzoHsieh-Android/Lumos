severity: major

整份最高的是第 1 條:新增的 dotnet 暫存目錄清理,測試沒有覆蓋逾時與中斷路徑。我沒有跑測試,只用 `-k` 以外的方式讀程式與對照 pkg2,並實跑了第 3 條的掃描重現。

**1.**
severity: major
blocking: 是
引句:「    dn_tmp = _dotnet_child_tmp(cmd)          # 叫 dotnet 的命令給自己的暫存目錄,跑完整個刪(逾時、中斷都刪)」
file: `scripts/lumos` 的 `_kill_run`(約 30938 行起,對應 pkg1 的 697 至 742 行)。測試在 `scripts/test_lumos.py` 的 `t_dotnet_child_tmpdir_cleaned`,pkg2 的 99 至 172 行。
失敗場景:
- 程式註解與筆記都宣稱逾時、中斷也會刪暫存目錄。
- 測試的 `_kill_run` 與 `_lint_run_and_parse` 呼叫都只用 60 秒上限、假 dotnet 立刻結束。
- 沒有任何案例讓命令逾時(走 `except subprocess.TimeoutExpired`)、丟 KeyboardInterrupt、或讓 `_popen` 丟例外。
- 合理的改壞:把 `finally: _dotnet_child_tmp_drop(dn_tmp)` 改成只在正常路徑末尾刪。`dotnet test` 卡住逾時是最常見的情境,這時 GUID 空目錄、MSBuildTemp、NuGetScratch 會全數留在 TMPDIR。這正是第③張單要收的洩漏,而測試仍然全綠。
- 未能在不改檔的條件下當場重現,是用讀程式推論的。依你的規則,我把它定為 major。

**2.**
severity: minor
blocking: 否
引句:「        dn_tmp = _dotnet_child_tmp(argv if argv is not None else injected_cmd)」
file: `scripts/lumos` 的 `_lint_run_and_parse`(約 51011 行)。SIGTERM 清理表在 `_lint_wt_reap`,48311 行。
失敗場景:
- 工作樹模式(收工鉤子叫 `lint-new --worktree`)收到 SIGTERM 時,處理器照 `_LINT_WT_REG["temps"]` 與 `borrowed_dirs` 清理,然後 `os._exit`,不跑 `finally`。
- 新開的 `dn_tmp` 沒有登記進這兩個清單。
- 鉤子逾時被 SIGTERM 時,叫 dotnet 的檔案命令留下 `lumos-dotnet-tmp-*` 目錄,在使用者的 TMPDIR 裡沒人收。
- `_kill_run` 被人裁第二個終止訊號強制結束(`os._exit`)時也一樣。
- 次要情境,只洩漏一個目錄,所以給 minor。

**3.**
severity: minor
blocking: 否
引句:「                    if p.suffix in LANGUAGES and 'test' in (rel if p.suffix in NAME_ONLY_SUFFIXES else own + '/' + rel).lower():」
file: `scripts/test_quality_scan.py` 的 `discover`(pkg2 的 313 至 323 行)。
失敗場景:
- 給的目錄自己的名字含 test 字樣(`latest-web`、`contest`、`attest`),非 Python 的所有檔都被當成測試檔。
- 實跑:`latest-web/src/app.ts` 與 `util.js` 都被列成 unsupported 的候選,`complete` 為 False。
- 帶 `--semgrep` 時,這些非測試檔會真的被當測試掃,產生假候選。
- 這就是筆記不選「比對完整絕對路徑」時擔心的 latest、contest 問題,只是範圍縮到目錄自己的名字。
- 測試只覆蓋 `OrderTests` 與 `.`,沒有對照「名字含 test 但不是測試」的目錄。

**4.(本案特定鏡頭)`--capped` 結束碼與推送前掛鉤**
- 沒有發現問題。結束碼:`strict=(args.strict or args.ci)`、`ci=args.ci` 都沒動,只有 `_verbose = verbose or (ci and not capped)` 改了印法。我逐行查過 `run_doctor` 裡 `_verbose` 與 `ci` 的用處,結束碼與落帳都只依 `ci`,不依 `_verbose`。
- `--capped --verbose` 仍全列。
- 帶旗標但沒帶 `--ci` 時不會變嚴格,行為與舊版互動模式相同。
- 硬檢查段的 `warn()` 預設 `cap=None`,capped 時仍全列。唯一例外是 2640 行那段硬檢查,它帶 `cap=20`,capped 時會截到 20 條,被擋原因超過 20 條時不會全顯示,但結尾有指到 `--verbose`。
- 新舊互讀:舊掛鉤叫新版 lumos 不帶旗標,行為不變。新掛鉤叫舊版 lumos,`grep -q -- '"--capped"' "$GRAPHCTL"` 找不到就不帶旗標,不會參數錯被當成健檢擋下。
- 「沒檢查」新訊息的誤報:lint-check 沒宣告時只在非 `--json` 印,語意正確。放行小結的 no-config 那行對每個沒宣告檢查工具的專案、每次推送都會多印,內容屬實,是設計如此,不算誤報。
- 擋下時才印沒看的檔:這條路徑在 `diff_range` 為 None 或起點全零時會印「沒看的檔算不出來(git 讀不到)」。掛鉤一律傳 `--diff "$_brange"`,實務上碰不到,所以我沒標。

**其餘正確性項目的結論(無新問題)**
- `_DOTNET_CMD_RE`:`mydotnet`、`dotnet-format`、`dotnet.cs`、`/usr/share/dotnet/dotnet` 的判定與註解一致。`cd dotnet && ./x` 這類資料夾字面會誤判成叫 dotnet,後果只是多設環境變數、多開一個暫存目錄,無害。
- TMPDIR 已被使用者設定、含空白或中文:`mkdtemp` 回絕對路徑、只刪自己建的那個資料夾,不會動到使用者的 TMPDIR。
- `cmd_init` 的 `scaffolded = rc is not None`:`_vendor_toolchain` 只在來源無效或拉取中止時回 None,且都在建骨架之前,判斷正確。
- 建置失敗歸類:`_lint_project_build_fail` 與 `_lint_project_uncovered` 的 `failed` 與 `deliberate` 只影響 JSON 的 `unchecked_kind` 與收工鉤子記帳,不改結束碼 3。
- `_CodeloopKg.fin` 改成擋下也叫收尾掛勾:每次呼叫都先清 `last_unseen`,不會殘留舊值。

**pitfalls manifest**
- 落在這次新增行的只有兩筆:`run_doctor` 的 C901(2414 行,491 > 10)與 `_lint_spawn` 的 C901(50707 行,14 > 10)。
- 兩筆都是既有複雜度,這次只改了函式簽名那一行(多一個參數),不是新增的坏寫法,判為預先存在,不算新發現。

**圖譜固定席**
- 這次沒附固定席節點(派工詞已說明鏡頭計算超時),我只看了 diff 內改到的筆記。
- 對照結果:
  - `bound-tests-gate` 與 `guard-kill` 的新 WHY 行跟程式一致,也有指向測試。
  - `pitfalls-code-loop` 的新 PITFALL 與 `fin` 的行為一致。
  - `lint-declaration-health`、`lumos-cli-lifecycle`、`pitfalls-lint-adapter`、`test-quality-scan` 的新行描述與程式一致。
- 沒有發現這份 diff 破壞任何節點宣稱的行為或合約。

**角色卡**
- 沒有附,略過。

總結:整份最高等級 major
