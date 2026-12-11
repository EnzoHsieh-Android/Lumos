# code-部署後驗收 r1 收貨紀錄

## r1 收貨(2026-12-11)

審的是功能提交 69c49875494153a0e92c86dad5786d98c132bab4 對主線 f8849f0e02a94351120c28f31b0db617cef6e7e0 的差異(凍結檔 r1-snapshot.patch,8641 行,sha256 2021965f2387f348ce5c28b57bfefcc3557051e947d4c16b85bd860d07095f4d)。超過 1800 行,所以拆成四包分給各席;資安席看整份。

七席(正確性、邊界、資源、合約圖譜、通才、架構對齊、資安,都是 sonnet)全數交回後才一次存檔,內容從逐字稿取,編排者沒改任何一席的字。

- report-normalize:七份都不用搬。
- quote-check:七席引句全數錨定在 r1-snapshot.patch。
- refcheck:七席引的檔與行都對得上。
- seat-check:只觀測,沒有擋。
- git reflog 與 git status:只有編排者自己的提交,席位沒動工作樹。

編號照各席報告:資安 S1–S3、通才 T1–T6、邊界 E1–E7、正確性 C1–C5、合約圖譜 G1–G8、資源 R1–R4、架構對齊 A1–A6,共 39 條(blocker 1、major 10、minor 28)。資安席 S1 是 blocker,所以這一輪 39 條全部折入,沒有放行。

派工當下七席同時派,派工鏡頭逾時,多席回報沒有拿到固定席筆記。編排者補對:

| 筆記 | 做法 | 結果 |
|---|---|---|
| Systems/hook逾時預算 | `lumos contracts` | 沒有登記合約;它描述的「裡層時限取外層的一個比例」這次修補照做(擋下後記帳的逾時改用共用的那支算),`-k t_hook_inner_timeout` 47 項過 |
| Systems/hook信任邊界 | `lumos contracts` | 沒有登記合約;「鉤子不執行被打開資料夾裡的碼、解析函式以外不查執行檔位置」的守衛 `-k t_hooks_never` 59 項過 |
| Systems/lumos-cli-read | `lumos contracts` | 一條合約(搜尋預設排除已作廢節點),這次沒碰搜尋 |
| 其餘固定席(守衛面那幾篇計劃與系統筆記) | 看牽連原因 | 都是因為共用主程式與測試總檔被列入,這次改動沒碰它們管的函式 |

## 先查世界

PRIOR-ART:清單裡的名字變成 kubectl 旗標(S1)——查 CWE-88 參數注入與 SEI CERT 的對應條目:用陣列傳參數擋得住殼層注入、擋不住旗標注入,做法是拒絕 `-` 開頭的值並照格式驗;Kubernetes 物件名是 RFC 1123 子網域。採用:名字照 RFC 1123 驗、叢集代號照一份保守的字元表驗,組指令改「類型/名字」。不採「只加 `--` 分隔」:kubectl 的 get 在 `--` 之後的行為沒有文件保證。https://cwe.mitre.org/data/definitions/88.html https://kubernetes.io/docs/concepts/overview/working-with-objects/names/
PRIOR-ART:指令辨識漏記(E1、T1、E5)——查 AI 代理的殼層指令守衛怎麼做:雲端安全聯盟的研究筆記與同類工具的說明都指出,從字面判讀殼層指令不可靠,變數展開、eval、巢狀殼層最常被繞過,通行做法是遇到就不放行、交給人判。採用:執行檔不是字面的、殼層吃標準輸入的、同一次呼叫換過叢集的,一律記未定。排除:展開變數去追實際執行檔(文件明寫會漏)。https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/07/CSA_research_note_guardfall-ai-coding-agent-shell-injection_20260711-csa-styled.pdf https://dev.to/oldeucryptoboi/how-bash-command-safety-analysis-works-in-ai-systems-2nn2
方向:對 — 這一組跟設計審連三輪的「指令辨識靠列舉」是同一個根因,設計審已換成「認不出就記未定」;這一輪的漏洞是那個形狀只做到「一段之內」,沒做到「整條指令」,補的是同一個形狀的涵蓋面,不是再加列舉。兩個來源同上。
PRIOR-ART:讀到一半斷線(C1)——查 Python 文件與問題追蹤:`http.client.IncompleteRead` 與 `BadStatusLine` 繼承 `HTTPException`,不是 `OSError`,`urllib` 不會包成 `URLError`。採用:一併接住歸到驗不了。https://docs.python.org/3/library/http.client.html
PRIOR-ART:逾時留孤兒程序(R1)——查 Python subprocess 文件:逾時只殺直接子程序,要收孫程序得另開程序群組再對整個群組送訊號。採用。https://docs.python.org/3/library/subprocess.html
PRIOR-ART:測試缺口(G1–G5、G7、G8、C3、C5)——沒有另外查:做法是既有的「每道檢查各改壞一次、測試要各自紅」,這一輪照做。

## 機械重現

做法:新寫的測試對「修補前的程式」(功能提交那一版的主程式與鉤子)跑一次,紅了就是重現;屬於「程式沒錯、沒有測試守」的發現,改成把那道檢查改壞、看新測試會不會紅。

