severity: major

我把第 1 版到第 2 版的 delta 和全份快照都讀完了。範圍 1–7、驗收條款 S1–S25、預期值表、實務隱患、回退、已裁、不做、依據來源都逐段對過,內部交叉引用(範圍 N、d1–d5、S 編號、〈已裁〉、〈驗收條款〉)目標都在。

圖譜鏡頭附的固定席,我逐條判下來都不受影響:
- `Systems/lumos-cli-lifecycle` 的合約是 re-inject 只覆蓋 sentinel 之間。本設計不碰 `merge-claude-settings.py` 的注入範圍,只引用 `HOOK_BUDGET`,不影響。
- `Systems/canary-audit` 的合約是 record 回報成功 ⟺ 落盤可讀回,以及 second 紀錄不影響閘。本設計新增的「依據狀態」是寫進載體帳,讀回後才擋,沒動這兩條,不影響。
- `Systems/design-loop` 的處置閘第五步只管設計審。本設計的新判法只套代碼審,不影響。
- `Systems/lumos-cli-read` 的 search 合約與本設計無關,不影響。
- `Issues/hook卸載殘留註冊` 與 `Systems/hook逾時預算` 是 `merge-claude-settings.py` 的事故與家。本設計不改該檔,只引用 60 秒上限,不影響。

下面的 finding 都是核對程式後發現的。

**F1 沒依據的 major 走 refuted-set 這條路,被既有的 minor 解綁核對擋死**
severity: major
blocking: 是——照 S17 第二列實作,處置閘會把這條路判不過,實作者做出來的路走不通。
- 位置:〈範圍〉3 的沒依據處理,以及 S17、預期值表 S17 第二列。
- 問題:
  1. spec 說「原報 major 沒依據、重現不到就列進 `--refuted-set`,處置閘照既有 refuted-set 判,可過」,又說「沿用代碼審minor解綁既有的核對,不改」。
  2. 但 d1 會讓沒依據的 minor 自動進 accepted_set。只要這輪有 major 席,且 accepted 非空,`_minor_release_check` 就會適用。
  3. 它的 `_mr_major_errs` 要求每條原報 major 都被「折入的 id」指到,沒人指到就判不過,訊息是「原報 major 一律只能折,要有一個折入的 id 指它」。
  4. `_mr_refs` 只收 `findings_set` 內的 id,`canary record` 對 `--finding-source` 也拒絕不在發現清單的 id。所以 refuted-set 裡的 id 無從指回報告原條。
  5. 結果:那條 major 的重現是 MISS、列進 refuted-set,同一輪卻有 d1 放行的 minor,閘就判不過。spec 宣稱「可過」的組合恰好是不能過的。
  6. 另外,gate 要靠「條目→id」對應才能知道哪條 major 沒去向,而 refuted 的 id 沒有這個對應。S17 的「兩邊都沒有就判不過」沒有可實作的偵測面,現有的只有 `_review_yield_round` 那種只比總數的核對。
- 引句:「重現不到就列進既有的 `--refuted-set`,intake 重現表同一列寫 MISS 與怎麼試的。」
- 佐證:
  - file: `scripts/lumos:41579`(`_mr_major_errs`)
  - file: `scripts/lumos:41559`(`_mr_refs`)
  - file: `scripts/lumos:41520`(`_mr_applicable`)
  - file: `scripts/lumos:21249`(`--finding-source` 的 id 必須在 F 內,不在就擋下)
  - file: `scripts/lumos:21149`(refuted 與 findings 二選一)

**F2 S7 的「處置閘把它當已放行」沒有可用的接法**
severity: major
blocking: 是——spec 沒說清 id 怎麼對到報告原條、帳怎麼寫,實作者必須自己發明,而且有一個情境照現行規則做不出來。
- 位置:〈範圍〉3「判讀結果在記帳時寫進帳」,以及 S7、「不做」第三條。
- 問題:
  1. 依據是逐條報告的屬性,處置是逐 id 的屬性,兩者的對應只靠 `--finding-source`。這個旗標只在「代碼審 major 輪且要放行」時才被要求(`_mr_applicable`)。沒有 major 席的輪沒有對應,spec 要的「每個發現 id 一個依據狀態」算不出來。
  2. 一個 id 可以指多條報告原條(值是清單),spec 沒定義聚合規則:有的條有依據、有的沒有,算有還是沒有?
  3. 處置閘第二步要求 `FO | AC == F`,而且 `accept_reasons` 的鍵集必須等於 accepted_set。「當已放行」若指自動放行,要由誰把 id 寫進 accepted_set、寫進後 `finding_sources` 在 major 輪必填,spec 都沒說;若指閘自己重新分類 id,又與第二步的檢查衝突。
  4. 現行閘規定「輪內有 blocker 席,accepted 必須為空」(寫側也擋),所以有 blocker 席的輪裡,沒依據的 minor 不能被自動放行,只能折。d1 說「不能擋推送」,但這個既有規則會逼它折入。spec 的「不做」寫「其他收斂判準不改」,沒有交代這個交集。
