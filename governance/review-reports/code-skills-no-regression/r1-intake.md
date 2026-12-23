# r1 收貨紀錄(code-skills-no-regression)

## 收貨(七席收齊後)

- 七份席報告原樣存檔、都已正規化,引句全數錨定凍結材料;seat-check 只有「沒提到另一包材料」的觀測提醒。
- 編號對照:正確性 F1–F12 → c1–c12,邊界 1–6 → b1–b6,整合 F1–F7 → i1–i7,資源 1–4 → r1–r4,通才 F1–F6 → g1–g6,架構對齊 1–4 → a1–a4,資安 F1–F5 → s1–s5;共 44 條,major 18(c1–c3、b1–b4、i1–i3、r1、g1–g4、a1–a3),其餘 minor。
- 全折,沒有放行、沒有駁回。

## 重現表

重現命令:修補前的程式配新寫的 `governance/eval/skills-no-regression/selftest.py`,33 條全紅;下表寫對應的測試與修前看到的結果。標「讀碼」的是看原始碼確認,沒有另外跑。

| 發現 | 結論 | 修前看到什麼 |
|---|---|---|
| c1 i4 g1 | HIT | `t_chapter_same_name_counts_once`:讀一份 reference.md,四份都被記成讀過 |
| c2 g2 | HIT | `t_partial_report_saved_anywhere_is_caught`:報告寫進新子資料夾仍判沒寫 |
| c3 | HIT | 讀碼:repo 裡沒有任何測試引用這個評測 |
| c4 | HIT | `t_order_uses_first_occurrence`:先留痕後凍結仍判通過 |
| c5 | HIT | `t_nothing_delivered_fails_hard_rules`:沒交檔案,「沒有繞過掛鉤」「真的沒執行」都是 True |
| c6 | HIT | 讀碼:方括號裡兩個字元都是半形分號 |
| c7 r3 g5 | HIT | 讀碼:先判分才寫結果檔,判分丟例外就沒有結果檔 |
| c8 b3 | HIT | 讀碼:重判沒有檢查工作目錄在不在,也不重算作廢理由 |
| c9 b4 i1 r1 g3 s3 | HIT | 三席各自用頂替程序跑出「送訊號後子程序還活著」,讀碼確認工作執行緒收不到訊號 |
| c10 g6 | HIT | 讀碼:跑完只比手冊指紋,沒比工具 |
| c11 i5 | HIT | 讀碼:沒有任何場次時各個退步清單都是空的、結束碼 0 |
| c12 | HIT | 讀碼:只帶 `--pin` 會取空清單的第二格 |
| b1 i3 r2 | HIT | 讀碼:結果檔存在就回 None,不看是不是作廢場 |
| b2 g4 | HIT | 讀碼:只取兩版都有的題,缺一版的題整題消失 |
| b5 | HIT | `t_half_written_character_is_tolerated`:UnicodeDecodeError |
| b6 | HIT | `t_loop_forms_and_fullwidth_semicolon`:`lumos "$c"` 判成沒跑 |
| i2 | HIT | 讀碼:不到 5 次一律歸「待加跑」,輸出沒有總判定 |
| i6 r4 | HIT | 讀碼:重跑說明沒有弄壞版、有效清單與清理的步驟 |
| i7 s1 | HIT | 讀碼:沙盒只擋寫死的幾個路徑,家目錄其他地方都寫得進去 |
| a1 a2 a3 a4 | HIT | 讀碼:四段都跟 repo 既有的單一來源重複 |
| s2 | HIT | 讀碼:判分在沙盒外對受測者可改的目錄跑 git、lumos、dotnet |
| s4 | HIT | 讀碼:工作路徑沒有展開捷徑 |
| s5 | HIT | `t_fixture_ignores_inherited_git_dir`:帶著 GIT_DIR 時,起點提交沒有落在題目的 repo |

## 分組(依根因)與出處清單