| 發現 | 命令/做法 | 結果 |
|---|---|---|
| S1 C1 C2 | `-k t_deploy_verify_untrusted_names`、`-k t_deploy_verify_mgmt_broken_response` 對修補前程式 | HIT:前者 17 個檢查點紅 16 個,後者 3 個全紅 |
| C4 T3 | `-k t_deploy_verify_drift_names_and_receipt_workloads` 對修補前程式 | HIT:4 個全紅 |
| E1 E5 | `-k t_deploy_hook_indirect_exe_is_unknown` 對修補前程式 | HIT:18 個紅 15 個 |
| T1 T2 | `-k t_deploy_hook_retarget_and_same_target` 對修補前程式 | HIT:16 個紅 10 個 |
| E2 E3 E4 T4 S2 R3 | `-k t_deploy_hook_manifest_edges` 對修補前程式 | HIT:紅(第三個檢查點起例外中止) |
| R1 | `-k t_deploy_hook_kustomize_timeout_kills_children` 對修補前程式 | HIT:紅,子程序還活著 |
| R4 E6 E7 T5 | `-k t_deploy_stop_reads_tail_and_receipts_by_repo` 對修補前程式 | HIT:4 個全紅 |
| R2 | `-k t_deploy_verify_port_forward_lifecycle` 對修補前程式 | HIT:關終端那一項紅 |
| G1 C3 G2 G3 G5 G8 C5 | 把主程式對應的那道檢查改壞(合併順序、單邊倒退、最少副本、總時限、擁有者編號)跑 `-k t_deploy_verify_result_priority_and_edges` | HIT:每一處改壞都紅 |
| G4 | 把放棄理由下限改成 3 與 5 跑 `-k t_deploy_verify_waive_note_boundary` | HIT:兩處都紅 |
| G7 | 把原始指令保留長度改成 2000 跑 `-k t_deploy_hook_manifest_edges` | HIT:紅 |
| S3 | 讀主程式:結果原因與 kubectl 錯誤第一行原樣印出 | HIT:修補後過 `_kill_esc` 並截長 |
| G6 | 對照預期值表 S28 與 `t_deploy_stop_release_tells_user` | HIT:測試斷言 5 筆、表寫 2 筆 |
| A1 A2 A3 A5 A6 | 讀程式對照既有做法(`HELP_WHEN`、`_inner_budget`、檔頭、共用模組、stderr) | HIT:五條都如席位所述 |
| A4 | 搜其他鉤子有沒有用過 systemMessage | HIT:沒有,這支是第一個 |
| T6 | 讀主程式與那道差異指令守衛的說明 | HIT:寫法如席位所述;守衛明訂字典鍵是排除項 |

refuted:無。

## 改壞統計

這一輪新增與改動的檢查,在複本上逐處改壞、每處跑對應的測試:

- 第一批 62 處(主程式 28、鉤子 34):57 處紅、5 處沒紅。
- 5 處沒紅的處理:一處是改壞寫錯(收據名額那處,改成原本的錯法後會紅);三處補了測試(讀到一半斷線的另兩種樣子、殼層參數的兩個條件、叢集代號不合規則);補殼層參數那條時抓到一條真漏洞(執行檔放變數再包進 `bash -c` 完全沒記),一併修掉。
- 第二批 12 處(含上面 5 處與後來新增的檢查):11 處紅、1 處因同一行出現兩次沒套用,那道檢查由同批另一處(總時限改成極大)守住。
- 複本與結果在編排者的臨時目錄,收尾時刪。

## 分組與去向

| 組(根因) | 條目 | 去向 |
|---|---|---|
| 外來的名字沒驗就拿去組指令或寫進給代理看的訊息 | S1 S2 S3 | 折:清單、指令列、叢集回報的 HPA 名一律照命名規則驗,組指令改「類型/名字」;鉤子不合規則的名字不寫進待驗收;印出的原因過消毒並截長 |
| 指令辨識只做到一段之內 | E1 E5 T1 | 折:執行檔非字面、殼層吃標準輸入、殼層參數帶變數、同一次呼叫換過叢集 → 未定;`if`、`while`、`until` 當前綴;只印字或找字的指令不記;唯讀子指令不記 |
| 記錄的粒度不夠 | T2 T3 T4 | 折:同目標有新的 Deployment 名再記一筆;收據記下實際驗到的名字、收工時要涵蓋;叢集級資源不補預設 namespace |
| 設定檔讀法的邊界 | E2 E3 E4 R3 | 折:換行正規化、`-f` 黏寫、非一般檔不讀、資料夾數上限與時間預算 |
| 錯誤分類:該是驗不了的變成沒在工作或當掉 | C1 C2 E7 | 折:讀到一半斷線、回應過大、巢狀過深歸到驗不了;收據欄位型別不對當它不存在 |
| 資源收尾與讀檔範圍 | R1 R2 R4 E6 | 折:逾時殺整個程序群組;關終端的訊號照終止訊號處理(被強制殺掉收不到訊號,屬先天限制,計劃〈實務隱患〉已寫);待驗收讀檔尾;收據從最新往回讀、別的專案不佔名額 |
| 給人看的訊息 | T5 C4 A6 | 折:超過 5 筆寫明總筆數並教整組放棄;漂移名字帶點也完整;格式錯印到 stderr |
| 跟既有做法不一致 | A1 A2 A3 A5 | 折:登記到 `HELP_WHEN`、用共用的時限算法、檔頭改寫、直接回共用模組 |
| 寫法的理由沒交代 | A4 T6 | 折(文件):系統筆記補上「第四種鉤子輸出」與「子指令名放字典鍵」的理由與綁定測試 |
| 測試沒守住 | G1 G2 G3 G4 G5 G7 G8 C3 C5 | 折:各補案例,逐處改壞確認會紅 |
| 預期值表跟測試不符 | G6 | 折:表改成 A、C 是 2 筆,B 是 5 筆 |