- 引句:「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態),處置閘與回放讀帳上記的結果,不讀當下的設定。」
- 引句:「其他收斂判準不改(每條發現都折掉或附理由放行;原報 major 只能折)」
- 佐證:
  - file: `scripts/lumos:41872`(`FO | AC != F` 的處置集合檢查)
  - file: `scripts/lumos:41874`(`set(reasons) != AC`)
  - file: `scripts/lumos:41877`(blocker 席則 accepted 必須為空)
  - file: `scripts/lumos:41520`(`finding_sources` 只在 major 輪且 accepted 非空時才適用)

**F3 「資安來源」沒有定義怎麼從新增告警閘分辨出來,且 SARIF 缺位置的結果會被閘丟掉**
severity: major
blocking: 是——S11、S15、S16、S21 與「資安缺行號照收」都靠這個分類,spec 給的宣告面分不出來。
- 位置:〈範圍〉6 第二個要點,以及 S2、S11、S15、S21。
- 問題:
  1. 資安掃描「不另開宣告」,併進 `.lumos/lint.json` 與 `.lumos/lint-project.json`。這兩個檔的格式是 `{副檔名: [命令…]}`,驗證器逐鍵嚴格驗,沒有任何「這條是資安」的欄位。claims 的 `source` 只有 `lint:<driver 名>`。
  2. spec 沒說哪些宣告的命令算資安。分不出來,「資安來源每筆都要有去向」(S21)、「資安判誤報要另一席複核」(S11)、「缺行號照收」(S2)就沒法套到單一來源。若靠 driver 名比對,那是新規則,spec 沒寫。
  3. S2 與預期值表 S2 要求「SARIF 資安命中缺行號照收、行寫 -」。但 `_lint_sarif_claims` 對檔案命令遇到沒有 `physicalLocation` 的結果,直接略過(`except KeyError/IndexError` 後只有 `locless=True` 才收,而這個參數只有整專案命令給,且只收 error 級)。缺 `region` 的結果被填成 `line=0`,不是「缺」。「讀取端只取規則代號與位置」的來源資料已經先丟了缺位置的結果,證據包讀不到。
  4. S16 要求 `lint-new` 的 `off`、`no-config` 這類狀態不印成乾淨。spec 只對「沒裝、逾時」定義了「沒檢查」,`status=off` 與 `warn` 時證據包拿到什麼(沒有結果?)沒有定義。
- 引句:「專案把命令(候選 Semgrep 基準線模式)宣告進新增告警閘既有的 `.lumos/lint-project.json` 或 `.lumos/lint.json`」
- 引句:「資安來源(密鑰、資安掃描)缺行號也照收」
- 佐證:
  - file: `scripts/lumos:45441`(lint.json 驗證器:只收 `{副檔名: 命令[]}`)
  - file: `scripts/lumos:48069`(`_lintproject_validate`)
  - file: `scripts/lumos:47718`(`_lint_sarif_claims` 的缺位置處理與 `locless` 限制)
  - file: `scripts/lumos:48676`(`_lint_new_verdict` 的 status 值域)

**F4 「第一版收已接上的八種來源」裡有幾種沒有可讀的結構化輸出,且按 S2 會被整批丟掉**
severity: major
blocking: 是——實作者沒法照 spec 把這幾種收進證據包,又沒有被告知該怎麼辦。
- 位置:〈範圍〉1 的來源清單,與 S2。
- 問題:
  1. spec 列了「新增告警閘的 SARIF 結果、風險分級的內建提示、圖譜鏡頭的合約與外部事實行、棧別提問表態、選擇點存活、Room 守衛、測試防竄改、受影響測試」,卻只替 secret-scan 補了 `--json`。
  2. `cmd_room_guard` 只回 rc,訊息印文字。
  3. 「受影響測試」是鏡頭內部組字產生的行,內容是測試方法名加測試檔(base 版樹裡出現改動檔路徑的方法),沒有行號、也沒有規則編號。
  4. 〈範圍〉1 只豁免風險分級、合約與外部事實行、棧別表態沒位置。S2 又規定「非資安來源缺檔或缺行的筆不進證據包」,所以受影響測試與 Room 守衛這類沒有行號的來源,會被整批丟掉並記成「缺行號」,清單上列了等於沒列。
  5. spec 沒說這些來源是各自加結構化輸出、改成解析既有文字,還是從這份清單拿掉。
- 引句:「選擇點存活、Room 守衛、測試防竄改、受影響測試。」
- 引句:「非資安來源缺檔或缺行的筆不進證據包並在來源狀態列記原因」
- 佐證:
  - file: `scripts/lumos:59073`(`cmd_room_guard` 沒有 JSON 輸出)
  - file: `scripts/lumos:77247`(受影響測試只是 `lines.append` 的文字,只有方法名與測試檔)

