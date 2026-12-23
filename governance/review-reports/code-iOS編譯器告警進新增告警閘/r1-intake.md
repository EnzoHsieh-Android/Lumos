# 代碼審 r1 收貨紀錄

審的範圍:871231f4a76988c15be00e03790b9b2a4e083a7b..58baf668df04f252bb1c9064da340369a4651792(快照 `r1-snapshot.patch` 由這兩版產生)。七席全到齊才開始改程式。正確性席的報告因格式不合退回該席重交兩次,內容由該席自己改寫。

派工時圖譜鏡頭沒附上(這個範圍要算約 60 秒,掛鉤只等 45 秒),改成先算好存檔、叫各席自己讀。

## 重現

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| c1 | 正確性 F1 | 複本把寫涵蓋清單與寫報告兩行對調,跑 `-k xcodebuild_sarif` | 補測試前全綠,補後 1 failed | HIT |
| c2 | 正確性 F2 | 讀差集函式與展開檔還原結果:行號一律是巨集開頭那一行 | 同一個預覽區塊裡消一條、添一條同類,新增 0 條 | HIT |
| c3 | 正確性 F3 | `grep -c destination skills/swift-idioms/SKILL.md` | 0 | HIT |
| b1 | 邊界 F1 | 真 Xcode 27.3 建含 `Café.swift`、`René.swift` 的套件,比結果檔、原始檔清單、git 三邊的寫法 | 結果檔是拆開的、另兩邊是合併的;閘的接線測試狀態 clean | HIT |
| i1 | 整合 F1 | 讀技能文件那一節 | 「上面第 3 步」指到的是跑檢查,不是加告警的那一步 | HIT |
| i2 | 整合 F2 | 讀說明字串與 `_xcb_build` | 建置失敗照樣交報告、回 0,說明卻寫失敗 rc2 | HIT |
| i3 | 整合 F3 | 同一條對不回去的告警給兩次 | 講 2 條 | HIT |
| i4 | 整合 F4 | `grep xcodebuild commands/INDEX.md` | 0 筆 | HIT |
| s1 | 資源 F1 | 真 Xcode 27.3、400 支檔的套件、編到一半逾時,數還活著的編譯程序,各兩次 | 修前 10 支全留著 | HIT |
| s2 | 資源 F2 | 同 i1 | 同 i1 | HIT |
| g1 | 通才 F1 | 同 i3 | 同 i3 | HIT |
| g2 | 通才 F2 | 同 c3 | 同 c3 | HIT |
| g3 | 通才 F3 | 同 i2,看第 1 步 | 沒叫人確認建置成功 | HIT |
| a1 | 架構對齊 F1 | 對照 `dotnet-sarif` 列在哪幾處 | reference.md 與 INDEX.md 兩處都少 | HIT |
| a2 | 架構對齊 F2 | 讀共用函式名 | 兩個來源共用卻掛 C# 的前綴 | HIT |
| x1 | 資安 F1 | 真 Xcode 27.3,同一個有外部套件的專案,帶與不帶 `GIT_DIR` 各建一次 | 帶著:Could not resolve package dependencies、涵蓋清單 0 位元組;不帶:成功 | HIT |

證據包那一筆(E01b094d03921,開檔沒關)各席一致判誤報:用 `with` 開、讀完即關。

機檢:test-gap 正確性-sonnet#F1
機檢:unicode-norm 邊界-sonnet#F1
機檢:count-mismatch 整合-sonnet#F3,通才-sonnet#F1

## 根因分組、出處清單與選例

- G1 檔名寫法不同(b1)。出處:`_xcb_items` 的位置改寫、`_xcb_macro_sites` 的檔名比對;原始檔清單本身照磁碟寫法,閘端拿 git 的檔名比。同族看過:C# 轉接的路徑來自編譯器輸出文字,跟磁碟同一種寫法,不受影響。
  - 原問題:`App/Café.swift` 加告警要擋下;保留:純英數與中文檔名照舊、清單外的檔照舊寫出位置。
- G2 掛鉤的 git 變數傳給建置(x1)。出處:`_xcb_build` 起 xcodebuild 那一處。同族看過:C# 轉接的 dotnet 不叫 git 抓套件;閘自己跑 git 都帶 `-C` 與自己的工作樹。
  - 原問題:環境有 `GIT_DIR`、`GIT_INDEX_FILE` 時 xcodebuild 拿不到;保留:其餘環境變數(含連線用的 `GIT_SSH_COMMAND` 這類)照傳。
- G3 逾時只收一組(s1)。出處:`_kill_proc_group`、`_kill_run`、`_lint_project_run_one`。
  - 原問題:自己另開一組的子程序逾時後不在了;保留:其他呼叫端不收子孫(平行的各份測試刻意留在主程序那一組)。
- G4 寫檔順序沒有測試守著(c1)。出處:`_xcb_write`。
- G5 條數沒跟報告同一種算法(i3、g1)。出處:`_xcb_items`。保留:不同行、不同訊息照樣分開數。
- G6 名字(a2)。出處:定義、C# 兩處呼叫、Xcode 一處呼叫、測試、計劃。
- G7 文件(c2、c3、i1、i2、i4、s2、g2、g3、a1)。出處:技能文件〈編譯器告警〉那一節、help 字串、INDEX.md、07 子檔、reference.md、計劃〈範圍〉4。

c2 的處置是寫進文件的「說乾淨但其實看不到」清單,不改程式:還原工具只給巨集開頭那一行,展開檔裡的行號會隨展開內容變,拿來當位置的話每改一次預覽就全部算新增。

## 先查世界

- G1 `PRIOR-ART:` macOS 的檔案系統保留寫入時的寫法、比對時不分兩種(https://eclecticlight.co/2021/05/08/explainer-unicode-normalization-and-apfs/ );git 在 macOS 用 `core.precomposeUnicode` 把檔名收成合併的寫法。採用:對回原始檔清單的寫法,不在清單裡才寫合併的寫法。排除:一律改成合併的寫法——磁碟與 git 若存的是拆開的,反而對不上。
- G2 `PRIOR-ART:` git 官方文件寫明掛鉤執行時會設 `GIT_DIR` 這類變數,碰別的儲存庫前要先清掉,清單由 `git rev-parse --local-env-vars` 給(https://git-scm.com/docs/githooks )。採用同一份清單。排除:自己列名字、或把 `GIT_` 開頭全拿掉——前者會漏,後者會弄丟連線設定。
- G3 `PRIOR-ART:` Apache Mesos 的 killtree 先停住再列子程序、列完才殺(https://mesos.apache.org/api/latest/c++/posix_2killtree_8hpp_source.html );CMake 的 KWSys 同樣遞迴停住再殺(https://gitlab.kitware.com/sbwilson/kwsys/-/commit/2988287ac058e7df5d7d649865414f2d61384228 )。採用。界線:已經被系統收養的程序不是子孫,收不到。
- G4 到 G7:測試缺口、條數、改名與文件,不查。

## 修補自己的驗證

原始輸出與改壞測試統計在 `r1-repro.txt`。