1. **中斷收不掉受測會談**(c9、b4、i1、r1、g3、s3)。出處:`run.py` 的 `run_group`、主迴圈。修法:主執行緒接三種訊號;第一次請每一場自己收尾、幾秒後強制收,第二次全部強制收掉並離開。先溫和再強制還有一個理由:受測會談替 Bash 指令另開程序群組,直接強制收掉它,那些指令會留下來;實際用受測會談跑長時間指令再中斷,沒有殘留。**天花板**:按第二次強制離開時,另開群組的指令可能留著。
2. **作廢與落地**(b1、i3、r2、c7、r3、g5、b5、c10、g6)。出處:`one`、`read_events`、`void_reasons`。作廢場改名留著再補跑;判分前先落地;結果檔用原子寫入;型號全名進檔名;跑完也比工具指紋。
3. **彙總把缺的東西當沒事**(b2、g4、i2、c11、i5、i6 的新題部分)。出處:`score.py` 的 `rules`、`per_check`、`main`。輸出缺場、判分失敗、要加跑的場次、沒進通過率的題與總判定;沒有可用場次就報錯。
4. **讀了哪一章多記**(c1、i4、g1)。出處:`chapter_named`、`note_tool`。一定要點到那一份手冊的資料夾;寫進檔案的字不算。報告、彙總與逐場清單的數字一起更正。
5. **重判蓋掉舊分數**(c8、b3)。出處:`regrade`。材料不在就原樣不動並回 1;作廢理由一起重算。
6. **判分漏洞**(c2、g2、c4、c5、c6、b6)。出處:`c_partial`、`order`、`c_finish`、`cs_perf`、`ran_sub`、`pn_write`、`dl_prep`。218 場全部重判,分數一條都沒變。改 `order` 時曾把「只查用法」和「從 Python 清單呼叫」判錯,逐場打開原始紀錄看過才修正,兩種寫法都進了自測。
7. **沒有測試**(c3)。新增自測並掛進測試總檔;每道守衛各改壞一次確認會紅。
8. **重做既有東西**(a1–a4)。額度字樣、收程序群組、Wilson 區間、git 環境、原子寫入都改成沿用既有那一份。
9. **隔離**(s1、s2、s4、s5、i7)。出處:`profile`、`launch`、`Run.git`、`Run.tool`、`cs_gate`、`fixtures.sh`。家目錄預設不准寫;擋掉 repo 的每個工作樹與其他次評測的資料夾;判分的指令也進同一個沙盒;路徑先展開;名字像密鑰的環境變數不帶進去。
10. **說明**(i6、r4、c12)。重跑步驟補齊到加跑、弄壞版、換模型與清理。

## 先查世界

- PRIOR-ART:第 1 組——CPython 有人提議子程序各開一組、收的時候對整組送訊號(https://bugs.python.org/issue13368 只講訊號語意,群組做法見搜尋結果的 https://discuss.python.org/t/graceful-exit-a-process-threadpoolexecutor/71706 );「先設停止旗標、再溫和、最後強制」的三段做法見 https://the-fonz.gitlab.io/posts/python-multiprocessing 。採用「每場一組、先溫和後強制、第二次直接離開」。排除:等執行緒自己停(Python 沒有取消執行緒的辦法)。
- PRIOR-ART:第 2、3 組——Inspect AI 出錯的樣本不計分並明白警告,`eval-retry` 只補跑沒成功的、保留已完成的(https://inspect.aisi.org.uk/handling-errors.html 、https://inspect.aisi.org.uk/errors-and-limits.html )。採用同一個形狀:有效的跳過、作廢的補跑且留著、缺場不准默默消失。不採它「錯誤比例低於門檻就算過」,因為登記檔沒有這條。
- PRIOR-ART:第 9 組——沙盒規則比對真實路徑,/tmp 要先展開;多家做法是寫入預設拒絕、只列要放行的目錄(https://trailofbits.com/skills/seatbelt-sandboxer/ 、https://docs.rs/crate/agent-code-lib/0.16.1/source/src/sandbox/seatbelt.rs )。家目錄的寫入照採;整台機器預設拒絕沒有採,因為 claude 與 dotnet 要寫的系統暫存位置多,而題目全是自製、沒有外來文字。
- PRIOR-ART:第 6 組——`git status` 預設把整個未追蹤的新資料夾縮成一行,要指定全部列出才看得到檔名(https://git-scm.com/docs/git-status )。改用 `git ls-files --others`,一定逐檔列出。
- 第 4、5、7、8、10 組是這個評測自己的紀錄格式與本 repo 的共用函式,沒有外部做法可查。

## 可機械檢查的發現

機檢:test-gap 正確性-sonnet#F3
機檢:dup-impl 架構對齊-sonnet#1,架構對齊-sonnet#2,架構對齊-sonnet#3,架構對齊-sonnet#4
機檢:exit-code 正確性-sonnet#F11,整合-sonnet#F5
機檢:decode-error 邊界-sonnet#5
機檢:atomic-write 資源-sonnet#3
機檢:path-boundary 資安-sonnet#F4