**F5 每席 token 的「現行一席一筆」宣稱與既有記帳慣例不符**
severity: minor
blocking: 否——只影響第二版決策用的統計,不影響閘。
- 位置:〈範圍〉5,與 S13。
- 問題:
  1. `_review_yield_round` 的註解寫明「同一席會先留痕一筆、再當載體一筆」,並以 (auditor, report_sha256) 去重。
  2. 若兩筆都帶 `--tokens`,按 spec「每筆帳的 tokens 就是那一席的」取中位數,同一席被算兩次。
  3. 載體筆的 `auditor` 不一定是找問題的席。spec 沒說怎麼去重或挑哪一筆。
- 引句:「現行記帳本來就一席一筆,所以每筆帳的 tokens 就是那一席的」
- 佐證:file: `scripts/lumos:20364`(`_review_yield_round` 的去重註解)

**F6 `依據:` 所在的「區塊」範圍沒定義**
severity: minor
blocking: 否——實作者要自己決定區塊邊界,不同決定都能讓系統運作,但同一份報告會得到不同判讀。
- 位置:〈範圍〉3。
- 問題:
  1. `report-normalize --items` 的序號只定位到 `severity:` 那一行(外加往上找最近的標題)。
  2. 沒有定義區塊從哪一行到哪一行。依據行在 `severity:` 之前還是之後?最後一條的區塊要不要排除結尾總結?
  3. clean 條也佔序號,而 `依據:` 對 clean 條有沒有要求,spec 沒說。
- 引句:「席報告每條發現(以 `report-normalize --items` 列的序號為準)的區塊裡寫一行 `依據:`」
- 佐證:
  - file: `scripts/lumos:20345`(`_report_items_print` 只印序號、等級、最近標題)
  - file: `scripts/lumos:20111`(序號=severity 行的出現序)

**F7 「資安沒掃到」要在推送前彙總與 doctor 都印,但資料來源只存在於證據包這一處**
severity: minor
blocking: 否——是可執行性缺口,實作者可自行補,但三個出口的資料面要自己設計。
- 位置:〈範圍〉6 第三個要點與 S16。
- 問題:
  1. 「沒裝、太舊、逾時」這個狀態是證據包某次產生時得到的,存在家目錄快取裡,而且 `lumos doctor` 沒有範圍。
  2. spec 同時規定 `secret-scan` 與新增告警閘自己的推送前判法不動,並沒有說推送前彙總與 doctor 該去哪裡讀這個狀態,也沒說快取過期後印什麼。
- 引句:「證據包、推送前彙總與 `lumos doctor` 都印」
- 佐證:file: `scripts/lumos:76643`(`_home_cache_read` 回 dict、無可跨範圍查詢的索引)

**F8 證據包的產生與落卷證仰賴編排者手動,與〈舊否決比對〉的原則相衝;沒有證據包的輪次行為未定**
severity: minor
blocking: 否——是規格內部張力,實作者可能做出需要人手跑的版本,但不會壞系統。
- 位置:〈範圍〉1、2,與〈舊否決比對〉第三條、S8。
- 問題:
  1. 〈舊否決比對〉說「規矩要求編排者手算再貼實帳沒人做到,所以證據包要由派工那一刻的掛鉤自動附,不靠編排者手跑」。
  2. 但產生時機是「沿用派審前『暖鏡頭』那一步」,rN-evidence.json 是「編排者把同一份存進卷證」,缺證據包時只是印補跑指令。
  3. 那一輪一份證據包都沒有產生、載體也沒記路徑時,S8 只處理「記了路徑但檔案不見」,沒有說這種輪次依據判讀怎麼走。若按 `E` 一律當「不在 rN-evidence.json」,真問題會被降級。
  4. 另,新增的帳欄位(evidence 路徑與 sha、依據狀態、誤報紀錄)按 `_GOV_FIELD_TYPES` 檔頭註解要一併補進型別表,spec 沒提。
- 引句:「派工當下編排者把同一份存進那一輪卷證 `rN-evidence.json`」
- 佐證:file: `scripts/lumos:19656`(`_GOV_FIELD_TYPES` 的「新增欄位時一起補進來」註解)

已查、spec 說對的部分(不構成 finding):
- `_home_cache_read`/`_home_cache_write` 的目錄可信檢查、原子寫入都在,`_home_cache_evict` 也支援依 mtime 刪舊檔。`_home_cache_read` 的有效期是呼叫時給的參數而不是存在檔裡,「含沒檢查只有 20 分鐘」要靠讀出來的欄位自己判,可做,不算缺口。
- `HOOK_BUDGET["dispatch-lens-hook.py"]=60`、`_BUDGET_RATIO=0.7`,內層 42 秒的算術成立。
- `_REPLAY_ENGINE_REV` 改版後,`g.get("engine_rev") != _REPLAY_ENGINE_REV` 走「golden 過期、重算跳過、完整性檢查照上」的路徑,spec 描述的行為正確。
- `canary record --tokens` 存在。
- secret-scan(`csharp-sec-b`)的 `_ss_report` 只讀 RuleID、File、StartLine、EndLine、Commit 五欄,並帶 `--redact`,與 spec 敘述一致。那條分支目前沒有 `--json`,spec 也已明講要新增。

總結:最嚴重等級 major,blocking 共 4 條
