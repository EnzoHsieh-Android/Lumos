---
type: system
status: done
created: 2026-06-26
updated: 2027-01-02
self_audit: sonnet/2026-08-21
about_code_stamp: batch-2026-08-23/2026-08-23/de8e7c27fa36
responsibility: 負責 lumos 的安裝、更新、初始化與拆除(install、uninstall、update、bootstrap、init、deinit、teardown)以及把工具檔複製進消費專案,連同安裝入口腳本;不負責掛鉤本身的檢查邏輯、也不負責找 3.14 的做法(那是 Systems/python直譯器選擇)
tags:
  - type/system
  - status/done
  - risk/不可逆
  - scope/platform
summary: |-
  WHY:update --dry-run 用目前的工具來源預覽、不拉來源、不寫任何檔,結尾教人帶 --source 與 --no-pull 套用同一份 [出處:[[Projects/update預覽規範檔變更_計劃]]] [因:rtb 規定規範檔改動要先經使用者同意;預覽若先拉來源,會跑拉之前載入的舊程式算、且換掉全機共用工具] [不選:預覽時拉來源再算;每次 update 停下來問] [test:t_update_dry_run_writes_nothing]
  WHY:lumos 主程式入口 `main()` 開頭(第一句先洗 PATH,接著)統一清 git 環境——強制設 `GIT_NO_REPLACE_OBJECTS=1`、`GIT_GRAFT_FILE` 指到不存在的路徑、拿掉 `GIT_DIFF_OPTS` 與 `GIT_EXTERNAL_DIFF`,lumos 自己叫的 git 都繼承(例外兩種:產審查材料的隔離環境在自己的空專案裡跑,外面的 GIT_ 設定只留替代物件庫的位置,見 [[Systems/審過的內容]];讀寫帳的 git 呼叫會拿掉繼承來的整組,免得問到掛鉤那個 repo,連這兩項防護也一起拿掉),使用者的指令不吃(見代價那格);範圍外:`GIT_DIR`/`GIT_WORK_TREE` 不清——git 跑掛鉤時本來就設它們,而且同一組設定也讓真正的推送推到那個假 repo,本機清了也擋不住(CI 那一步在乾淨環境重算、只印不擋,不是補驗)。 [出處:governance/review-reports/code-回頭重讀指紋/r3-資安-sonnet.md(替身物件)、r4-資安-sonnet.md(grafts、GIT_DIFF_OPTS)] [因:替身物件與 grafts 讓讀起點版本、檔名清單的閘看到假歷史,`GIT_DIFF_OPTS=-u0` 蓋掉明寫的 `-U3`、改動前後文不進指紋;一處統一比各閘各補旗標穩,新加的 git 呼叫也不會漏;★強制設值與直接拿掉、不能改成 setdefault★——setdefault 會讓使用者殼裡設的 0、grafts 路徑、差異選項蓋過防護;`GIT_GRAFT_FILE` 指 /dev/null 本身 git 2.39 會印棄用提示,指不存在的路徑 grafts 不生效也不印] [不選:只在 `_note_reread_git` 與 `_lens_git_dl` 加旗標(漏掉其他閘與以後新加的呼叫);`env -i` 式乾淨環境(連 HOME、PATH 與使用者的 git 設定一起丟,其他閘要讀)] [代價:新開一個子行程要先想它是誰的指令——使用者的測試、建置、檢查命令與專案掛鉤要還原成他自己的環境(_git_user_env、_git_hook_env;專案掛鉤還原後仍照留「不看替身、不看嫁接歷史」兩項,推翻紀錄見本篇 d8);沒表態的由 t_git_entry_env_source_guard 擋] [test:t_reread_fp_ignores_replace_refs,t_reread_fp_ignores_grafts,t_reread_fp_ignores_diff_opts,t_reread_fp_children_see_their_own_external_diff]
  WHY:紀律範本〈寫筆記時〉改成格子寫法(前綴、核心一句、[鍵:值]),只放表與一個例子,細節搬進 skill 的 reference.md〈格子的細節〉 [出處:2026-10-01 [[Projects/筆記格子寫法與過期檢查_計劃]] 第 0 步] [因:範本每回合注入每個專案,已超過瘦身提醒門檻,細節放範本只會再長] [test:t_slots_single_table]
  WHY:Bash 工具前的繞閘問人掛鉤只註冊給 Claude,轉 Codex 註冊表時按檔名跳過那支(同樣掛在 Bash 上的別支照常註冊);掛鉤檔進安裝名單、防護狀態列、工具自裝檔與錨點名單 [出處:[[Projects/代理繞閘字樣問人_計劃]]] [因:Codex 的 Bash 前事件回覆形狀不同,原樣寫過去會收到看不懂的 ask;漏進安裝名單的話檔不會被複製、註冊會被當懸空剪掉] [不選:Codex 也照註冊] [test:t_bypass_ask_registered]
  KEY:[2026-08-05]來源 repo 自身的 reinject 路徑補齊——update 在來源 repo 改走 reinject-only(原:ERROR 拒跑);init 既有 vault 的來源-repo 分支照樣刷 CLAUDE.md 紀律區塊(原:「跳過 vendor/hooks」連 reinject 一起跳,範本更新後來源 repo 自己永不刷新,2026-08-04 實戰缺口) [test:t_source_repo_reinject_path]
  FLOW:機器層一次裝(bootstrap=clone Lumos源→install全域lumos+user-scope skills→repo hooks｜或單獨 install/uninstall)→專案層每repo(init 建vault+vendor工具組+裝閘｜update 刷新vendored｜deinit 對稱反安裝)
  KEY:兩層分工——機器層(install/uninstall)只動 ~/.local/bin、~/.local/share/lumos(入口檔)、~/.cache/lumos/build(編好的主程式,解除安裝時刪)+ ~/.claude 與 Codex 的對應位置(user-scope skills、hooks);★bootstrap 跨兩層(2026-08-21 程式碼實證):機器層之外 step3 會動當前 repo 的 core.hooksPath/vault/CLAUDE.md(見下行分流)★;專案層(init/update/deinit)只動本 repo(docs/<slug>-knowledge、scripts/ vendored、CLAUDE.md 注入、core.hooksPath)
  KEY:bootstrap 一鍵對稱(2026-07-25)=step3 升級專案層分流:已接上(跟 install 結尾、enforcement 同一判準 _project_wire_cmd:有圖譜且 scripts/lumos、scripts/hooks、CLAUDE.md 都在,不再看 merge-claude-settings.py)→接hooks｜根目錄本身就是圖譜(獨立圖譜 repo)→不裝專案層｜中間態(有圖譜但缺上面任一樣,_vault_in 只看名稱防假陽性疊動作)→提示跑 lumos init --force 補齊、不自動動｜無vault→_confirm_tty 確認(印完整路徑+預設N)y 才 cmd_init(--init 免確認;一律 force=False+no_pull=True,LUMOS_HOME env 傳導自訂 home)｜非git→只機器層。get.sh 迴圈解析 --pull/--init 後整段委派 bootstrap;各步查 rc 失敗尾端彙報 rc1 不吞錯。與 teardown 成鏡像(bootstrap 不刪vault、teardown 不建vault,圖譜兩邊不碰)。設計 [[Projects/bootstrap一鍵對稱_計劃]]、驗證 [[Verification/2026-07-25_bootstrap一鍵對稱]]
  KEY:_confirm_tty(curl|bash 安全確認)三階=①stdin.isatty→input(),EOFError 落②非當 False ②os.open('/dev/tty',O_RDWR) 低階 fd(r+ 對 tty 炸 not seekable,Codex 真機實證)+os.write+select timeout 30s+os.read(有控制終端≠有人回答) ③None=跳過;答案嚴格 y/yes 預設 N;測試接縫 LUMOS_TTY/LUMOS_TTY_TIMEOUT
  KEY:teardown(2026-07-24)=一鍵反安裝,跨兩層:全域hook清理→deinit(keep_graph=True)→uninstall,★永遠保留圖譜文件★;範圍=當前 repo+機器全域(非全機所有 repo,deinit 只吃當前 toplevel)。順序「全域先」因 deinit 會刪 vendored merge-claude-settings.py 而 _teardown_global_claude 要用它;全域清理走 merge --prune-only(只剪懸空不 re-add)+壞 settings JSON 先驗跳過不刪 .py。設計/審計 [[Projects/teardown一鍵拆機_計劃]]、[[Verification/2026-07-24_teardown一鍵拆機]]
  KEY:★2026-08-01 teardown 的 Windows 兩處補洞★——①確認提示的 `input()` 是裸的,而 `cmd_deinit`(6766)與 `_confirm_tty`(7373)早就包了 `try/except EOFError`(Windows 真機踩過:某些終端 `isatty()` 回 True 但 stdin 實為 EOF);teardown 漏補 → 那種終端下吃到未接的 traceback。修法對齊既有硬化:讀不到確認=安全預設拒絕 rc2,★不得拿 `--yes` 當解法★(那等於跳過確認直接執行破壞性操作)。②新增 `_selfdelete_risk()` pre-flight:Windows 上若跑的就是 root 底下那份 vendored lumos → mutation 前 rc2 拒絕並指路改用全域 `lumos`——`_deinit_remove_vendored` 最後刪 `scripts/lumos`,POSIX 刪執行中的檔無妨(故刻意排最後)但 Windows 會 PermissionError,走 teardown 時①全域 hook 已清②CLAUDE.md 已剝才炸,③uninstall 沒機會跑=★拆一半★;這條路很好走到(Windows 裝完要重開 session 才吃得到 PATH)。守衛只在 Windows 生效(POSIX 自刪是刻意支援,不得誤擋),`LUMOS_SIMULATE_WINDOWS` 是只給這道守衛用的測試接縫、不動全域 `_IS_WIN`。★2026-08-02 代碼審 r2 再補兩條(都在這道守衛上)★:(a)**不得用 `Path.is_relative_to()`**——那是 Python 3.9+,本專案宣告 ≥3.8(同檔 `_write_lf` 為同一理由避開 3.10 的 `write_text(newline=)`);改用 `parts` 前綴比對 `len(me) > len(r) and me[:len(r)] == r`。(b)★**守衛的 except 絕不能寫成寬 `except Exception`**★:這道守衛的失敗模式是「回 False／放行」,寬 except 會把自己的程式錯誤(3.8 上的 `AttributeError`)一起吞掉 → **守衛靜默地等於不存在**,不報錯不留痕;收窄成 `except OSError`。(c)`--dry-run` 例外:純預覽零 mutation、走不到刪自己那一步,擋它只是誤傷合法唯讀操作。 [test:t_selfdelete_risk_python_floor_compatible_and_dryrun_exempt](翻紅釘:突變A 改回 is_relative_to+寬 except → 模擬 3.8 下『在裡面』那條斷言得 False 翻紅,正好演示『寬 except 把錯誤吞成永遠放行』;突變B 拿掉 dry_run 例外 → dry-run 被擋 rc2 翻紅)③同批把 `_deinit_remove_vendored` 頂層白名單的裸 `p.unlink()` 包成 try/except OSError:刪不掉印警告並繼續走完,沒刪掉的檔★不進 removed 清單★(不靜默);理由同上——半做+traceback 比少刪一個檔糟得多 [test:t_teardown_isatty_lies_eof_refuses,t_deinit_teardown_refuse_self_delete_on_windows,t_deinit_vendored_unlink_failure_does_not_abort] [audit:opus/2026-08-01](三處各自綁還原翻紅釘:拿掉 teardown 守衛→Windows 案例翻紅;守衛改成不分平台→POSIX 反誤傷案例翻紅;改回裸 unlink→例外逸出案例翻紅。★誠實天花板★:本機無 Windows,以上皆靠 `LUMOS_SIMULATE_WINDOWS` 接縫驗邏輯分支,★未真機驗證★——EOFError 那條的現場描述來自 2026-07 deinit 的真機回報)
  KEY:安全守衛(2026-07-24,改共用函式故 deinit/uninstall 直呼也受惠)——_deinit_unbar_gate 只在 core.hooksPath 指向本 repo scripts/hooks 才 unset(不誤殺使用者 githooks)｜cmd_uninstall 只移 symlink 不刪 ~/.local/bin/lumos 同名一般檔。繼承殘留(deinit 老 bug,teardown help 明列):F9 scripts/hooks|templates 整夾 rmtree 刪使用者檔=★已修 2026-07-24★(逐檔白名單,見 [[Issues/deinit整夾刪使用者檔]]);未修=F4 剝 CLAUDE.md 正規化 sentinel 外空白/CRLF、F12 uninstall 移全部 skills 非只 lumos-*(影響更小,未開票)
  KEY:skills 走 symlink/junction 指向來源 clone(非 copy),全域 lumos 經 repo 外的入口檔指到來源 clone 的主程式、每次比對內容(Windows 是 lumos.cmd 直接叫它)→ git pull 來源即吃到 CLI+skills 更新;graph-discipline.md 是 per-project 注入,重跑 init/update 會刷新 CLAUDE.md 紀律區塊(2026-07-06 起真的成真:注入已與 _scaffold_project 的 vault-skip 解耦、無條件 re-inject;見 [[2026-07-06_CLAUDE注入re-sync]])
  KEY:★INVARIANT★ re-inject 只覆蓋 sentinel 之間 body、sentinel 之外 CLAUDE.md 內容 byte-equal 保留(改=毀使用者手寫內容=breaking) [test:t_reinject_preserves_outside] [audit:sonnet/2026-07-06]
  KEY:★DEBT★ CLAUDE.md START sentinel 的版本戳(LUMOS_VERSION)=人可讀標籤/advisory nudge,非正確性守衛(內容比對 doctor Check D 才是;版本在 body 外、bump 不觸發守衛)
  KEY:install 全域指令 Unix=捷徑指到 repo 外的入口檔(旁邊沒有啟動檔、或放入口檔的資料夾別人能寫時指到原檔)、Win=lumos.cmd shim;skills 經 _link_or_copy(Unix symlink / Win junction / 失敗 fallback copytree)
  KEY:_VENDORED_TOOLKIT 的精確路徑白名單,為 vendor(_vendor_toolchain)與 deinit(_deinit_remove_vendored)共用,避免漂移;★2026-07-25 pre-commit 圖譜閘也豁免此白名單★(精確路徑非 scripts/* 整夾,專案自有 scripts/foo.py 仍擋)——vendored .py 誤中 code 副檔名判定,致每次 lumos update 例行更新都撞閘、bypass 帳被灌水稀釋真訊號;豁免住兩個 hook(pre-commit 擋+post-commit 記 bypass 帳)★必須對齊★——只修前者時 post-commit 照記假 bypass 灌水(2026-07-25 實測踩過);且★源 repo 守門★:偵測 skills/lumos-project-notes(=Lumos 源)時豁免失效(源 repo 內這些檔=產品碼,豁免會弄弱自家閘)。bash 清單↔常數↔兩 hook 對齊靠 [test:t_precommit_whitelist_drift_guard]+行為測試 t_precommit_vendored_exempt(放行 vendored/仍擋使用者檔/源 repo 內仍擋)
  KEY:★2026-08-11 來源 pull 改 fail-closed★——有 remote 卻拉不到最新即中止,★中止點在寫任何檔之前(不留半套)★;政策收進 _pull_source_or_abort 單一函式,_vendor_toolchain(專案層)與 cmd_bootstrap(機器層)共用避免漂移。無 remote=離線 clone 不算失敗照跑(不誤擋手動複製/slim 安裝);逃生門 --allow-stale(update/init/bootstrap 三處齊備)。原行為只印警告續跑→消費端 mOrangePos 咬過兩次靜默降版 [test:t_vendor_pull_failure_aborts,t_vendor_no_remote_skips_pull,t_vendor_allow_stale_overrides_pull_failure,t_bootstrap_pull_failure_aborts]
  KEY:★DEBT★ pull 成功但來源工作區髒(未提交改動)仍會被 vendor 出去——本輪未擋,因來源 repo 的 docs/.governance-log.jsonl 等簿記檔恆髒,一律擋會天天卡住;要做需先分「簿記檔 vs 實質檔」白名單
  KEY:來源 repo 自我保護——deinit 偵測 root==_lumos_src() 即 return 2;★update 自 2026-08-05 起**不再拒跑**,改走 reinject-only 分支(只刷 CLAUDE.md,通常 rc0;見本節點 2026-08-05 行)——本行原寫 update 也 return 2,屬同節點 KEY 行新舊未同步(2026-08-21 程式碼實證)★
  KEY:★2026-09-12 多語言 repo 實撞★——_init_config_skeleton 的多平台分支原本只取檔數前三名(ranked[:3]),一個九種語言的 repo 只產出三個平台,其餘六種的測試從此掃不到;而掃不到的症狀不是報錯,是合約綁不上、閘靜默放行。改成偵測得到的語言全部列出來,骨架註解叫使用者刪掉不要的。★代價不對等★:多列一個平台=使用者刪一段設定,少列一個=那個語言的守衛整批不存在 [test:t_init_writes_config_skeleton]
  KEY:_scaffold_project 既有 vault 自動 skip(保護圖譜資料不被 init/update 動)
  KEY:cmd_init slug 決定順序=①--name ②既有 vault 資料夾名經 _slug_of_vault 取 slug(舊名 docs/knowledge 得空字串、名字剛好是 docs/-knowledge 時擋下;根目錄本身是圖譜的獨立 repo 不走②)③repo basename;②先於③是硬要求——否則既有 vault 上 --force 用 basename 建錯空 vault + 寫錯 CLAUDE.md {{KG}} 路徑(見 [[init-force-slug誤用basename]]) [test:t_init_force_uses_existing_vault_slug]
  DEP:scripts/lumos cmd_install/cmd_uninstall/cmd_bootstrap/cmd_init/cmd_update/cmd_deinit/cmd_teardown｜_vendor_toolchain/_install_skills/_install_hooks_py/_sync_global_claude/_teardown_global_claude/_link_or_copy/_scaffold_project｜merge-claude-settings.py(--prune-only)｜_VENDORED_TOOLKIT/_SKILLS 常數｜_lumos_src/_vault_in
  TEST:258 passed(t_install_skills/t_install_includes_skills/t_install_hooks_py/t_scaffold_project/t_link_or_copy_idempotent/t_hooks_python_fallback + t_deinit_*)
  KEY:★2026-09-04 Codex 完全支援 S0★:install/uninstall/teardown 多一家——skills 也連到 ~/.agents/skills(開放共用目錄:既有非我方真目錄跳過不刪,只重建帶 .lumos-managed 標記的複製物)、hook 同一批檔 copy 到 ~/.codex/hooks + 合併器 --target codex 寫 ~/.codex/hooks.json(matcher 對照 apply_patch/SubagentStart,命令列帶 --harness codex);_sync_global_hooks 回三態 ok/probe/merge-failed/absent(壞 JSON 不再印假成功);紀律區塊注入/剝除/Check D 三端共用目標清單 CLAUDE.md+AGENTS.md(有 AGENTS.override.md 寫它;插檔首);Codex 的 hook 要人在互動 codex 審過才跑,install 印提示。設計 [[Projects/Codex完全支援_計劃]]
  WHY:[2026-09-29 [[Projects/最低Python版本改3.14_計劃]]]安裝入口(install.sh、get.sh、get.ps1、install-hooks.sh、install-graph-toolchain.sh)只負責找一支任何版本的 python 把 lumos 叫起來,找 3.14 交給 lumos 開頭的檢查([[Systems/python直譯器選擇]]);原本寫死 python3,只裝了 python3.14 的機器進不去。get.ps1 與 Windows 的 lumos.cmd 用「真的執行成功」挑,因為商店替身 python.exe 找得到卻跑不起來
  WHY:[2026-09-29 代碼審 r1 外家席]安裝入口與 git 掛鉤內嵌的那段第一步先認 LUMOS_PYTHON(設了而且能執行就用它叫 lumos):找不到時的說明叫人設它,第一步不認的話,只把 3.14 裝在自訂位置的人照說明設了仍被擋在門外
  WHY:lumos 的 `main()` 一進來(洗完 PATH 之後)就設 `GIT_NO_REPLACE_OBJECTS=1`、`GIT_GRAFT_FILE` 指到不存在的路徑、拿掉 `GIT_DIFF_OPTS` 與 `GIT_EXTERNAL_DIFF`,lumos 自己叫的 git 都繼承(例外兩種:產審查材料的隔離環境在自己的空專案裡跑,外面的 GIT_ 設定只留替代物件庫的位置,見 [[Systems/審過的內容]];讀寫帳的 git 呼叫會拿掉繼承來的整組,免得問到掛鉤那個 repo,連這兩項防護也一起拿掉),使用者的指令不吃(見代價那格);範圍外:`GIT_DIR`/`GIT_WORK_TREE` 不清——git 跑掛鉤時本來就設它們,同一設定也讓真正的推送推到假 repo,CI 在乾淨環境重算 [出處:governance/review-reports/code-派工鏡頭可指定目標repo/r1-資安-sonnet.md(替身讓提交寫法讀到假計劃)、r2-合約-sonnet.md 第七條(入口只寫在派工鏡頭節點)] [因:git replace、grafts 與差異選項環境變數會讓讀起點版本、檔名清單、差異的閘看到假歷史或少了前後文(`GIT_DIFF_OPTS` 會蓋掉明寫的 -U0)] [不選:逐個 git 呼叫各自帶 env(呼叫點上百個,天生會漏)] [代價:新開一個子行程要先想它是誰的指令——使用者的測試、建置、檢查命令與專案掛鉤要還原成他自己的環境(_git_user_env、_git_hook_env;專案掛鉤還原後仍照留「不看替身、不看嫁接歷史」兩項,推翻紀錄見本篇 d8);沒表態的由 t_git_entry_env_source_guard 擋] [test:t_dispatch_lens_spec_commit_ignores_git_replace] [test:t_dispatch_lens_ignores_git_grafts] [test:t_dispatch_lens_ignores_git_diff_opts] [test:t_dispatch_lens_ignores_git_external_diff] [test:t_lumos_inproc_main_keeps_git_entry_env]
  WHY:[2026-09-29 Projects/存量漂移改法_計劃]簿記名單多一個修復帳 governance/drift-fixes.jsonl(跟表態檔一樣是人對發現的處理紀錄,不是程式改動);舊版 lumos 的名單裡沒有它,只改帳檔的提交在舊版會被當成程式改動、推送前跑全套——修復帳本來就跟筆記一起提交,影響只是多跑測試
  SEE:[[Systems/回合結束寫法檢查]]
  WHY:四支安裝腳本內嵌的找 python 段(跟 post-commit 以外的三支 git 掛鉤逐字相同)取到的不是絕對路徑就當找不到、印原因:安裝腳本自己不洗 PATH,PATH 有空項時 command -v 會回 ./python3.14 這種相對路徑 [出處:governance/review-reports/code-android寫法回合結束檢查/r6-資安-sonnet.md F1] [因:信任邊界見 [[Systems/hook信任邊界]]] [test:t_r6sh_launcher_relative]
  WHY:紀律範本〈設計與排查〉的 PRIOR-ART 那句後面只接一個短子句「每個機制的依據另寫進計劃〈依據來源〉表(新計劃規格閘與推送前會擋)」,機制定義、出處五種、三處分工寫進 lumos-project-notes skill 第 2 節;消費專案照既有重新注入流程拿到 [出處:[[Projects/計劃依據來源必填_計劃]] 範圍 4] [因:範本每回合注入、已超過瘦身門檻,細節搬進 skill] [test:t_graph_discipline_sources_line]
  WHY:init 的設定骨架判斷是 Android 專案(建置檔剝完註解後認得 Android 外掛宣告,跟 Android 現成檢查提醒同一套)時,kotlin-junit 與 java-junit 的 run_cmd 給 ./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}',_請先確認 多一句(YOUR_MODULE 換成測試所在模組、有 flavor 時任務名是 test<Flavor>DebugUnitTest、用 ./gradlew tasks --all 看實際名稱);單平台與多平台兩條骨架路徑都改,不是 Android 照舊;佔位用 YOUR_MODULE 不用角括號(在 shell 是轉向) [出處:[[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]] 範圍 3] [因:Android 的頂層 test 不收 --tests,原本的骨架在 Android 專案跑不了單支測試、人裁殺傷力一定失敗] [不選:工具推模組與任務名(任務是每模組、每 flavor 各一條,AGP 9 起只建受測建置類型的任務,會猜錯)] [代價:佔位沒改的話人裁跑殺傷力前會擋下,要人照專案實際填] [test:t_init_android_run_cmd]
  WHY:install 結尾看目前目錄,在還沒接上的 git 專案裡(沒圖譜,或有圖譜但缺 vendored scripts/lumos、掛鉤目錄 scripts/hooks、CLAUDE.md 任一樣;判準見同行後段)多印一句(走 stderr)叫人在專案根跑 lumos init;enforcement 在專案層沒接上且兩道 git 掛鉤都 inactive 時改建議 init,不再叫人 install --force;兩處共用 _project_wire_cmd 一個判準,有圖譜但缺工具檔、掛鉤目錄 scripts/hooks 或 CLAUDE.md 時給 lumos init --force(不帶 --force 的 init 在既有圖譜上只刷紀律區塊,只建圖譜的專案照做會原地打轉;根目錄本身就是圖譜的獨立圖譜 repo 不算沒接上;bootstrap 中間態與開場掛鉤提醒也照同一判準) [出處:[[Issues/新專案跑install不會提示要init]]] [因:install 只裝機器層、照 install --force 做專案仍接不上,新手繞一圈才知道要 init] [不選:install 自動跑 init(會在沒問的情況下動專案,bootstrap 才有確認步驟);非 git 目錄也提示(不是專案就不猜)] [test:t_install_hints_init_in_uninit_repo,t_enforcement_suggests_init_when_project_unwired,t_enforcement_suggestion_follows_each_condition,t_wire_suggestion_actually_wires_half_project,t_wire_judgment_counts_missing_hooks_dir,t_bootstrap_vendored_project_missing_only_claude_md]
  WHY:vendor 結尾那圈逐檔複製是唯一的工具檔複製步驟,訊息分三種:專案裡還沒有工具本體 scripts/lumos 時說「裝入工具檔 N 支」(撞到專案自己的同路徑檔另講蓋掉了哪幾支)、既有專案缺檔說「補齊缺的」、內容不同說「換新」,不再說「補齊 installer 漏的檔」 [出處:[[Issues/init印installer漏檔讓人以為安裝出錯]]] [因:舊字樣是 bash 安裝器時代的說法,第一次 init 必然印、看起來像安裝器壞了一半] [不選:只改字樣不分新裝與補檔(既有專案補檔時就看不出缺了哪支)] [test:t_vendor_message_first_init_vs_refill]
  WHY:按副檔名數技術棧時(init 骨架推測、doctor 技術棧對照、筆記內容審派工詞共用),檔名以 .gradle.kts 結尾的 Gradle 建置腳本不算;一般 .kts 腳本照算 [出處:[[Issues/doctor把gradle建置腳本算成掃不到的測試檔]]] [因:小 Android 專案只有三支建置腳本就過門檻,doctor 唸「有 3 個 .kts 掃不到測試」,那三支不是程式碼也不含測試] [不選:整個 .kts 副檔名不數(一般 Kotlin 腳本會真的漏);只在 doctor 那段排(init 推測與派工詞照樣被灌水)] [test:t_doctor_stack_skips_gradle_build_scripts]
  PITFALL:取 git 根用 strip()/rstrip("\n") 會把目錄名自己結尾的空白或換行吃掉,同一目錄在 init、bootstrap、deinit、teardown、install 提示算出不同的根(init 會在旁邊另建一整棵、teardown 的來源 repo 守衛比不出相等) [出處:[[Issues/接上判準與取git根的剩餘小毛病]]] [根因:git rev-parse 印路徑原樣加一個換行,各取用點各自去尾] [修法:scripts/lumos 取 git 根一律過 _git_line(只去一個換行);_wt_changed_nofilter 跟收工點名鉤子是逐字複本,兩份留同語意手寫去尾;掛鉤檔另見 [[Issues/取git路徑去尾寫法剩餘不一致]]] [test:t_git_toplevel_keeps_dir_name_trailing_newline]
  WHY:圖譜資料夾名與 slug 的轉換只走 `_vault_rel`/`_slug_of_vault` 這一對,舊名 docs/knowledge 對到空字串 slug;init 在既有圖譜(非獨立圖譜 repo 根)上一律沿用它的 slug,update 與 doctor 的紀律區塊檢查也走同一對 [出處:[[Issues/舊名圖譜佈局docs-knowledge該移除支援或修init]]] [因:原本 init 只沿用 -knowledge 結尾的名稱、update 與 doctor 各自去尾碼,舊名專案照提示跑 init --force 另長 docs/<repo 目錄名>-knowledge、update 拼成 docs/knowledge-knowledge,原筆記被空圖譜遮住] [不選:移除 docs/knowledge 舊名支援(還在用舊名的專案會直接失效;常用目錄找不到不等於世界上沒有);拿 knowledge 當舊名 slug(既有 docs/knowledge-knowledge 專案會被誤指到 docs/knowledge)] [代價:空字串 slug 是約定,新寫的程式拼圖譜路徑要走 _vault_rel,自己拼 docs/<slug>-knowledge 會在舊名專案上拼錯;手建的 docs/-knowledge 去尾碼也是空的,_slug_of_vault 對它回 None、init 與 update 擋下、doctor 紀律區塊檢查明講推不出(代碼審 r2)] [test:t_wire_suggestion_keeps_legacy_docs_knowledge_vault,t_vault_slug_round_trip_rejects_bare_dash_knowledge]
  WHY:git 印路徑的旗標(--show-toplevel、--git-common-dir、--absolute-git-dir、--git-path、--show-prefix)輸出一律只去 git 加的那一個換行,而且單獨問一次、不跟別的值併成一次再照換行拆(路徑自己可能含換行;2026-12-30 產審查材料那處併著問,文件子集擋下),連目前結尾固定是 .git 或狀態檔名、strip 結果相同的取用點也統一(scripts/lumos 走 _git_line、掛鉤檔匯入不到就各自 removesuffix);守衛只掃 scripts/lumos 與 Claude 掛鉤 .py,已知沒統一的:危險指令確認掛鉤的 _git_out 包裝函式對所有輸出 strip(守衛看不到包裝函式內部;那處 --git-common-dir 只拿來判在不在暫存根底下、結尾固定是 .git,沒有行為差)、情境探針 scripts/scenario_probe.py 不在掃描範圍(strip 那處取 --absolute-git-dir、結尾固定是 .git 沒有行為差;splitlines 那處讀工具自建的暫存副本)、shell 掛鉤與腳本的命令替換(見 [[Issues/shell掛鉤取git根吃掉結尾換行]]) [出處:[[Issues/取git路徑去尾寫法剩餘不一致]]] [因:兩套寫法並存時新取用點會照抄錯的那套;結構守衛用 ast 在作用域內做污染追蹤(照 Semgrep taint mode),掃 scripts/lumos 與 Claude 掛鉤檔,指派右邊整棵子樹有來源就算,認單雙引號、splitlines、split、不限行距] [不選:逐處判斷有沒有行為差再決定改不改(守衛分不出哪處安全)] [test:t_git_path_strip_guard_cases]
  PITFALL:lumos init 給 C# 專案的預設測試指令 `dotnet test --filter …` 在根目錄有不只一支方案檔或專案檔時必死(MSB1011),一支測試都跑不到 [出處:2026-12-08 eShopOnWeb 實跑] [根因:設定骨架不看根目錄有幾支方案檔、專案檔] [修法:挑不出來時 run_cmd 留佔位 YOUR_SOLUTION_OR_PROJECT、_請先確認 列候選、印一行提醒(_init_cs_ambiguous;同 Android 的 YOUR_MODULE);恰好一支或同名的方案檔加專案檔照舊] [test:t_init_csharp_ambiguous_solution] [[Issues/測試指令跑不起來被規格閘當成紅]]
  WHY:init 給 C# 的兩條測試指令骨架都帶 --blame-hang-timeout 120s --blame-hang-dump-type none [出處:2026-12-10 C# 實驗小修第一批 E] [因:csharp-idioms〈選擇點〉強烈建議兩個一起帶,骨架不帶兩邊說法不一;傾印型別要 none 才過得了選擇點開跑前檢查] [test:t_csharp_lab_fixes_batch1]
  WHY:數技術棧副檔名時,跟 .NET 專案檔(.csproj、.fsproj、.vbproj)同層的 obj、bin 不進去;沒有專案檔的 bin 照算 [出處:2026-12-10 C# 實驗小修第一批 F] [因:init 說看到 69 個 .cs,13 支是 obj 底下的產生檔;Dart 的 bin/main.dart 是原始碼,不能放進共用略過名單] [不選:把 obj、bin 加進共用略過名單] [test:t_csharp_lab_fixes_batch1]
  WHY:doctor [D] 的紀律範本長度提醒只在工具鏈本體印 [出處:2026-12-10 C# 實驗小修第一批 I] [因:消費專案的範本是 init 裝進來的副本,瘦身提醒與它指的計劃在那邊修不了] [test:t_doctor_discipline_size_reminder]
  WHY:init 骨架宣告了選擇點涵蓋的語言(語言表的每一列)就印一行預告:第一個功能先開計劃寫 lands_in,不然推送前擋「無規格」;C# 另指到接入清單 [出處:2026-12-10 C# 全流程實驗發現 X] [因:照規則擋是對的,但探針第一個功能就撞上、init 與 CLAUDE.md 一句都沒講] [不選:只對 C# 預告(Kotlin 走同一道擋)] [test:t_csharp_lab_fixes_batch3]
  PITFALL:init 建新圖譜時先印建好骨架、又印「vault 已存在,跳過」;現在 _vendor_toolchain 已跑到建骨架那步時,cmd_init 第 4 步不再叫 _scaffold_project,來源不可用(vendor 沒跑到)時照舊補建 [出處:[[Issues/CSharp實跑查到的三個小毛病]]] [根因:建骨架的函式在 vendor 與 init 第 4 步各叫一次] [test:t_init_scaffold_reported_once]
  WHY:Swift 純套件初始化時不把預設測試指令換成不開模擬器的 swift test,只在說明裡多給一句替代指令 [出處:2026-12-18 設計審三席各自實測] [因:swift test 在主機上建置,套件用到 UIKit 這類 iOS 專屬介面就編譯失敗,而編譯失敗會被當成測試紅] [不選:看套件宣告的平台或 import 自動判斷——都是字面,條件編譯與相依套件會讓它判錯] [test:t_swift_init_run_cmd_package_vs_xcode] [[Projects/iOS跑過才算跑過_計劃]]
  WHY:那句替代指令的篩選結尾只要求左括號或行尾 [出處:[[Projects/iOS多模組依模組選測試指令_計劃]]] [因:要求左右括號相連時,帶參數的 Swift Testing 測試跑 0 支而且結束碼 0(2026-12-23 實測)] [不選:只收行尾(對 Swift Testing 全部對不到)] [代價:照舊提示設好的專案要自己換,工具不改既有設定] [test:t_swift_init_run_cmd_package_vs_xcode]
  WHY:Swift 純套件的探測照 C#、Android 的接法包成「第一次叫才掃、之後沿用」的函式再傳給產生說明的函式,雖然目前只有一個呼叫點 [出處:2026-12-18 代碼審架構對齊席] [因:同一段初始化的三種探測用同一種接法,接手的人不用在兩套之間猜] [不選:直接把根目錄傳進去在裡面掃——行為一樣,但跟鄰居形狀不同] [test:t_swift_init_run_cmd_package_vs_xcode] [[Projects/iOS跑過才算跑過_計劃]]
  WHY:初始化替 Android 多模組專案把模組資料夾列在設定骨架一個不生效的鍵裡、指令留佔位字,不直接寫成生效的模組指令表;Gradle 專案放在子資料夾而且往下正好一個時把平台根指過去(骨架改用多平台寫法),兩個以上不挑 [出處:[[Projects/初始化列出模組與多模組設定寫法_計劃]]] [因:工具不知道每個模組的 Gradle 路徑與任務名(模組可以在設定檔改位置、任務名隨風味不同),寫成生效的等於每個模組都拿一條跑不起來的指令;單平台寫法沒有地方寫平台根;挑錯平台根的後果是測試指令在錯的資料夾跑] [不選:工具推模組路徑與任務名(被否決過,會猜錯);找到多個時挑第一個] [代價:單語言專案也可能拿到多平台寫法,會碰到 [[Issues/多平台寫法下兩處仍讀最上層測試設定]];骨架要人逐列搬] [test:t_init_android_module_skeleton]
  WHY:初始化給 iOS 專案的測試指令改用 {LUMOS} xcodebuild-test,只剩方案與目的地要填 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 範圍 4] [因:舊的骨架要人填測試模組與類別,填完也只跑得到那一個類別] [test:t_swift_init_run_cmd_package_vs_xcode]
  SEE:[[Projects/iOS改動選擇點_計劃]] [[Systems/swift規則包]]
  WHY:消費專案的測試總檔是一個單檔 scripts/test_lumos.py,原本就有這支的專案才會更新,全新的不放(來源的入口加全部分檔合成),預覽、比新舊、複製都拿合成後的位元組,寫任何檔之前先組好 [出處:[[Projects/拆測試總檔_計劃]] 範圍 3] [因:來源拆成一百多個分檔,消費專案不改測試總檔,多裝一百多個檔沒有好處而且移除清單要跟著改] [不選:把分檔整個資料夾裝過去] [test:t_tsplit_vendor_bundle]
  WHY:全新安裝不放測試總檔;更新時專案有就換新、沒有就不補;名字留在安裝、拆除與防竄改名單 [出處:[[Projects/開新專案一次帶齊檢查_計劃]] 2026-12-25 協調者代裁,待主人複核;翻掉 2026-08-02 [[Issues/vendored測試套件在消費端假紅]] 的「不停止安裝」與 2026-12-24 [[Projects/拆測試總檔_計劃]] S6 對全新專案的部分] [因:它佔第一次推送秘密掃描的大半時間,超過時間上限就擋住首推,而消費專案平常不跑它;「工具有沒有壞」改由安裝指紋逐檔比加內附健檢每次推送真的跑] [不選:放寬掃描時間上限;掃描略過工具檔] [代價:新專案不能在本機跑整套工具測試,指紋對得上不代表安裝來源本身沒壞] [test:t_newproj_suite_not_shipped_fresh]
  WHY:初始化結尾先查證掛鉤真的接上才說已裝,沒成就說原因並印補救指令 [出處:[[Projects/開新專案一次帶齊檢查_計劃]] 範圍 7] [因:來源找不到或資料夾不是 git 專案時,中間印略過、結尾照說已裝,人會以為有檢查在跑] [不選:改離開碼(圖譜照樣建好了,會弄壞既有腳本)] [test:t_init_says_when_hooks_not_installed]
  WHY:拆除時點名還在叫專案內 lumos 的雲端檢查檔,不代刪 [出處:[[Projects/開新專案一次帶齊檢查_計劃]] 範圍 8] [因:拆完那幾步一定失敗;但那支檔裡也有專案自己的建置步驟] [不選:代刪或代改] [test:t_newproj_deinit_names_ci]
  WHY:安裝與更新時在 .lumos/vendored.json 記工具庫的提交編號(source),雲端照它取同一版規則檔 [出處:[[Projects/選擇點雲端補查_計劃]] 範圍 4] [因:型錄與規則包不裝進專案,雲端拿最新版會跟本機判得不一樣] [不選:把規則檔也複製進專案;雲端一律取最新版] [代價:規則檔有沒推的改動時記空字串,雲端那一步會停下叫人先推] [test:t_vendored_manifest_records_source]
  WHY:合併設定的那支只註冊家目錄裡已經有的掛鉤檔,缺的講還沒裝到、再跑一次安裝 [出處:[[Projects/指令改檔後推筆記_計劃]]] [因:舊版更新程式會用新版的合併腳本、卻照舊清單複製檔案;註冊了不存在的檔,Python 找不到腳本回 2,之後每條指令與編輯都被擋] [代價:在空的家目錄單獨跑合併腳本不會註冊任何東西] [test:t_cmdpush_codex_and_old_installs]
  PITFALL:安裝時把合併器的輸出接管線,非 UTF-8 的 Windows 會整支失敗、或認不得「要重新信任」那一行 [出處:governance/review-reports/code-指令改檔後推筆記/r1-intake.md] [根因:接了管線的 Python 子程序改用系統碼頁編碼,直接印到主控台時沒有這個問題] [觸發:把會印中文的 Python 子程序的輸出接起來讀] [修法:會印中文的那支自己在入口固定輸出編碼] [不適用:測試抓到真 bug 時不可以改測試的預期值] [test:t_cmdpush_codex_and_old_installs]
  PITFALL:專案、圖譜資料夾或筆記的名字帶換行、控制字元、看不見的字時,原樣印出來會像工具自己講的話,也會寫進給 AI 看的指示檔 [出處:2026-12-31 Android 新專案代碼審第 3 到 7 輪,[[Issues/圖譜資料夾名帶換行時體檢歸檔反安裝照樣印]]] [根因:每個印出來的地方各自處理,沒有共用一個寫法] [觸發:新寫一處把專案裡的資料夾名或檔名印出來、寫進檔] [不適用:名字只有中文、空白、表情符號這類看得見的字] [修法:印之前走 _path_show;要寫進檔的名字(初始化、更新)在入口就擋;印的地方有幾百處的(體檢)在輸出那一層統一換(_odd_names_shown)] [test:t_path_show_keeps_normal_names] [test:t_path_show_init_update] [test:t_path_show_deinit]
decisions:
  - content: 機器層 vs 專案層二分:install/uninstall/bootstrap 動機器共用項(~/.local/bin 全域 lumos、~/.claude skills+hooks);init/update/deinit 只動本 repo
    id: d1
    context: 同事 onboarding 與多 repo 使用需要分清「一輩子裝一次的機器設定」與「每個 repo 各自要做的」;deinit 反安裝若誤碰機器共用項會傷到其他 repo
    why_chosen: bootstrap 一鍵把機器層全裝(clone Lumos+全域+skills+repo hooks);init/deinit 對稱只在本 repo 增刪,deinit 明確不碰 ~/.claude,降低反安裝爆炸半徑
    decided: 2026-06-26
    valid: true
  - content: 全域 lumos 與 skills 用 symlink/junction 指向來源 clone(非 copy),graph-discipline.md 則 per-project 注入
    id: d2
    context: 工具更新如何傳到夥伴機器;若全 copy 則每次更新都要重裝
    why_chosen: symlink 那條 git pull 來源 clone 即吃到 CLI+skills 更新、免重裝;graph-discipline 速查必須跟專案 CLAUDE.md 走故只能 per-project 注入,刷新要重跑 init/update(雷:bootstrap 不加 --pull 不會更新)
    decided: 2026-06-26
    valid: false
    superseded_by: 同篇 2026-12-28 的新決策(全域 lumos 改經入口檔)
    ended: 2026-12-28
  - content: _VENDORED_TOOLKIT(5 檔常數)為 vendor 端與 deinit 端共用白名單;vendor 結尾以 filecmp 逐檔 diff 自癒
    id: d3
    context: 安裝端與移除端各自列舉檔名會漂移(漏移/漏裝);installer 子流程可能漏檔
    why_chosen: 單一常數消除安裝/移除白名單漂移;結尾自癒比對 src↔target 差異即覆補,把「installer 漏檔」收斂成可驗證的最終一致
    decided: 2026-06-26
    valid: true
  - content: vendor/bootstrap 的來源 pull 改 fail-closed:有 remote 卻拉不到即中止,逃生門 --allow-stale
    id: d4
    context: 原行為:git pull --ff-only 失敗只印一行警告就繼續 vendor→拿當下來源(可能落後/有本機分歧)覆蓋消費專案。消費端 mOrangePos 實戰咬過兩次靜默降版,警告混在一堆輸出裡看不到。「拿不到最新」與「確定是最新」兩種狀態原本走同一條路
    why_chosen: 備選A維持警告續跑(=現況,已證實會被滑過);備選B一律中止(會誤擋手動複製/slim 安裝的無 remote 來源,那是合法離線情境);備選C每次互動詢問(自動化/CI 場景不可用);選D精準 fail-closed——只有『有 remote 卻拉不到』才中止(無 remote=離線 clone 照跑),明示逃生門 --allow-stale 給離線/緊急。中止點在寫任何檔之前,不留半套。政策收進 _pull_source_or_abort 單一函式供專案層(_vendor_toolchain)與機器層(cmd_bootstrap)共用,避免兩處漂移(同 _VENDORED_TOOLKIT 白名單共用的既有教訓)。trade-off:來源長期離線又有 remote 的使用者每次要加旗標——以「誤擋一次的成本 << 靜默降版一次的成本」換
    decided: 2026-08-11
    valid: true
  - content: Citrus_Lumos_Full 鏡像與本工具鏈分家:本 repo 不再推送鏡像、不再視其為同步目標;鏡像自帶安裝入口與更新路線,獨立演進
    id: d5
    context: 鏡像原為本 repo 單向同步的複本(remote 名 Full),其安裝入口(get.sh/get.ps1/README/ONBOARDING/ARCHITECTURE)與 bootstrap 解析鏈第四段全部寫死指向上游 EnzoHsieh-Android/Lumos——2026-08-19 的 _self_repo_origin 只讓「已有 clone」的機器自足,curl 一鍵安裝那條路仍會把使用者拉回上游。2026-08-20 已在鏡像端把活路徑改指其自身(鏡像 commit e00de16,測試 2858/0),但只要本 repo 再推一次就會全部洗回去。
    why_chosen: Enzo 2026-08-20 明示「不再往 Full 推、讓它自足、與本工具鏈分離」。考慮過的替代:①維持單向同步、鏡像端改動每次手動重打(靠人記得,零守衛,已知會漂)②本 repo 加同步前守衛,推鏡像前檢查其活檔不得出現上游 URL(仍保留耦合,且多一道機制要養)③分家(採用)。選③因為它把耦合從根拔掉而非再加一道閘看守,與「機制總量本身是成本」一致;且鏡像更新路線(clone 自身 origin → lumos update 拉該 origin)2026-08-20 實測已自足,不需本 repo 參與。TRADE-OFFS:★兩邊從此會分岔——本 repo 之後的修正不會自動流到鏡像,鏡像要拿新功能得自己合併★;Verification/2026-08-19 記載的「鏡像已同步至最新 main」自此降為歷史快照、不再維持為真;移除 remote 只擋誤推,不擋有人手動 git remote add 再推,無機械守衛,靠本決策留痕。
    decided: 2026-08-20
    valid: true
  - content: 精簡版交付庫 Citrus_Lumos 分家:repo 內 slim/ 凍結(不刪、不再發布),交付庫獨立演進自負更新
    id: d6
    context: 精簡版與完整版鏡像的處境不同:交付庫本來就設計成獨立包(安裝/更新/卸載三條路徑只認自己,2026-08-20 實查零上游引用),更新路線早已自足;耦合點只有一處——★來源檔住在本 repo 的 slim/,靠人工 clone 交付庫後複製推送★(全 repo 查無任何自動化/CI 做這件事)。最後一次一致=2026-08-19。
    why_chosen: Enzo 2026-08-20 在兩案中裁 A(只停手不動刀)。考慮過的替代:①維持人工同步(耦合續存,靠人記得,已知會落後)②凍結不刪(採用):slim/ 留著、測試照跑、加 FROZEN 告示與七個節點橫幅,停止人工推送③整個移除 slim/:連帶動約 370 處測試引用與七個帶 ★INVARIANT★ 硬合約的節點。選②因分家目的是「更新路線互不干擾」,停手即達成;③的動刀風險(測試破洞、合約節點孤兒)換不到對等好處。TRADE-OFFS:★slim/ 從此是死碼但測試仍在跑它——會持續消耗 CI 時間並在改到共用 helper 時產生無意義的維護成本★;本 repo 與交付庫內容會分岔,「兩邊一致」不再是可依賴前提;凍結純靠 FROZEN.md 與節點橫幅,★無機械守衛擋人繼續改 slim/★。真要清除是獨立工作,屆時走完整審查。
    decided: 2026-08-20
    valid: true
  - content: skills 用 symlink/junction 指向來源 clone;全域 lumos 改成捷徑指到 repo 外的入口檔,入口記著來源 clone 的主程式位置、每次比對內容;graph-discipline.md 仍 per-project 注入
    id: d7
    context: 只讀不寫的查詢每次都要重新編譯整支主程式,多等約 1 秒
    why_chosen: 入口每次讀來源 clone 的內容,git pull 照樣下一句就是新版;放 repo 外,來源切到沒有啟動檔的舊版時 lumos 仍能用;來源旁邊沒有啟動檔時照舊指到原檔
    decided: 2026-12-28
    valid: true
  - content: 入口設好的 git 環境只給 lumos 自己叫的 git;使用者的測試、建置與檢查命令一律還原成他原本的環境,專案掛鉤也還原,只多留「不看替身、不看嫁接歷史」兩項
    id: d8
    context: 推翻 2026-10-14 代碼審定下、寫在本篇兩條 WHY 代價格的裁定(原裁定:lumos 起的所有子行程都繼承,使用者自己設的外部比對工具與差異選項在他的測試裡也不生效)。那會讓同一支測試經過 lumos 跑跟直接跑結果不同;2026-12-28 入口又多了檔案監看、外部比對、不改寫索引三類設定,影響面更大。待使用者複核
    why_chosen: 選還原:入口記住改過的變數,跑使用者指令時走 _git_user_env、會叫起專案掛鉤的 git 走 _git_hook_env(只照留不看替身與嫁接歷史那兩項,拿掉的話取出的檔會被換內容),原始碼守衛盯著每一處有沒有表態。不選逐點給 lumos 自己的 git 帶參數(呼叫點上百個,漏過三次)。代價:新開一個子行程要先想它是誰的指令。怎麼退回:讓 _git_user_env 原樣回傳 os.environ 的複本,並改回那四支測試的斷言
    decided: 2026-12-28
    valid: true
related:
  - "[[CLAUDE注入re-sync與版本標籤_計劃]]"
  - "[[Systems/slim-install-安裝器]]"
  - "[[Systems/slim-uninstall-一行卸載]]"
  - "[[Projects/收工點名問版本控制_計劃]]"
verified_by:
  - "[[Verification/2026-07-06_CLAUDE注入re-sync]]"
  - "[[Verification/2026-07-25_bootstrap一鍵對稱]]"
  - "[[Verification/2026-08-05_流程優化六件落地]]"
  - "[[Verification/2026-08-19_精簡版update指令落地]]"
  - "[[Verification/2026-08-20_gov-stats落地]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-08-21_doctor-run事件落地]]"
  - "[[Verification/2026-08-21_工具鏈體檢修復批]]"
  - "[[Verification/2026-08-22_指令索引與情境探針]]"
  - "[[Verification/2026-09-04_Codex完全支援S0安裝層驗收]]"
  - "[[Verification/2026-09-04_Codex完全支援S1hook適配驗收]]"
  - "[[Verification/2026-09-04_Codex完全支援S3量測驗收]]"
  - "[[Verification/TTY確認不取得控制終端驗證]]"
  - "[[Verification/2026-10-05_整段代碼審第三輪阻擋驗證]]"
  - "[[Verification/2026-10-05_事件帳Python段實作]]"
  - "[[Verification/測試品質分支推送前修復驗證]]"
  - "[[Verification/測試品質第四輪修補驗證]]"
  - "[[Verification/2026-12-19_初始化列出模組與多模組設定實驗專案實跑]]"
about_code:
  - get.sh
  - scripts/lumos
  - scripts/merge-claude-settings.py
  - install.sh
  - get.ps1
  - scripts/install-hooks.sh
  - scripts/install-graph-toolchain.sh
---
# lumos-cli-lifecycle

`scripts/lumos` 的生命週期原語群:`install` / `uninstall` / `bootstrap` / `init` / `update` / `deinit`。管「Lumos 工具鏈如何裝上機器、裝進專案、更新、反安裝」。圖譜讀寫指令(`new`/`set`/`lint`/`doctor` 等)不在此節點。

## 兩層分工(本節點核心心智模型)
| 層 | 指令 | 動到哪 | 頻率 |
|---|---|---|---|
| **機器層** | `install` / `uninstall` | 全域指令 `~/.local/bin/lumos`(指到 repo 外的入口檔 `~/.local/share/lumos/entry.py`)、編好的主程式 `~/.cache/lumos/build/`(查詢時產生,解除安裝時刪)+ user-scope skills(`~/.claude/skills/`) | 每台機器一次 |
| **機器層(一鍵)** | `bootstrap` | 上面全部 + 自動 clone Lumos 源 + 該 repo hooks(`~/.claude/hooks/` + settings 註冊) | 同事 onboarding |
| **專案層** | `init` / `update` / `deinit` | 本 repo:`docs/<slug>-knowledge/` vault、`scripts/` vendored 工具組、`CLAUDE.md` 注入區塊、`git core.hooksPath` | 每個 repo |

deinit(專案層反安裝)**不碰機器共用項**;細節見 [[Systems/lumos-deinit]]。

## 各指令一句話
- `install [--force]`:全域 lumos(Unix 捷徑 → 入口檔 `~/.local/share/lumos/entry.py` → 原檔 / Win `lumos.cmd` shim)+ 連帶裝 user-scope skills;檢查 `~/.local/bin` 在不在 PATH。
- `uninstall`:對稱移除全域指令、入口檔、編好的主程式 + skills(symlink/junction/複製夾都清,junction 用 `os.rmdir` 只移連結不跟進 target)。
- `bootstrap [--lumos-url --lumos-home --pull --init]`:一鍵裝好機器層全部 + 專案層自動接線(分流跟 install 結尾、enforcement 共用 `_project_wire_cmd` 判準:已接上——有圖譜且 `scripts/lumos`、`scripts/hooks`、CLAUDE.md 都在——只設 core.hooksPath/根目錄本身就是圖譜的獨立圖譜 repo 不裝專案層/有圖譜但缺任一樣的中間態印判準給的指令 `lumos init --force`、不自動動/無 vault 經 `_confirm_tty` 確認後 auto-init、`--init` 免確認/非 git 只機器層);預設**不** pull 既有 clone(要 `--pull`)。
- 決策 d3 原文的「結尾自癒」「installer 漏檔」是 bash 安裝器時代的說法(決策紀錄保留原文不改):現在工具檔只在 `_vendor_toolchain` 結尾那一圈依 `_vendored_pending` 精確清單逐檔複製,這圈就是唯一的複製步驟,沒有另一個會漏檔的安裝器子流程(見上面 WHY 行與 [[Issues/init印installer漏檔讓人以為安裝出錯]])。
- `init [--name --force --no-hooks --no-pull]`:在當前 repo 建 vault(6 資料夾 + `.gitignore` + `MOC/index.md` + CLAUDE.md 注入)+ 預設 vendor 工具組 + 裝 pre-commit/pre-push 閘。
- `update [--source --no-pull --allow-stale --dry-run]`:從 Lumos 唯一源刷新「本專案」vendored 工具組(= git pull 源 + 重 vendor);圖譜資料受 skip 保護不動。`--dry-run` 用目前的來源預覽會改哪些規範檔與工具檔,不拉、不寫任何檔,結尾印帶 `--source`、`--no-pull` 的套用指令([[Projects/update預覽規範檔變更_計劃]])。
- `deinit`:對稱反安裝(見 [[Systems/lumos-deinit]])。

## 關鍵機制
- **分發=symlink 指向源**:`install`/`_install_skills` 把 skills 連到來源 clone,全域 lumos 經入口檔指到它(入口每次比對原檔內容,見 [[Systems/查詢啟動檔]])(`$LUMOS_HOME`,預設 `~/harness/lumos-toolchain`)。`git pull` 來源 clone 即吃到 CLI 行為 + skill 更新,免重裝;但 `graph-discipline.md` 速查是 `_scaffold_project` per-project 注入專案 `CLAUDE.md`,要重跑 `init`/`update` 才刷新。
- **`_link_or_copy` 跨平台 + 冪等**:Unix `symlink_to`、Win `mklink /J` junction(輸出走 OEM 碼頁,`errors="replace"` 防 UnicodeDecodeError)、皆失敗 fallback `copytree`(失去 pull 即更新)。重跑須冪等且絕不刪來源(`t_link_or_copy_idempotent`)——junction/空夾用 `os.rmdir` 只移連結本身、不跟進 target。
- WHY: 安裝與卸載共用精確白名單 [出處:[[Projects/測試品質工具接線_計劃]]] [因:新增 sidecar 後正文列舉未同步，會誤導接手者漏帶配套；清單從本篇程式的 `_VENDORED_TOOLKIT` 查，不在正文保留第二份]。
- **資料保護**:`_scaffold_project` 偵測 vault 已存在即 skip;`init --force` 也只重裝 hooks/工具組,vault 內容不動。
- **來源自我保護**:`deinit` 偵測 `root==_lumos_src()` 即 `return 2`(不可在 Lumos 源本身跑專案層指令);`update` 在來源 repo 自身只刷新紀律區塊、回 0(`--dry-run` 只預覽紀律區塊)。
- **hooks 安裝**(`_install_hooks_py`):①`git config core.hooksPath scripts/hooks` ②Claude hooks `.py` copy 進 `~/.claude/hooks/`(個別檔不用 junction,因 `mklink /J` 只連目錄)③`merge-claude-settings.py` 用 resolved python 註冊 settings。

## 已知限制 / 雷
- PITFALL: 2026-10-05 推送前全套測試實跑發現，session leader 在 `_confirm_tty` 的第二階開啟測試用 PTY slave 時若未帶 `O_NOCTTY`，關閉 master 會讓測試程序收到 SIGHUP（rc 129），而非測例正常結案。`python3 scripts/test_lumos.py -k confirm_tty_unit` 修前停在「prompt 有寫進 tty」，修後 6 passed、0 failed；POSIX `open()` 對 `O_NOCTTY` 的定義是避免取得控制終端（https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html）。若之後更動終端開啟旗標，重跑全套分片與 `t_confirm_tty_no_ctty_session_survives`——那支自己以新 session 啟動、先斷言沒有控制終端，拿掉 `O_NOCTTY` 會翻紅；`confirm_tty_unit` 只在執行器本身恰好是沒有控制終端的 session leader 時才走得到這條路，在一般終端機裡拿掉 `O_NOCTTY` 照樣全綠，不能單獨當重驗（下方 PITFALL）。[出處:code-probe-postreview-dispatch-ledger r7 CTR7-02]
- `bootstrap` 不加 `--pull`,既有 clone 會跳過更新 → 直接 `git pull` 來源 clone 最乾脆。
- `_link_or_copy` fallback 到 copytree 後就失去「pull 即更新」(該機器無法建連結時)。
- bootstrap/init 裝完 hooks 需**重啟 Claude Code session** 才載入 L1/L3 hooks。
- 源起:CLI 核心非日報觸發(基礎設施原語,非由 governance 日報 gap/inspiration 驅動;`governance/reports/*` 無對應項)。
- ★改了 repo 裡的 hook 檔不等於已部署★(2026-09-18 實測):同一支 hook 存在於三類位置——repo 裡的原始檔、家目錄下兩份(兩種 AI 工具各一)、以及每個接入專案自己的一份。改完要跑安裝指令才會同步到家目錄那兩份;接入專案那份是另一個指令、而且要在各專案裡各跑一次。**當天實測家目錄那份的內容雜湊跟 repo 裡的不一樣,也就是已部署的版本落後**。改 hook 的計劃要把「改完跑一次安裝指令、對兩個部署位置各比一次 sha256」寫進驗收,否則改對了也等於沒改。
- ★接入專案那份退不乾淨,這是限制不是待辦★:整個工具裡沒有任何地方登記「這台機器上有哪些專案裝過」,所以沒有清單可以枚舉,也就無法確認是不是都更新/退回了。想要可保證得先做一個安裝登記機制,那是獨立題目。回頭條件=下次因為「某個接入專案跑的是舊版」踩到坑時,重新評估要不要做。單源 [[Projects/收工點名問版本控制_計劃]]〈回退〉節。

## 相關
- 對稱反安裝細節:[[Systems/lumos-deinit]](唯一有獨立設計稿 `docs/design/2026-06-26-lumos-deinit.md` 的生命週期指令)。
- 圖譜讀指令群:`scripts/lumos` `new`/`set`/`lint`/`doctor` 等:[[Systems/lumos-cli-read]]。
- 圖譜寫指令群(`new`/`set`/`rename` 等):[[Systems/lumos-cli-write]]。
- 原生 Windows 支援細節(junction、lumos.cmd shim、OEM 碼頁處理):[[Systems/native-windows-support]]。
- 實作落點:`scripts/lumos` `cmd_install`/`cmd_uninstall`/`cmd_bootstrap`/`cmd_init`/`cmd_update`/`cmd_deinit` + helper `_vendor_toolchain`/`_install_skills`/`_install_hooks_py`/`_link_or_copy`/`_scaffold_project` + 常數 `_VENDORED_TOOLKIT`/`_SKILLS`/`_INIT_SUBDIRS_FULL`。`_INIT_SUBDIRS_FULL` 是 vault 六夾:Systems、Verification、Projects、Issues、Sessions、MOC。`_SKILLS` 是 install 時裝入 user-scope 的三個 skills:lumos-project-notes、lumos-core-knowledge、lumos-design-loop。
- 分發機制脈絡:user-memory `lumos-update-distribution`。

PITFALL: 無控制終端的 session leader 用 `os.open(tty, O_RDWR)` 開 pty slave，可能把它取得成 controlling terminal；關閉後 runner 收到 SIGHUP 129，讓全套測試沒有摘要就中斷 [出處:[[Verification/TTY確認不取得控制終端驗證]]] [根因:沒有控制終端的 session leader 開終端裝置時，核心會把它當成控制終端] [test:t_confirm_tty_no_ctty_session_survives]。既有的 `t_confirm_tty_unit` 在有控制終端的開發機上走不到這條路，拿掉 `O_NOCTTY` 照樣全綠，不能當防回歸；新測試另開子程序，先斷言它是 session leader 且開不了 `/dev/tty` 才驗收不到掛斷。`_confirm_tty` 開 tty 時在平台有提供才加 `O_NOCTTY`，保留 Windows fallback 與既有三階確認語意。
## Claude 外掛(事件帳、審查席隔離)的安裝與移除(2026-10-05,[[Projects/Lumos事件帳_計劃]];2026-10-06 改多支,[[Projects/審查席唯讀隔離_計劃]])

- **多支外掛**:外掛不是單一常數,是完整 id 清單 `_LUMOS_PLUGINS`(事件帳、交棒脈絡、審查席隔離三支;交棒脈絡那批 [[Projects/Claude-mod第二批_計劃]] 先合進主線)。逐支各自裝、各自印一行,回傳取最差的一支;來源 repo 市集檔沒列的那支略過、不硬裝(舊來源還沒有新外掛時不會整段失敗);裝完以列表確認真的在(第一次查詢撞到另一支同時在寫也交給等待重查)。不跑 `marketplace update`:資料夾型市集 install 時直接讀市集檔,2026-10-06 用隔離的 Claude 設定資料夾實測,新增外掛不更新也裝得上。移除逐支獨立;★全部成功才移除市集,任一支失敗就保留市集★——移掉會讓那支外掛變成找不到來源的孤兒;手動補做只列失敗的那幾支;市集確定是我們的才加移除市集那條,判不出來照列並附一句先確認來源,確定不是我們的就不叫人刪(代碼審 r1)。外掛本身見 [[Systems/lumos事件帳]]、[[Systems/lumos-guard]]。 測試:`t_install_registers_context_plugin`、`t_install_registers_guard_plugin`、`t_lumos_plugin_install_edge_cases`;市集與清單一致:`t_plugin_market_matches_list`。

- **裝**:`_sync_global_hooks(src, "claude")` 在合併器之前呼叫一次 `_sync_claude_plugin()`(只留這一個呼叫點;它不讀 settings.json,合併器失敗提前返回也不受影響)。bootstrap 起安裝子行程時把 `LUMOS_HOME` 傳進去,子行程的 `_lumos_src()` 才會指到這次的來源(代碼審 r1 合約席抓到原本沒傳)。來源先解成絕對真實路徑再交給 claude。所以 `lumos install`、`update`、`bootstrap`、`init`、vendor 都會確保外掛在。市集來源一律 `_lumos_src()`,不用執行中這支 lumos 的位置:資料夾型市集是直接讀來源資料夾,登記成會被刪的 worktree 外掛就會失效。同名市集指向別的本機路徑 → 先移除再加(兩邊正規化後比);同名但不是本機資料夾(使用者自己加的)→ 不動、回 failed。add 或 install 回錯時再查一次清單,已經是想要的狀態就算成功(另一支 install 同時跑先做完了);移除舊市集後加新的失敗,訊息教重跑 `lumos install --force`。只算使用者範圍裝的那份(專案範圍那份只在那個專案生效)。claude 的列表輸出不是「物件組成的清單」一律當失敗、不丟例外。
- **狀態**:外掛步驟自己回 ok / absent(找不到 claude 或測試開關)/ no-source(來源 repo 沒有市集檔,或市集檔沒列那一支)/ failed,每支各印一行(都走 `_plugin_sync_msg`),回傳取最差的一支,★不併進 `_sync_global_hooks` 的回傳字串★——`cmd_install` 只認 merge-failed、`_sync_global_claude` 用等於 ok 判斷,混進新值會誤判。所以外掛失敗不改 `lumos install` 的回傳碼。那一行會出現在呼叫端印的「全域 hooks 已同步」之前,刻意不為順序改四個呼叫端。
- **移除**:`cmd_uninstall` 開頭的探針拒絕之後呼叫 `_teardown_claude_plugin()`;`lumos teardown` 第三步就是 `cmd_uninstall`,兩個指令都會移除、都受探針保護。外掛有列出就移除;市集存在且來源是我們的就以 `--scope user` 移除(外掛沒列出也要);兩者都沒有或找不到 claude 時安靜略過;成功印出移掉了什麼;失敗印還沒做成那幾步的手動指令。teardown 的確認清單有列出外掛與市集。只移除使用者範圍那份(`--scope user`;專案範圍那份不是我們裝的,不帶範圍 uninstall 還會失敗);任一支外掛移除失敗就保留市集(見〈多支外掛〉);`cmd_uninstall(source)` 收 `teardown --source` 傳下來的來源(代碼審 r2)。安裝端 add 或 install 回錯時最多再等三次、每次一秒再查(另一支 install 可能還在寫);來源不是預設位置或有設 `LUMOS_HOME` 時會印出登記的來源路徑;救援訊息依哪一步失敗照實說。★不要掛在 `_teardown_global_claude`★(那是只有測試呼叫的相容包裝)也不要掛在 `_teardown_global_hooks`(設定檔壞掉時會提前返回)——設計審第二輪兩席獨立抓到。
- **測試隔離**:測試執行器在建拋棄式家目錄的同一處設 `LUMOS_SKIP_CLAUDE_PLUGIN=1` 並清掉 `CLAUDE_CONFIG_DIR`,既有的 install / uninstall 測試因此不會碰真的 claude;要測外掛的兩支自己取消開關、放一支假的 claude。測試:`t_install_registers_ledger_plugin`、`t_teardown_removes_ledger_plugin`、`t_runner_isolates_claude_plugin`、`t_install_registers_guard_plugin`、`t_lumos_plugin_install_edge_cases`(裝完確認重試、訊息走共用函式、移除時判市集歸屬、市集檔怪內容)。事件帳本身見 [[Systems/lumos事件帳]]。

WHY: 新test-quality sidecar沿精確vendor白名單部署及清理 [出處:[[Projects/測試品質工具接線_計劃]]] [因:來源CLI可用但consumer沒模組會成空殼，精確路徑避免刪除使用者同目錄其他檔案]。執行卷證邊界歸[[Systems/test-quality-cli]]。

PITFALL: 部署缺少遞移sidecar曾漏過core模組的備援攔截 [出處:code-test-quality-native-push/r1-邊界-codex.md b1] [防回歸:test_partial_sidecar_returns_structured_invalid、test_missing_all_sidecars_explains_update、test_missing_quality_sidecar_does_not_break_legacy_help]。精確名單沿安裝白名單取得，維持單一來源；舊命令仍可用，新的不完整命令要求update。

PITFALL: test-quality sidecar 內容變更卻漏更 bundle 指紋時，consumer 會把整套工具判為配套版本不一致 [出處:[[Verification/測試品質第四輪修補驗證]]] [防回歸:test_test_quality_cli.py 全套]。拒收是預期的安全行為；修改白名單內 sidecar 時，來源檔與 `scripts/lumos` 的內嵌指紋必須在同一提交更新。

## init 對 Vite 專案給 vitest 的指令(2026-10-15,[[Projects/前端框架從vue分出_計劃]] F1)

設定骨架猜到 `node-jest`、而 repo 根 package.json 的依賴有 `vitest`(或依賴看不出測試工具、根目錄有確切副檔名的 `vite.config.*`/`vitest.config.*`)時,改寫 `node-vitest` 與 `npx vitest run -t {method}`(單語言與多平台兩種骨架都換,`_推測` 欄多一句理由);只看根目錄。依賴有 jest 沒有 vitest 的照舊給 jest(代碼審 r1 折入,測試 t_init_skeleton_vite_with_jest_stays_jest);沒有這些跡象的也照舊給 jest。測試 t_init_skeleton_vitest_from_vite_config、t_init_skeleton_vitest_from_package_dep、t_init_skeleton_jest_default_kept。

## init 看到 eslint 設定會提醒(2026-10-15,[[Projects/前端框架從vue分出_計劃]] W7)

init 收尾 `.lumos/lint.json` 不存在、repo 根有 eslint 設定時,印一行 `⚠ 看到 eslint 設定 <檔名>…`,下一行獨立印 `lumos doctor`(範本在健檢 [F] 段);不寫 lint.json。細節在 [[Systems/lint-declaration-health]]。 Swift 專案沒接 SwiftLint 時(整專案宣告沒有 swift 鍵,逐檔宣告的 swift 底下也沒有規則包以外的命令;逐檔宣告的 swift 是空清單時當成專案自己停用、不印),收尾同樣印一行 SwiftLint 沒接、下一行獨立印 `lumos doctor`,不寫宣告檔([[Projects/iOS新增告警接SwiftLint_計劃]])。Swift 規則包沒接只由健檢講、初始化不另加一行([[Projects/iOS規則包接回合結束檢查_計劃]])。

## init 對 Android 多模組與放在子資料夾的 Gradle 專案(2026-12-19,[[Projects/初始化列出模組與多模組設定寫法_計劃]])

- **平台根**:repo 根自己是 Gradle 專案時跟以前一樣。不是的話,往下正好一個頂層建置根(路徑過得了設定檔的相對路徑規則)就把 Kotlin、Java 測試平台的 `root` 指過去。單平台寫法沒有地方寫 `root`,所以這種專案的骨架改用多平台寫法、只有一個平台段。找到兩個以上不替人挑:說明欄列出候選、終端多印一行。挑錯的後果是測試指令在錯的資料夾跑,而且不一定有聲音,所以寧可留給人。
- **模組骨架**:判成 Android、而且過濾後的模組資料夾有兩個以上時,骨架多一個不生效的鍵把資料夾列出來,指令留佔位字。不替人填 Gradle 路徑與任務名:「工具推模組與任務名」被否決過(每個模組、每種風味的任務各一條,會猜錯),實驗專案就有資料夾與 Gradle 路徑不同的模組。
- **只列過得了模組指令表載入檢查的資料夾**:表裡一個鍵不合,整張表都不生效;把不合的資料夾也列出來,等於遞給人一張照搬就壞的表。沒列的個數會在說明欄講。
- **純 JVM 的多模組專案不列**:頂層的 `./gradlew test --tests` 本來就會跑所有模組,不需要表。
- repo 根就是 Gradle 專案、只有一個模組的骨架跟改之前逐字相同(`t_init_android_run_cmd`、`t_init_writes_config_skeleton` 守)。
- 已知限制:骨架改用多平台寫法之後,工具裡還有兩處直接讀最上層測試設定、不走平台資料的程式,會把這種專案當成 C#,見 [[Issues/多平台寫法下兩處仍讀最上層測試設定]]。
- 模組資料夾怎麼列、跟既有認法差在哪,見 [[Systems/gradle模組認法]]。
