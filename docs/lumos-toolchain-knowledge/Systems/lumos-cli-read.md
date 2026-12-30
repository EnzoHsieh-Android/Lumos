---
type: system
status: done
created: 2026-06-26
updated: 2026-12-30
self_audit: claude-fable/2026-08-24
about_code_stamp: claude/2026-08-30/d8883b1b5f71
tags:
  - type/system
  - status/done
  - scope/retrieval
summary: |-
  WHY:`lumos security list` 用讀取家族的第二種模式 load_vault_safe(放在 load_vault 旁;load_vault 本身不動):從圖譜根(根本身也不跟捷徑)的目錄代號逐層 O_DIRECTORY|O_NOFOLLOW 開、檔案走 _regular_own_fd(新增可選 dir_fd,預設行為不變),有界讀進記憶體(單檔 2MiB、總量 64MiB、10000 檔、列舉總項目 50000,先判容量再解碼),讀前讀後 fstat 對列舉時的屬性、讀完重列舉一次,再交 Env.from_texts 重用既有筆記與合約解析 [出處:2026-10-18 [[Projects/資安護欄唯讀盤點_計劃]] 設計審 r1 C3、I2、R2、C4;2026-10-19 代碼審 r1 架構對齊席、該計劃 d2] [因:read_text 會跟隨捷徑讀到圖譜外、整檔配置沒有上限;一般 Env 沒有內容快照,env_text 會再開一次檔;另起獨立一套會讓圖譜讀取有兩套分歧規則] [不選:先檢查不是捷徑再 read_text(檢查到使用之間可被置換);第二次全文雜湊(資源席選了較小的屬性比對);改 load_vault 本身(全部指令都受影響)] [test:t_seclist_s03_read_boundary]
  WHY:security list 的 tags 原文(tags: 那行到下一個頂格鍵)寫了 flag/security-relevant 卻沒解析成標籤時列 tag_format_unrecognized,那篇照算未登記 [出處:2026-10-20 代碼審 r3 資安席] [因:frontmatter 讀法只認縮排清單,行內清單、頂格清單、行尾註解寫的標籤會讓那篇從未登記清單靜默消失;lint 與 doctor 都不唸] [test:t_seclist_r3_tag_formats]
  WHY:security list 的錯誤清單另有全庫 2000 筆上限,每篇的彙總也算進額度、用完併成一筆 node=null 的全庫彙總 [出處:2026-10-20 代碼審 r3 通才席] [因:只有每篇上限時,6000 篇各 60 筆壞資料照樣輸出 90MB] [test:t_seclist_r3_global_error_cap]
  WHY:重複 ID 與同一來源被兩個 ID 登記的控制項 registration_valid=false、不算入口映射,另列 invalid_registration_control_ids [出處:2026-10-20 代碼審 r3 外家 Codex] [因:兩篇各一條同 ID 的合法控制項時入口原本算已映射] [test:t_seclist_r3_duplicate_not_mapped]
  WHY:--vault 先 abspath 正規化,檢查、開檔與報告都用這條;原始字串照字面逐段走,遇到 .. 而前一段是捷徑就擋 [出處:2026-10-20 代碼審 r3 資安、邊界、通才席] [因:abspath 把 link/.. 字面消掉、作業系統卻先跟 link 再往上,檢查與開檔落在不同地方] [test:t_seclist_r3_vault_dotdot]
  WHY:_secinv_show 先快篩:字串 isprintable() 而且不含預設可忽略全表與像空白的字(兩張既有表組成的正則)就原樣回傳,命中才逐字 _kill_esc;結果對全部碼位逐一比對相同 [出處:2026-10-20 代碼審 r3 資源席] [因:hidden=True 逐字判定讓文字模式慢一倍] [test:t_seclist_r3_show_fast_path]
  WHY:security list 印到 stdout 或 stderr、來自檔名或登記內容的字串一律經 _secinv_show(hidden=True、每欄最多 2000 字),選圖譜失敗的 stderr 也一樣;文字模式的覆蓋區:cells、cell_errors、applicability_pending_cells 三個鍵交給格子區印(預設只印各狀態格子數與 open 格,--all 才逐格),其餘鍵逐一照 JSON 的鍵名印 [出處:2026-10-20 代碼審 r2 資安、邊界、架構對齊、正確性、通才席與外家 Codex] [因:選圖譜失敗原樣印路徑,目錄名可藏 ESC 與換行偽造的系統指示;新欄位只接到 JSON、文字漏列] [test:t_seclist_r2_output_escape]
  WHY:security list 選圖譜時從 repo 根(照字面往上找 .git)到圖譜之間每一層都用共用的 _repo_path_unsafe 判捷徑,自動找與 --vault 共用 [出處:2026-10-20 代碼審 r2 資安席、外家 Codex] [因:docs 這層是捷徑時會讀到 repo 外並印出別的專案的合約;圖譜根的 O_NOFOLLOW 只擋最後一段] [test:t_seclist_r2_docs_symlink]
  WHY:security list 的錯誤清單每篇最多逐筆 50 筆,多的併成一筆 errors_truncated(references_valid 改數「試著記過」的筆數,不看清單長度;被併掉的讀取類錯誤照樣讓 read_complete=false);決策表、路徑小寫索引、合約宣稱計數在一次盤點裡各建一次;inventory 查重用 set [出處:2026-10-20 代碼審 r2 資源、正確性席] [因:8MB 的空物件產出 279 萬筆錯誤、峰值 5GB;3000 決策×3000 控制項 46 秒;5.5 萬 asset 17 秒] [test:t_seclist_r2_error_cap]
  WHY:有界讀取的迴圈只有 _read_fd_capped 一份,跑滿回顧一族的 _retro_read_bytes 與 security list 的 _vault_safe_read_rel 共用;security list 用 dirfd 版逐層開檔是 _trusted_private_dir 那條「dirfd 版邊際價值低」決定的已知例外 [出處:2026-10-20 代碼審 r2 架構對齊席;[[Projects/資安護欄唯讀盤點_計劃]] d4] [因:讀的是不可信消費專案、輸出給 AI 當證據,先檢查再讀擋不住置換] [test:t_seclist_g8_read_request_bound]
  WHY:security list 的證據引用指到非 Verification 節點算引用錯誤(references_valid=false、不消除入口缺口) [出處:2026-10-20 代碼審 r2 外家 Codex] [因:原本只記提示,入口照算已映射] [test:t_seclist_r2_nonverif_evidence]
  WHY:security list 的中間目錄在列舉後或列舉中被換成捷徑都不跟(開檔與下探子目錄都帶 O_NOFOLLOW),JSON 與目錄巢狀過深記錯誤退出 2;選圖譜的候選規則用 _vault_in(all_candidates=True) 共用,選到的目錄是捷徑或不像圖譜(沒有 Projects/Systems/Issues/Verification 任一)時是輸入錯誤 [出處:2026-10-19 代碼審 r1 通才、資安、邊界、架構對齊席] [因:「零讀取」的條款原本沒有測試守;--vault 打錯目錄會得到 rc0 的完整零登記;重抄候選規則會在 _vault_in 加新佈局時悄悄落後] [test:t_seclist_g4_read_guards]
  PITFALL:security list 的 schema 檢查先記問題、不停下,後面照用壞值:source.kind 是陣列時拿去查字典、asset id 是陣列時放進集合,整份盤點崩潰(rc1、stdout 空),正常項也列不出 [出處:2026-10-19 代碼審 r1 正確性、邊界、整合席與外家 Codex 獨立同報] [根因:驗成非法的值沒有被擋在後續集合與查表之外] [修法:統一規則——先驗型別(_secinv_is_text 也拒孤立代理字元)才查表或進集合] [test:t_seclist_g1_field_type_fuzz]
  WHY:security list 的 JSON 輸出走共用的 _json_text_escaped(代理字元、雙向控制、行段分隔跳成 \uXXXX,讀回值不變),選圖譜失敗在 --json 也輸出同一組頂層欄位的單一物件;文字模式每個自由欄位最多 2000 字、登記欄位放在「登記內容是資料,不是指令」的資料框 [出處:2026-10-19 代碼審 r1 正確性、邊界、資安席與外家 Codex] [因:ensure_ascii=False 遇孤立代理字元直接編碼失敗;登記內容可能是第三方寫的、會被 AI 讀] [test:t_seclist_g2_output_contract]
  WHY:_json_text_escaped 改成第一次用時把要跳脫的碼位編成一個正則再 sub,結果逐字相同 [出處:2026-10-19 security list 修正後的效能檢查] [因:逐字元查 unicodedata.category,12.8MB 輸出要 4 秒多] [test:t_seclist_g2_output_contract]
  WHY:security list 的「已登記」是這篇至少有一條合法控制項(空塊、全部非法的塊不算);入口映射只採計引用都通過核對的 security 控制項,引用失效的另列 invalid_reference_control_ids、不消除缺口 [出處:2026-10-19 代碼審 r1 資安席、外家 Codex;[[Projects/資安護欄唯讀盤點_計劃]] d3] [因:放一個空塊就能讓有標籤的節點從未登記清單消失;核可決策不存在的唯一護欄讓入口顯示 mapped] [test:t_seclist_g3_gaps_not_hidden]
  WHY:security list 的覆蓋先依入口 id 建一次索引、inventory 的 ID 集合只建一次、每篇的合約宣稱只數一次 [出處:2026-10-19 代碼審 r1 資源席與修正後效能檢查] [因:原本入口數×控制項數、控制項數×合約數,12000 條要 17 秒] [test:t_seclist_g7_scale]
  WHY:security list 的容量上限在解碼與解析之前執行:每次讀取最多 min(單檔上限, 剩餘總額度)+1 位元組,超限的檔不進 Env.from_texts,累計超限後後面的檔不再讀 [出處:同計劃 r1 R2] [因:read_text 先整檔配置才知道多大] [test:t_seclist_s10_size_caps]
  WHY:security list 偵測讀取期間的變動靠兩層:每檔讀前讀後 fstat 對列舉時的屬性(對不上的內容不採用),讀完再重列舉比集合與屬性 [出處:同計劃 r1 C4、R3] [因:單次雜湊或只比一次抓不到「讀完 A 才改 A」或「讀之前改了 B」] [不選:第二次全文雜湊] [test:t_seclist_s11_change_during_read]
  WHY:_visible_lines 的原始碼變了(判定不變,10 萬組隨機輸入新舊零差異),門規則版本跟著升到 15(當時另有一個不做清單的版本號,2026-12-22 隨那條規則移除),釘值測試的依賴清單加進 _fence_regions(判定實際在那支,只釘 _visible_lines 以後改圍欄邏輯會漏抓) [出處:2026-10-20 security list 推送前全套,釘值測試紅] [因:釘值測試釘的是依賴函式原始碼的雜湊,抽函式就會變] [test:t_door_scan_logic_version_pin]
  WHY:圍欄區段判定抽成 _fence_regions,_visible_lines 改呼叫它、照舊在嚴格讀不完時退回寬鬆;security list 的專用登記只吃嚴格結果,而且只對原文含 lumos-security-v1 字面的篇章報未閉合 [出處:同計劃 r1 A1、S1] [因:另寫一份 toggle 或正則就是第二套邊界判定;一律擋未閉合會讓沒有登記的舊筆記變成安全登記錯誤] [test:t_seclist_s12_fence_refactor]
  WHY:security list 的 evidence_check 只有 missing/stale/incomplete/declared_only 四種、security_verdict 固定 not_assessed、沒有總分,退出 0 只代表完整讀完並產出盤點 [出處:[[Projects/消費專案產品安全Brief與證據驗收_計劃]] d5、d6] [因:盤點不重跑測試、不核對報告內容;rc0 或全綠被當成放行就是製造假安全] [test:t_seclist_s04_never_verified]
  WHY:security list 讀取、schema 或引用有任何錯誤就退出 2 且 read_complete/registration_complete 照實列,JSON 仍是單一可解析物件;合法但含未驗的完整盤點退出 0 [出處:同計劃〈CLI契約〉] [因:讀一半回傳「完整零條目」等於把未知報成乾淨] [test:t_seclist_s08_incomplete_read_exit]
  PITFALL:Env.from_texts 用 nfc(路徑) 當字典鍵,兩個 Unicode 等價的原始路徑進去只剩一篇、另一篇靜默消失;security list 進 Env 前先分組,碰撞的兩篇都不採用、列 normalized_path_collision 並退出 2 [出處:2026-10-18 設計審 r1 C1、E1 實跑 2 篇變 1 篇] [根因:from_texts 的字典覆寫] [test:t_seclist_s09_nfc_collision] [同族:提交樹、考試樹等其他 Env.from_texts 入口]
  REVISIT:2026-11-18 核對提交樹、考試樹等其他 Env.from_texts 入口要不要也在進 Env 前查 NFC 路徑碰撞
  WHY:doctor 3/4 判「驗收紀錄驗了誰」改用共用的 _verification_system_targets:紀錄寫了 system_refs 就只看它,每項照具名欄位索引的單項規則(_typed_link_target,build_typed_index 也改用它、行為不變)判,寫壞的任何形狀另起標題算 issue(畫面封頂 20、問題數照實算),功能那側多掛的只提醒;1/4 孤兒推薦對有宣告的只推它列的、全寫壞時叫人先修;1/4、3/4、E1、sync 的失效與作廢判斷改用 _verification_status 不分大小寫 [出處:2026-10-03 [[Projects/驗收紀錄寫明驗了哪些功能_計劃]]] [因:正文指路連結被當成驗過而擋推送;宣告寫壞若默默當成沒驗等於關掉檢查(設計審 r1 三席);自訂單項規則會變第二套(設計審 r2)] [test:t_doctor_check3_system_refs_authoritative] [test:t_doctor_check3_system_refs_bad_entry] [test:t_typed_link_target_unchanged] [test:t_verification_status_case_insensitive]
  PITFALL:doctor S20 的散文撤除候選原本只看條款下一層有沒有「撤除」兩字,「代使用者裁定:改寫:…舊守衛撤除」這種改寫說明被誤列(rtb 3 條);改成先把「裁定…:改寫/改為/改成/保留/維持…」那幾段挖掉、剩下的照舊判(代碼審 r2 抓到 r1 那版「有裁定就只看冒號後」會漏掉「裁定撤除這條,理由:…」這種真撤除,而這份候選是散文撤除唯一的網;「不保留」不算保留;r3 再抓到前綴放寬到「裁定到冒號之間任意字」會把「裁定撤除這條,理由:改寫後…」整段挖掉,同類第三次,換形狀成★只認緊貼的裁定前綴★:裁定直接接冒號、或中間只夾一個括號)——「只看裁定後第一個詞」那種修法會漏掉「裁定:這條撤除了」,實測後沒採 [出處:2026-10-03 rtb 清理循環第 2 輪回傳,[[Projects/漂移防治路線圖_計劃]]] [根因:撤除判斷只做字面比對,沒分清條款本身被撤還是說明裡提到別的東西被撤] [test:t_doctor_s20_prose_retire_by_verdict_verb]
  WHY:doctor 接在 S19 後多一段 S20:全庫每一篇照筆記測試綁定那五項判(指不到、作廢掛活測試、佔位字或空的、`[test-gone:]` 不對;判存在只做第①道),另列計劃條款仍掛 `[test:]` 而下一層寫了撤除的候選;不計入問題數、不寫治理帳,抽取與名稱切分跟 note-shape 同一套(_ns_test_ref_lines、_test_names_of) [出處:2026-10-03 [[Projects/筆記測試綁定要存在_計劃]]〈做法〉10] [因:推送只擋碰到的筆記,沒碰到的舊帳要有地方看得到] [test:t_doctor_note_test_refs]
  WHY:[2026-10-07 [[Projects/撤除候選也看manual條款_計劃]]]S20 散文撤除候選也看掛 `[manual:]` 的條款(整篇沒有 `[test:]` 也看;`[manual:已撤除,…]`、已標作廢的不列);`[manual:]` 不是 slot 欄位,_ns_test_ref_lines 列不到,另由 _ns_tr_manual_clauses 直接取 clause_bindings 判成「靠人驗」的條款(同行有 `[test:]` 以 `[test:]` 為準、`[manual:]` 太短算未標,都照它;同編號定義兩次的條款不列——解析器已判成重複、要人先修;跟 `[test:]` 那條路看同一批行:只看正文、同行那條路認得測試名就讓它列;doctor 每篇只解析一次,兩條路共用 _ns_clause_rows) [出處:rtb 第三輪回傳與盤點 C5,Phase 13 七條子行寫撤除、主行掛 `[manual:]` 被漏掉] [因:S20 一開頭只挑整篇有 `[test:]` 的筆記,候選條件又要求條款綁了測試名] [不選:另開一段專管 `[manual:]`(同一件事分兩段列)] [test:t_doctor_s20_prose_retire_manual]
  WHY:[2026-10-07 [[Projects/指向別篇的回頭條件懸空_計劃]]]doctor 接在 S20 後多一段 S21:句子指向別篇的某條回頭條件(「`[[X]]` 的 REVISIT 日期」日期在前在後都認、「回頭條件見/在/寫在/記在/放在 `[[X]]`」),那篇沒有那天的回頭條件行(已結案、條件式 [by:] 都算有)或一條都沒有就列;連結到 REVISIT 之後 30 字內有待辦指示詞(改寫、改成、拿掉…)不列、連結包在行內程式碼裡不列、目標不存在不列;不計入問題數、不寫治理帳,判斷在 _doctor_revisit_ref_lines;讀回頭條件行跟 E5、set 結案列出共用 _revisit_all_lines(含已結案、帶旗標,_revisit_lines 是濾掉已結案的那一層),解析連結先過 link_target、待辦詞範圍扣掉連結本身;「同一句」用檔案前段唯一一份句尾定義 _SENT_END_RE(漂移檢查切小句的 _DRIFT_M1_CUT_RE 也引用它),比對、待辦詞範圍、找日期三處共用 [出處:rtb 第三輪回傳提案 A3;2026-10-07 量測工具鏈 23 句引用 1 句真懸空、rtb 4 句 0 句] [因:回頭條件被刪或改日期時,別篇引用它的句子沒人知道要跟著改] [不選:看整句排除待辦詞(真懸空那句後半有「規則改成軟提醒」);只看逗號切出的那段(「各有一條…,兩條都改寫成」的指示在逗號後)] [test:t_doctor_s21_revisit_ref_dated]
  WHY:doctor 多一段 S16 列出有效 RULE 的 [until:] 過期、半年沒確認、沒寫 [confirmed:],舊行也列、不計入問題數;過期判斷與 lint 的生命週期提醒共用 _rule_stale_keys,治理帳一篇記一筆 check-s16(判斷在 _doctor_stale_rules,測得到去重) [出處:2026-10-01 [[Projects/筆記標籤_過時判定與按需載入_計劃]] [S6]] [因:到期是時間的函數,只看新寫行的提醒送不到沒人碰的舊 RULE] [test:t_doctor_lists_stale_rules]
  WHY:doctor 接在 S16 後面多三段筆記格子的過期提醒,都不計入問題數、不寫治理帳:S16 到 S19 讀摘要條目共用 _note_summary_entries(續行接回、單行寫法的 summary 照判;S16 原本逐實體行判);S17 標了作廢的行,接手欄位指到的節點或決策不在、或也作廢了(只看一跳,決策引用用 _dref_norm 解析、判翻案照 E3);S18 RULE 的度量式撤除條件成立(先用提交時同一支 _slot_retire_err 重驗寫法,寫不合列成提醒;治理帳檔尾只讀一遍,跟帳增速那段共用 _gov_tail_bytes 與逐筆版 _drift_jsonl_iter;暖機、[since:] 不滿 N 週、閘目前 off 不判;整段包住,算不出來只講一句);S19 FACT/FLOW/DEP 的 [confirmed:] 超過 [recheck:] 或來源預設。S17、S18 在 --ci 不跑(要讀本機帳、只在完整 doctor),S19 照跑、條數照軟段既有上限;印出前清控制字元。這幾段 doctor 提醒讀 .lumos/config.json 統一走 _doctor_cfg_bytes(捷徑不跟;度量段的 lint-new 開關也用它讀好的那份,_lint_new_config 加 from_snapshot) [出處:2026-10-02 [[Projects/筆記格子寫法與過期檢查_計劃]] 第 3 步 [S13]] [因:時間到期是時間的函數,只看新寫行的擋送不到沒人碰的舊行;這三種只提醒,記帳會變成每次重唸同一批的週報噪音] [test:t_slots_doctor_reminders] [test:t_slots_doctor_reminders_edges] [test:t_slots_doctor_reminders_r2]
  WHY:lint 對新文法的摘要行照筆記格子那張表唸,舊寫法的行照舊判準;RULE 六個鍵在新文法的行走 slot_parse,不留第二套切欄位規則 [出處:2026-10-01 [[Projects/筆記格子寫法與過期檢查_計劃]] 第 0 步] [因:範本換成新寫法後只用舊判準會把合格的新寫法唸成錯,全部換新表又會對幾百行舊帳噴警告] [test:t_slots_single_table]
  WHY:[2026-09-30 [[Projects/存量漂移改法_計劃]] 代碼審 r3、r4]find 把 ./ 開頭當明確路徑:剝掉 ./ 後只認那一篇,找不到就回找不到、不退回用檔名猜——drift 的提示對 - 開頭的節點印成 ./-x(不然被當成選項),退回猜會讓 lumos set ./z 改到 A/z 那一篇 [test:t_drift_fix_review_r4_edges]
  RULE:[since:2026-09-25][confirmed:2026-09-25][retire:note_lint.gate 在所有消費專案都打開且連續 8 週零擋下 → 改回只在 CI 跑;或擋下的一半以上事後是誤擋 → 預設改回只提醒]★筆記欄位新規則擋不擋看專案開關 note_lint.gate★(on/warn/off,沒設=warn;設定檔壞掉、捷徑檔、note_lint 不是物件=當沒設並警告;值看不懂=當 on)——新規則:四類筆記 status 必填(空白也算沒填)、日期年-月-日且是真日期(含決策 decided/ended)、決策 valid 有寫只能 true/false(不分大小寫、沒寫不算錯)、about_code 每項要是磁碟上的檔且不在圖譜資料夾、type project 的「_計劃」在 created ≥ 2026-09-12 時要有 lands_in 且每項是 Systems/<名> 純字串(不要求已存在)、計劃開頭欄位 pending_questions 讀得懂且必附齊(2026-10-12 加,[[Projects/待決問題改存開頭欄位_計劃]])。★開關只管新規則;lint 原有錯誤規則照舊擋提交★。判定抽成 `_lint_collect`(原有)與 `_lint_new_rules`(新增),`lumos lint` 與健檢 L 段都呼叫它們。單源 [[Projects/筆記欄位關卡補齊_計劃]] [test:t_note_lint_gate_default_warns] [test:t_note_lint_gate_does_not_relax_existing_rules] [test:t_lint_status_required]
  PITFALL:[2026-09-25 代碼審 r1 正確性席、邊界席、外家兩席]三個坑:①★開關要從跟每支檔有家同一個 repo 根讀(_vault_repo_root,往上找 .git)★——初版用另一支找根,圖譜就在 repo 根、巢狀專案、monorepo 深層三種擺法都讀錯、開關一律當 warn;②★健檢改成整個圖譜跑 lint 之後,一篇 type 寫成清單的筆記會讓整個健檢丟例外★——lint 補防呆、L 段逐篇包住,順手修了總索引那段拿 type 查集合的同一個舊坑;③★日期寫成空字串會繞過日期規則與既有建立日切點★,寫了卻空一律報錯——頂層日期與決策 decided/ended 共用 `_note_date_problem` 一支判斷(代碼審 r2 五席:初修只補了頂層三個,同構的決策日期沒跟上)。設定檔整份不是物件也要警告。重現:`type:` 寫成兩行清單跑 lumos doctor [test:t_note_lint_gate_repo_root_layouts] [test:t_doctor_note_lint_survives_malformed_note] [test:t_lint_empty_date_is_error] [test:t_note_lint_config_not_object_warns]
  KEY:[2026-09-25 筆記欄位關卡補齊]★健檢 L 段擴充:每篇跑 lint 錯誤等級規則(原有+新增),整個擴充部分照開關★——原有規則以前只在提交前對改到的那篇查,--no-verify 一次就推得上去;第一次改成整個圖譜跑,所以原有規則在推送前也照開關,消費專案更新當下不會被舊筆記硬擋(設計審 r3 外家席)。不讀碰到清單(預告合約那段的 --touched-from 擋法不受影響)。本 repo 開關 on,558 篇零違規,健檢多花約 0.1 秒 [test:t_doctor_note_lint_gate_on_blocks] [test:t_doctor_note_lint_ignores_touched_list] [test:t_repo_graph_passes_note_lint]
  RULE:[since:2026-09-21][confirmed:2026-09-21][retire:連續兩個月零觸發,或誤報多過真報]`lint` 會唸四個脈絡前綴的形狀(WHY 要出處、RULE 要日期加退場條件、PITFALL 要防回歸、FACT 要「以程式碼為準」加查詢指令),只警告不擋——規則是寫給人判斷的,機械只看形狀,判錯就擋會逼人繞過去。★刻意不套 `FLOW:`/`DEP:`★:本 repo 這兩個前綴有 277 行舊的,一開就是幾百條警告,誤報多過真報的機制活不過一週;新寫的現況描述改用 `FACT:` 就會被管到。單源 [[Projects/Lumos定位_程式碼為主脈絡為輔_計劃]] 第三階段 [test:t_lint_context_marker_requirements]
  KEY:[2026-09-15 摘要符號詞彙表單一來源,plan:[[Projects/標籤系統精簡_計劃]] S10]原本 `SYMBOL_RE`(搜尋用來標記命中行屬於哪個符號區域)與 `SYMBOL_NAMES`(單篇快檢用來抓錯字)★各寫死一份九值★,只改一份會變成「單篇檢查說沒問題、搜尋卻標成錯的區域」;現在 `SYMBOL_RE` 由 `SYMBOL_NAMES` 生成。★更根本的是 `SYMBOLISH_RE` 原本只認連續大寫 `^([A-Z]{2,}):`★——CLAUDE.md 明文要求寫的 `PRIOR-ART:` 含連字號、從一開始就不會被比對到（打成 `PRIOR-ARTT:` 也沒人唸，把它加進白名單是無效動作）；而 `REVISIT:` 認得到、寫進摘要反而被當成打錯字——★一個管太鬆一個管太嚴，兩種相反的壞法★。正則放寬成 `^([A-Z][A-Z-]*[A-Z]):`，兩個前綴收進詞彙表。★測試釘住不准空過★：要同時斷言打錯字的含連字號變體仍被抓到，否則有沒有真的接上都會綠 [test:t_symbol_vocab_single_source_and_reach]。改動後全庫 lint 零 error、健檢 0 issues。
  KEY:[2026-09-08 ~~~ 圍欄]`_visible_lines`(search 與所有「哪些字看得見」的唯一實作)從此把 `~~~` 跟 ``` 一樣當 fenced code 邊界(兩種各自配對、關的至少要跟開的一樣長、縮排 ≤3 格才算標記——四空白是縮排程式碼不是圍欄);★不偵測 HTML 註解★(-b r3 兩席證明偵測本身是洞,同日拿掉)——條款綁定 -b r1 外家席抓到 CommonMark 另一種圍欄沒被遮;影響面=search/refcheck/條款解析對 ~~~ 內文字一律不看 [test:t_clause_bindings_states]
  KEY:[2026-09-08 handoff 條款行]計劃有 [SN] 時 `lumos handoff` 多印一行「驗收條款 N 條:綁了測試/靠人/未標/懸空 + 指路 lumos spec-trace」——只印文字計數不印每條的表,★不撤「不判完成、不印進度」的範圍刀★(條款綁測試算進度 r1 接手席 F-S3-1);--json 多 clauses 鍵 [test:t_handoff_clause_pointer_only]
  KEY:[2026-09-07 handoff]新讀原語 `lumos handoff <計劃節點>`——唯讀接手視圖:計劃點名的程式檔各是什麼 git 狀態(status --porcelain,含未追蹤/已刪;★不用 diff HEAD,它看不到未追蹤★)+最後提交、逐字稿尾端的意圖線索(importlib 借收工 hook 的人話判定與工具名單,★輪次邊界=最後一句人話★自算——hook 的邊界會被系統塞的任務通知截斷,r1 外家 #1;Codex 稿走 hook;自動挑 ~/.claude/projects/<slug>/ 的候選:排掉接手者自己 CLAUDE_CODE_SESSION_ID、提到這份計劃名者優先、候選列出)。★不造帳、不判做到哪、讀不到就印「意圖不可得(原因)」rc0★;只有用法錯(節點不存在/不在 git)才 rc2。來歷:進度從提交推導四版造帳全被打穿後的唯讀解,計劃 [[Projects/接手視圖_計劃]] [test:t_handoff_view]
  KEY:[2026-08-25]doctor E4 連鎖待辦軟提醒([[Projects/連鎖佇列軟提醒_計劃]])——統計併 E2 帳本掃描迴圈順手收集;零判定帳本數+最老天數+損毀另列;全判定整段靜默;gov check-cascade;supersede 開單當下 stderr 白話指路(修法 A;零鄰居分支不講「上面列的每個」);已知縫=CASCADE-EMPTY 帳本永久零判定 E4 長鳴,首次真實出現時裁;[test:t_doctor_cascade_reminder]
  KEY:[2026-08-23]`git_last_change_dates(repo_root, vault)`——一次 git log 拿 vault 每檔最後改動日期(行程內快取;git 缺席回 {} fail-open)。是 about_code 過期判準的材料(計劃 [[Projects/固定席扇出降權_計劃]] #5):逐篇 83 次 5.3s vs 批次 0.22s;★必帶 -c core.quotepath=false★,vault 路徑帶中文目錄名,沒旗標整條路徑被八進位跳脫、表是空的且不報錯(翻紅釘實證連英文檔都撈不到)。尚未接進 impact,只是原語
  KEY:[2026-08-05]檢索考卷加 synonym 類(toolchain 4 題/landmark 3 題,查詢用別名期望命中帶 aliases 節點;檢索實跑 ground、單標註者、goldset 註記題集變更)——aliases 欄的貢獻自此每週考卷自動量;出題日 held 基線:toolchain ranked nDCG@5=0.789、landmark=0.840
  KEY:[2026-08-05 標籤收編]context 頭部攤出 type/status 以外全部 tag 家族(priority/scope/flag/risk…,`家族:值` 併入 meta 行)——寫給 AI 的分類資訊原本在進場主讀路徑隱形 [test:t_context_header_extra_tag_families];impact 合約軸 RISK·值分類(軸序 IRREVERSIBLE>INVARIANT>RISK) [test:t_impact_contract_risk_axis];★2026-08-24 pin-denoise-a-v4:RISK 類 indirect 不再保送必看——降入 JSON 頂層 lane 參考道(LUMOS_IMPACT_HARD_PIN ★2026-08-24 考卷轉正預設 1★;設 0 退回舊制只對 impact --file 有效)[test:t_impact_hard_pin_lane]★
  KEY:[2026-08-05]search 排序加 aliases 欄(權重 3.5,略低於標題 4.0)——frontmatter aliases list 進 BM25F;同義詞落空(搜「作廢」圖譜寫「沖銷」)的最便宜解,寫入者留同義詞一次、檢索受益永久 [test:t_search_aliases_field]
  KEY:[2026-08-04]+quote-check(vault-free 讀命令):報告引句逐條對回凍結快照(_quote_norm 正規化;rc0 全 ok/rc1 miss/rc2 IO或零引句)——disposal 閘的④號合取同源消費 [test:t_quote_check_normalization_and_verdict]
  FLOW:任一讀指令 → find_vault(從 cwd 往上找 docs/*-knowledge 或 standalone vault root) → load_vault(掃全 .md、解 frontmatter+wikilink) → Env(notes/by_stem/edges) → 各 cmd_* 純讀印出(context/show 另寫 usage-log 事件帳;doctor --ci 寫 governance-log) → return 0(查無/正則錯=非0)
  KEY:[2026-09-07 loop list]新讀原語 `lumos loop list`——先看有哪些審查編號還開著(next/status/verify-progress 全都強制要 loop_id,卻沒有入口能先拿到編號;缺口出自 [[Projects/執行DAG_調研]])。★關門訊號取治理帳本來就會落的放行事件★(design-loop converged/cap-reached/rewrite + code-loop passed/skipped;設計審的 nodes 帶編號,code-loop 只有 2026-11 起的 pass 帶,舊事件與 skip 靠備註比對),不新增任何要人維護的狀態;開著=沒關門事件或關門後又記新輪次。★誠實界線印在輸出裡★:關門事件慣例 2026-08-22 才開始,更早的迴圈天生沒這筆,工具只說「帳面沒看到關門事件」不說「沒做完」。唯讀恆 rc0;`--stale` 看空轉候選、`--exclude <前綴>` 排掉自主迴圈每日場次(不寫死前綴)、`--now YYYY-MM-DD` 指定今天(重算/測試用,壞值擋下 rc2)。★時間一律走 UTC 正規化再比(`_loop_ts_key`/`_loop_ts_newer`)★——兩本帳今天全寫 +08:00(數過 1101/26443 筆),直接比字串剛好會對但那是巧合;換一台機器寫 UTC 就會**靜默**把開著判成關了。解不動或沒帶時區才退回字串比對(舊帳相容),★沒帶時區一律不猜★。驗證見 [[Verification/2026-09-07_loop-list開著的迴圈]]
  KEY:[2026-08-16 query 結構化查詢]新讀原語 `query`——WHERE over 標籤家族(--tag 可重複=AND/--no-tag/--active 排收案態/--contract 沿 extract_contracts/--linked 1-hop 鄰域/--json);旗標 AND 疊加不發明查詢語言(borrow zk list);預設排除 superseded 對齊 search 真遺忘+--include-superseded 逃生;bare 無條件 rc2(對齊 stale --candidate);緣起=標籤收編後「欄位只有顯示沒有篩選」,Landmark 三情境實測見 [[Projects/圖譜結構化查詢_計劃]] [test:t_query_tag_and,t_query_no_tag_and_active,t_query_contract_uses_real_parser,t_query_linked_scope,t_query_forget_superseded,t_query_bare_rc2,t_query_json]
  KEY:read/traverse 14 原語全建在記憶體 Env 之上(notes 字典 + 雙向 edges + by_stem 索引);**不改圖譜節點檔**——context 與 show 寫 best-effort usage-local 事件帳(2026-10-04 前叫 usage-log,不進版控)(A2,2026-07-11 起)、doctor --ci 視 findings 寫 governance-log,其餘讀指令純讀([[Projects/lumos-show讀取入口_計劃]] r4 收斂措辭,修 A2 起「零副作用」宣稱漂移);與 7 個寫入原語(set/append/new/decision-* …)互斥
  KEY:進場三步入口固定 search(定位節點) → context(掃脈絡,頭部突顯 ⚠ 合約) → contracts(查硬合約 invariant 改=breaking),CLAUDE.md 規定動既有系統第一個工具呼叫必須是 lumos 而非 grep/Read/DB
  KEY:doctor 是全圖權威巡檢(4 檢查 orphans/unresolved/verified_by 雙向(stale/fail 驗證豁免——E1 拔死背書後不反咬漏寫)/plan_refs 意圖鏈 + 同名守衛 + frontmatter lint + Check T/R/H;Check P 失效檔案認領(inline-code 路徑指死碼);Check E1 失效背書(verified_by 指向 stale/fail/superseded 驗證→死背書;superseded=真遺忘第二刀 2026-07-26,同刀:Check3 skip 集+sync-verified-by 過濾+orphan 豁免四位一致)+ Check E2 建在被推翻決策上(決策 valid:false+ended → M2 共用 typed 索引查連入來源、updated 早於 ended → 落後邊;decision_refs 精化只標指到那條;M3 帳本抑制 terminal ts>=ended 跳過=主/補網不重報)+ Check E3 意圖鏈斷義(decision_refs 指翻案決策+dangling 浮出);關係層皆軟提醒;Check J regen 重生來源守衛[M1 2026-07-16]——regen 節點 provenance 分級:J-a 拒發明合約(INVARIANT 標記行需 [src:]/[git:] 意圖證據)+J-b DECISION 四態+J-c 證據指針 substring gate(共用 _validate_repo_ref 不經 top_dirs 靜默過濾;shallow 降 warn_soft 顯性)+J-d 唯讀提醒;與 lint 共用 check_regen_provenance 防兩入口漂移 [test:t_check_j_regen,t_check_j_git]);與 lint 分工——lint 只看單篇 node-local(regen 節點 Check J 為 opt-in 例外需檔案+git 存取)、predicts pre-push 會不會擋
  KEY:search 預設排除 fenced+inline code(對齊 doctor 連結抽取慣例,--code 才含)、大小寫不敏感 substring、--regex 切正則;結構化查詢走 query(標籤家族 WHERE)/contracts/decisions/stale 而非 search
  KEY:★多詞回退(2026-08-03 人裁翻為預設,--no-any 逃生;--any 留相容)★——整串片語在檢查範圍內無命中時,退成各詞 OR 召回再交 BM25F 排序。★fallback-only 不是永遠 OR★:片語找得到就不觸發,故對既有查詢零回歸(機械可證+對照組 5 題逐檔實證)。同時印★逐詞覆蓋★到 stderr——回退後搜尋幾乎不可能再回 0,「查無」這個訊號會消失,逐詞覆蓋把它換一種形式還回來(某詞 0 命中會標 ★)。★訊息宣稱的範圍不得大於實際檢查的範圍★:範圍字串必須同時反映 --path／作廢與否／--code 三個維度(這條在 code-loop 四輪裡被抓到三次,每次都是漏掉其中一個維度) [test:t_search_multiword_fallback_is_default_and_only_on_zero,t_search_multiword_fallback_reports_per_term_coverage,t_search_multiword_fallback_scope_message_covers_path_and_superseded]
  KEY:★預檢迴圈與主迴圈共用 `_search_visible_lines` 單一實作★(2026-08-03 code-loop r2)——原本預檢自己一份「整段 regex 剝 fence」,遇未閉合圍欄與主迴圈分岔,導致逐詞覆蓋虛報非零;同源修法也收編了 `load_vault`／`cmd_guard_trace`(見 [[Issues/2026-08-03_剝除與邊界解析的既有缺陷群]],`FENCE_RE` 當時仍在 refcheck 家族三處,同日已收編並刪掉)
  KEY:★INVARIANT★ search 預設排除 status=superseded 節點但不排除 stale(真遺忘,GateMem 2026-07-24;stale 是待重驗警訊,藏了=製造新洞,doctor Check S 綁 stale+superseded 正是反例),--include-superseded 逃生;濾網插「命中確認後、三路分岔前」故 ranked/legacy/regex 三路一致、hidden 數=命中被藏筆數非全庫;隱藏數走 stderr(全模式含 --files-only,不污染 stdout)、--json 加 hidden_superseded 欄位 [test:t_search_forget_superseded] [audit:sonnet/2026-07-24]
  KEY:[缺口已補 2026-07-25]原「Check T 無 Python profile」缺口已補(TEST_PROFILES 加 python:行首錨+檔名錨+comment_strip=none),本合約隨之升回正式;★根因更正★:當初被判偽證據的真兇不是 dirs(Check T 掃描走全 repo 不吃 dirs),是 discover 對所有語言剝 C 式註解、test_lumos.py 中文註解的 status/* 與遠處 glob 字面 **/ 配對吃掉半個檔(260→94);詳 [[Projects/CheckT-Python-profile_計劃]]
  KEY:節點層的真遺忘只做 search 這一刀(2026-07-24 使用者裁定);context 2026-12-15 起藏的是標了作廢的摘要條目,不藏作廢的節點;context 基本鄰居/推薦、impact、doctor 對作廢驗證的不一致=已知殘留(impact 永不做預設藏——direct 命中是事故記憶);設計與三審見 [[Projects/真遺忘召回過濾_計劃]]
  KEY:讀指令屬「專案層」——以 cwd find_vault 鎖定本專案 vault(不受同名 vault 影響);對比 install/bootstrap 的「機器層」(全域 lumos + user-scope skills)(例外:security list 也從 cwd 往上找,但不用 find_vault,同層找到多個圖譜會報錯而非取第一個)
  DEP:scripts/lumos load_vault/Env/find_vault｜extract_contracts(contracts/context 共用)｜parse_decisions(decisions;stale 不經它——2026-08-24 審計訂正)｜status_of(links/map/stale 標狀態)
  KEY:stale --candidate 無 --match 直接 rc2 拒絕(反直覺限制:即使給了 --candidate 沒帶 --match 也拒,避免列全 vault 變噪音);--candidate --match <詞> 才有效
  TEST:scripts/test_lumos.py(t_-prefixed Python 回歸,非 doctor Check T 認的 C# xunit)
  WHY:[2026-09-29 Projects/存量漂移改法_計劃]doctor E5 的到期清單裡,來源是已結案 Issue 的那一行標「這篇 Issue 已結案」,照樣列、照樣計數;只標 Issue——已收尾的計劃常刻意留著撤除用的回頭條件,標了反而讓人以為可以刪
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]lint 唸寫下就已成立的回頭條件與 RULE 撤除條件(_lint_born_true):只判 when-file、只有路徑的 when-gone、when-status 三種,一行整組成立才唸(跟推送閘 _drift_probe_line 同一支),新寫=上游追蹤分支(沒有就 HEAD)那一版沒有同一組條件;沒有條件的筆記不叫 git,工作目錄路徑樹整次執行只列一次 [出處:web 示範修補代理寫 when-file 指已存在的檔、推送才被擋] [因:回頭條件消失式與生來成立那份往回查歷史三輪收不了,這次只看寫下當下;doctor 逐篇呼叫 lint,每篇都叫 git 會多四五十秒] [不選:判 when-symbol 與 when-test(要讀程式內容,交給推送)] [test:t_lint_born_true_warns]
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]lint 先唸計劃實務隱患節裡寫錯格式的已排除行(_lint_excluded_lines),判法用規格閘同一支 _excluded_line,引用塊與散文不唸 [出處:web 示範把已排除寫成類名加括號、到規格閘才知道缺行] [因:寫的當下就該知道規格閘認不得] [test:t_lint_excluded_line_format]
  WHY:查脈絡各段共用一份先拿掉作廢條目的摘要 [出處:[[Projects/查脈絡不列作廢行_計劃]]] [因:合約抽取只看條目的第一個實體行、欄位裡的摘要又沒有縮排,各段各自濾會漏掉寫在續行的作廢標記] [不選:改 extract_contracts(二十幾處呼叫靠它)] [test:t_context_hides_superseded_contract]
  WHY:健檢的「Android 測試設定」段只提醒、不算進問題數;判「有沒有宣告 Kotlin、Java 測試平台」不看平台載入結果,改問宣告成不成立的那一支;「平台根沒有 gradlew」只認指令以 ./gradlew 開頭這一種 [出處:[[Projects/初始化列出模組與多模組設定寫法_計劃]] 設計審第一、二輪] [因:佔位字與表有錯在真的要跑時已有別處擋,另外兩種提醒是從設定字面推的、擋會誤傷;設定檔壞掉或名字打錯時載入會安靜退回 C# 預設,照它判會替沒讀到的設定印不適用;先 cd 或帶路徑的指令能跑,拿拆指令的那一套判會誤報] [代價:專案確定只測一個模組時「多個模組沒列進表」那一行會一直在、沒有關掉的寫法] [test:t_doctor_android_setup]
  WHY:體檢 S24 只在工具鏈來源 repo 提醒兩件事:技能入口頁的估計 token 超過上限、同一支技能的兩支檔對同一個旗標各寫了對方沒有的填值(附檔的說法入口頁都有就不比;只拿入口頁當底,拿別的附檔當底會把真矛盾蓋掉);測試不拿本專案自己的手冊當斷言,不然只提醒會變成擋合併 [出處:[[Projects/技能檔機械檢查_計劃]] 與它的設計審第一輪] [因:只數行數擋不住一行塞滿,2026-12-23 量到代碼審入口頁拆檔前只有 121 行卻約 2.6 萬 token] [不選:比對「必帶、可省」這類語氣字(拿改之前的手冊試,真矛盾一筆都抓不到)、直接擋提交(還不知道準不準)] [代價:已超過 5,000 的九支只定成不再長大的上限;說明換句話講也會被列出來] [test:t_skill_health_doctor_section]
  WHY:體檢 S24 從手冊抽「指令、旗標、說明」用一條比對式從左到右掃一次,反引號當硬界線,兩邊有空白的直線後面接旗標、角括號或方括號時當擇一、接別的字才當管線,說明後面只認緊接的英數、連接符號與別的角括號(列允許的,不列要停的),引號裡的自由文字不抓,續行中間的整行註解略過(標題與單獨的井號行照抓) [出處:代碼審 code-技能檔機械檢查 r1 到 r3、code-技能檔機械檢查折入 r1] [因:先遮字再找結尾、列出要停的符號這兩種寫法,都是每審一輪就又漏幾種] [不選:加條件補漏] [不選:引入 shell 語法解析器(不加依賴,手冊裡是帶角括號的範本)] [代價:節點名直接寫成英文會被當子指令、說明裡再放反引號會被切開、只差在中文後綴或角括號外直線後面的看不出來,三種都漏報] [test:t_skill_health_flag_values]
  RULE:估 token 的兩個係數與各技能的上限數字跟著模型走,換主力模型時要重新實量再改 [依據:外部] [since:2026-12-23] [retire:when-gone:scripts/lumos::_SKILL_TOKEN_CJK] [confirmed:2026-12-23]
  PITFALL:列審查迴圈要十幾二十秒 [出處:[[Issues/列迴圈指令因正則快取爆掉變慢]];[[Projects/小缺口第一批_計劃]] 範圍 2] [根因:說明文字要逐個編號比對,編號多過正則快取上限後每次重編] [觸發:審查帳的迴圈編號超過 512 個] [不適用:事件自己帶編號的列] [修法:先看字串有沒有包含,有才比字界;結果不變] [test:t_loop_close_stamps_many_ids]
  SEE:[[Systems/專案檢查總表]]
related:
  - "[[Systems/lumos-cli-write]]"
  - "[[Systems/lumos-cli-lifecycle]]"
  - "[[Projects/檢索多詞回退_計劃]]"
  - "[[Issues/2026-08-03_剝除與邊界解析的既有缺陷群]]"
  - "[[Projects/圖譜結構化查詢_計劃]]"
decisions:
  - content: 讀寫原語嚴格分軌——14 個讀指令不改圖譜節點檔(2026-08-24 審計統一計數)(context/show 寫 best-effort usage-local 事件帳(2026-10-04 前叫 usage-log,不進版控)、doctor --ci 寫 governance-log,其餘純讀;2026-07-21 修 A2 漂移後措辭);一切 frontmatter 寫入走 set/append/decision-* 等寫入原語(走 atomic_write_verify:寫 tmp → re-parse 自驗 + lint 無新指紋 → atomic rename)
    id: d1
    context: 直接手改 frontmatter 會繞過寫後自驗與鐵則防護(YAML 格式爆、ghost 節點、裸合約),且讀指令若兼寫會讓「查脈絡」帶副作用
    why_chosen: 讀路徑不動圖譜內容才能放心當入口反覆掃(best-effort 事件帳/治理帳不在此限,2026-07-21 措辭修真);寫路徑集中過 atomic 自驗閘,任一步敗則 tmp 丟棄原檔不動,保證圖譜永遠可解析
    decided: 2026-06-26
    valid: true
  - content: doctor(全圖權威)與 lint(單檔快檢)分工——lint node-local 不掃 repo 比 doctor 快、寫完一篇立刻自驗、error 即 pre-push 會擋的同類;doctor 跑全圖跨節點完整性 + [test:] 存在性
    id: d2
    context: 每寫一個節點都跑全圖 doctor 太慢、回饋慢;但單檔檢查看不到跨節點完整性(orphans/雙向同步/意圖鏈)
    why_chosen: 兩段式——寫節點當下用 lint 拿快回饋(預測 pre-push),收尾再用 doctor 跑全圖權威巡檢;push 前 pre-push 仍兜底再擋一次
    decided: 2026-06-26
    valid: true
  - content: 讀指令以 cwd find_vault 鎖定「專案層」vault(往上找 docs/*-knowledge 或 standalone vault root),不受多專案同名 vault 影響;與 install/bootstrap 的「機器層」分軌
    id: d3
    context: Obsidian CLI 的 vault= 只吃資料夾 basename,多專案都叫 docs/knowledge 會撞名;lumos 改以 cwd 往上找消歧
    why_chosen: cwd-based 定位讓任何專案子目錄直接 lumos <cmd> 都鎖到正確 vault,機器層工具(全域 lumos/skills)則一次裝好共用
    decided: 2026-06-26
    valid: true
  - content: 中文查詢要在概念之間加空白(Landmark 2026-08-11 手寫在自家 CLAUDE.md 的實測規則,Enzo 2026-08-22 要求注入所有專案):①注入範本對照表加一列 ②search 在「查詢是一串 ≥4 個中日韓字、沒空白、0 命中」時自己提示改寫範例 ③索引子檔與 skill 頭版同步。
    id: d4
    decided: 2026-08-22
    valid: true
  - content: Landmark CLAUDE.md 的三條圖譜查詢體悟收進注入範本與工具(Enzo 2026-08-22):0 筆看逐詞覆蓋 ★ 詞換同義、換三次再問人、不轉 grep;大節點先 --brief(context 輸出 >20KB 時工具自己提示);單篇內部新舊打架時有日期的 KEY 行 > 正文,衝突去 code 裁再修圖譜。「遙控本機≠網頁遠端版」進 skill 頭版。
    id: d5
    decided: 2026-08-22
    valid: true
  - content: 補充 d4 的第②項(不翻案,d4 主旨仍然有效):search 對「一串沒有空白的中文」多了一條弱回退——把連續漢字段切成相鄰兩字一組去召回。新開獨立旗標 --cjk-loose,★預設關★。d4 第①項那句「黏成一串幾乎必定 0 筆」★今天仍然正確★(預設關,行為一行沒變),所以注入範本那一列這次不動;等預設翻開那天才改,免得文件先於行為講出假話。字元域分兩件裁:跑不跑弱回退只認漢字(假名/諺文在切詞器裡產不出字對),印不印「加空白」建議照舊涵蓋日韓(那是跟文字系統無關的操作建議),只是訊息不再說「中文」。
    id: d6
    context: d4 第②項只做到「0 命中時提示改寫」;而一串沒有空白的中文是結構上永遠查不到(回退要求超過一個詞,沒空白就是一個詞)。一條紀律存在就代表這個坑一直有人踩,踩的人是每個新 session 的 AI。
    why_chosen: 先實作(藏旗標後)→組池→標註→量測→才裁預設:評測的組池工具靠現有搜尋撈候選給人標註,而這些查詢現在回 0 候選、沒東西可標,所以量測不可能排在實作前面(鄰居那案的「上一版想錯了」寫的就是這件事)。預設關的時候沒有任何呼叫端行為改變,這點機械可證。
    decided: 2026-09-07
    valid: true
verified_by:
  - "[[Verification/2026-07-14_relguard_E1失效背書]]"
  - "[[Verification/2026-07-14_relguard_E2建在被推翻決策上]]"
  - "[[Verification/2026-07-15_主網M1_決策穩定ID]]"
  - "[[Verification/2026-07-15_主網M2_typed-edge索引]]"
  - "[[Verification/2026-07-15_主網M3_cascade帳本]]"
  - "[[Verification/2026-07-15_主網M4_觸發與連鎖]]"
  - "[[Verification/2026-07-16_fromscratch守衛M1_CheckJ]]"
  - "[[Verification/2026-07-24_真遺忘search排除superseded]]"
  - "[[Verification/2026-08-05_流程優化六件落地]]"
  - "[[Verification/2026-08-05_標籤結構收編落地]]"
  - "[[Verification/2026-08-16_圖譜結構化查詢query落地]]"
  - "[[Verification/2026-08-22_狀態表過期偵測]]"
  - "[[Verification/2026-08-25_連鎖佇列軟提醒落地]]"
  - "[[Verification/2026-08-27_關係語意腐爛守衛_G1解鎖即活]]"
  - "[[Verification/2026-09-07_loop-list開著的迴圈]]"
  - "[[Verification/2026-09-07_handoff接手視圖]]"
  - "[[Verification/2026-10-05_事件帳Python段實作]]"
  - "[[Verification/2026-10-07_README更新清點]]"
  - "[[Verification/2026-10-19_資安護欄唯讀盤點實作]]"
  - "[[Verification/2026-12-15_查脈絡不列作廢行]]"
  - "[[Verification/2026-12-19_初始化列出模組與多模組設定實驗專案實跑]]"
about_code:
  - scripts/lumos
---
# lumos-cli-read

## 2026-10-19 資安護欄唯讀盤點(security list)

`lumos security list [--json]`:唯讀盤點,不是安全驗收。登記格式、分區、狀態映射與退出碼的單源是 [[Projects/資安護欄唯讀盤點_計劃]];本節只記程式看不出的取捨。

- 沒有用 `--vault` 而同一層找到不只一個圖譜時報錯,不像 find_vault 取第一個(計劃〈CLI契約〉「不在多專案間猜測」);候選規則跟 find_vault 共用 `_vault_in`。
- 指令在 main 裡排在一般 `Env(vault)` 之前分派,所以不會先跑一次跟隨捷徑的全庫載入。
- 文字輸出與 stderr 一律經 `_secinv_show`(`_kill_esc(..., wide=True, hidden=True)`)把控制字元、雙向控制符、看不見的字顯示成 `\uXXXX`,每欄最多 2000 字並標明截斷;JSON 用 `_json_text_escaped` 跳脫控制類字元,讀回值不變、不截斷(填充字 U+3164 這類看不見但不是控制類的字在 JSON 照原值)。
- 退出碼只有 0 與 2(契約定的;內容問題也算輸入不完整,專案其他唯讀檢查的 rc1 在這裡不用——改要先改設計並過設計審)。

錯誤種類對照(security list 的 `errors[].kind` ↔ 既有管道;security list 不寫治理帳):

| security list kind | 既有對應 | 說明 |
|---|---|---|
| `read_error` | load_vault 的 Note.lint「讀檔失敗: <原因>」(`_READ_FAIL`) | 開不了檔 |
| `not_utf8` | Env.from_texts 的 unreadable 管道建出的空筆記,lint 是「讀檔失敗: 不是 UTF-8」 | errors 只記一次;那篇空筆記只讓引用核對判「這篇讀不到」,不另列 |
| `vault_selection_failed` | main 的「擋下:找不到知識圖譜」(stderr、rc2) | security list 在 --json 另輸出一份不完整報告 |
| `errors_truncated` | 無 | 一篇超過 50 筆錯誤時的彙總(omitted、omitted_by_kind);全庫超過 2000 筆時另有一筆 node=null 的全庫彙總;被併掉的讀取類錯誤照樣算讀取不完整 |
| `tag_format_unrecognized` | 無(lint、doctor 都不唸這種寫法) | tags 原文有 flag/security-relevant 卻解析不到;不算讀取不完整,但退出 2 |
| `symlink_rejected`、`special_file`、`file_too_large`、`total_size_exceeded`、`too_many_files`、`enumeration_failed`、`changed_during_read`、`normalized_path_collision`、`unsupported_safe_read` | 無(load_vault 跟隨捷徑、沒有上限,不會產生) | 都算讀取不完整,read_complete=false |
| `json_invalid`、`duplicate_key`、`unknown_schema_version`、`invalid_block`、`unclosed_block`、`malformed_block`、`misplaced_block`、`multiple_blocks`、`invalid_record`、`duplicate_id`、`duplicate_source`、`inventory_error`、`reference_error`、`unknown_evidence_status` | 無(登記格式只有 security list 讀) | 登記或引用錯誤,registration_complete=false;證據指到非 Verification 節點也算 reference_error |

治理事件的 kind(blocked、warned、unreadable、stale)是閘門留痕用的,security list 不寫帳,所以不對照;日後若有閘門要吃這份錯誤,讀取不完整那組對 unreadable,其餘由那道閘自己定。
- 讀取中屬性變了的檔,錯誤照列、內容也不採用(避免把半途改過的內容當成有效登記);讀完重列舉才發現的差異只列錯誤。
- 驗收條款綁定與故障變體紅綠在 [[Verification/2026-10-19_資安護欄唯讀盤點實作]]。

## 2026-10-13 待決問題嚴格讀法

含 `pending_questions` 的 frontmatter 對清單外每一行只套一條規則，不再替頂格值、純量清單或 `decisions` 各寫文法：非 ASCII 結構縮排拒讀；`鍵: 值`(含重複 `- ` 與 flow collection 內片段)的鍵名經 NFKC/大小寫正規化後，若是題目專用鍵或值不是 `d` 加數字的 `id` 就拒讀，只有頂格 `status` 豁免；結構位置的 anchor/alias/tag 照舊拒讀。鍵的寫法照 YAML 文法認:引號鍵(含引號與冒號間的空白、JSON 風格冒號緊接值、雙引號跳脫)、flow 片段裡帶 anchor/tag 的鍵、`-<tab>` 起頭都算；`? ` 複雜鍵(含單獨一行的 `?`)可以跨行藏鍵名,清單外一律判讀不懂；flow 要在同一行閉合,跨行判讀不懂；status 只有鍵在第 0 欄才豁免；頂格註解不結束清單；清單頭只認頂格 `pending_questions:`,縮排、清單項、`?` 複雜鍵、流式或 `<<:` 合併鍵寫出的清單頭判讀不懂(block scalar 內文提到不算)；中文鍵、非題目鍵的引號鍵、數字開頭鍵、續行純量、巢狀 mapping、頂格清單、`KEY:` 與不同縮排決策不猜。四種 block scalar header 共用一份常數，內容只依「縮排嚴格深於鍵欄位」定界；其他 header 的內容照常逐行掃。[test:t_qfm_r6_frontmatter_ownership_generator,t_qfm_r6_tool_flow_and_repo_compatibility,t_qfm_r7_key_based_ownership,t_qfm_r8_outside_key_rule]

文字值以 Unicode 16.0.0 的 Default_Ignorable_Code_Point 完整範圍為基礎，測試端獨立抄官方逐段清單並核對 4174 個碼位；ZWJ/ZWNJ 只在需要連字控制的文字系統字母或記號後放行(emoji ZWJ 仍要求兩側 emoji)，軟連字號須夾在字母間，蒙古變體只准一個接蒙古字母，FE0E/FE0F 只接 emoji/鍵帽基底；「emoji」用近似 Unicode 16 Extended_Pictographic 的碼位表(BMP 逐段、補充平面 1F000–1FAFF 整段)加膚色修飾(不用 Unicode 類別 So:So 含框線、度數這類一般符號，字縫會變成藏字通道)；emoji 之間的 ZWJ 一串最多 3 個(標準序列最長的四人家庭就是 3 個)。軟連字號只在非東亞文字的字母之間；私用區與未指派碼位拒讀。整份值的可忽略字元合計不得超過 `min(64,max(16,可見字元數))`；非 emoji 的 ZWJ/ZWNJ、軟連字號、蒙古變體與特殊 Zs 受 `min(32,max(2,可見字元數//4))` 額度；相鄰 DICP 拒絕，只有 emoji 序列內的 `FE0F+ZWJ+emoji` 例外，並要求 NFC。錯誤指向真正不合的碼位。這條合約限制任意、高容量的隱形通道，不宣稱零容量。[test:t_qfm_r6_unicode_table_and_positions,t_qfm_r6_unicode_writers_normalize_and_roundtrip,t_qfm_r8_unicode_scripts_and_budget]

`scripts/lumos` 的 **read/traverse 核心原語**(14 個)——圖譜的查詢與遍歷面。對既有系統動手前,CLAUDE.md 規定第一個工具呼叫必須是這組 `lumos` 讀指令,而非 grep / Read / Explore / DB(code 讀不出「為什麼 / 邊界 / 哪些是不可改合約 / 驗過沒」)。

源起:CLI 核心非日報觸發(read 原語是 lumos 工具鏈的地基能力,非某日報 gap/inspiration 衍生的單一功能)。

## 共同地基
所有讀指令先 `find_vault`(從 cwd 往上找 `docs/*-knowledge` 或 standalone vault root)→ `load_vault` 掃全 `.md`、解 frontmatter + wikilink → 建記憶體 `Env`(`notes` 節點字典、`by_stem` 名稱索引、雙向 `edges` = (out_e, in_e))。各 `cmd_*` 在此 Env 上純讀、印出、`return 0`(查無資料 / 正則無效等 → 非 0)。**不改圖譜節點檔**——context/show 寫 best-effort usage-local 事件帳(2026-10-04 前叫 usage-local,不進版控)(A2)、doctor --ci 視 findings 寫 governance-log,其餘讀指令純讀(2026-07-21 修「全程不寫檔」措辭與現實的 A2 漂移)。(例外:security list 不走這條,見同篇 security list 那段)

## 14 個原語(對應 cmd_* / scripts/lumos)
- **進場三步(入口固定順序)**
  - `search <詞> [--path Systems] [--regex] [--files-only] [--code] [--include-superseded]`(`cmd_search`):全文搜尋 frontmatter+body,大小寫不敏感 substring。**預設排除 fenced + inline code 區塊**(對齊 doctor 連結抽取慣例),`--code` 才含;`context` 標記命中區域(★INVARIANT★/KEY/fm:欄位/body)。**預設排除 `status=superseded` 節點(真遺忘;不排 stale)**,`--include-superseded` 逃生、隱藏數走 stderr(核心行為與回歸守衛見上方 summary KEY)。**多詞查詢預設走回退**(2026-08-03；`--no-any` 關)，並印逐詞覆蓋到 stderr。職責=自由文字,結構化查詢走 query/contracts/decisions/stale。
  - `context <節點> [--brief] [--include-superseded]`(`cmd_context`):節點 + 鄰居 summary 壓縮索引(MemPalace closet)。**頭部直接攤出 ⚠ 合約**(extract_contracts);`--brief` 只給 meta + summary 首兩行 + 鄰居名單(壓 token)。標了作廢的摘要條目(整條含續行)預設不列:合約段、預告段、摘要、鄰居提示讀同一份拿掉作廢條目的筆記(`_context_view`;續行前隔空行也算同一條),藏了幾條走 stderr。
  - `show <節點> [--body-only]`(`cmd_show`,2026-07-21):**節點檔完整內容**(frontmatter+body)——context 是壓縮導航(不含 body),show 是完整真相讀取;解「規範禁 Read 圖譜但無全文入口」的結構性違章(外審 blocker,設計/審計 loop 見 [[Projects/lumos-show讀取入口_計劃]])。`--body-only` 以 `split_frontmatter` 剝離開頭 frontmatter;重開檔失敗(壞 symlink/race)→ stderr+rc2 不裸 traceback。
  - `contracts [節點]`(`cmd_contracts`):合約登記簿,列 `★INVARIANT★`(改=breaking)/ `★DEBT★`(可改);**只認 KEY 行前綴標準格式**;★INVARIANT★ 顯示綁定的 `[test:]`,未綁=⚠(doctor Check T 會擋)。
- **巡檢 / 完整性**
  - `doctor [--ci]`(`run_doctor`,非 cmd_ 前綴——L4 審計 2026-07-24 修正指針):全圖權威健康巡檢——基礎 4 檢查(orphans/破連結/verified_by 雙向/plan_refs)之外還有字母系檢查 C/D/E1-E3/J/K/M/N/P/R/S/S2/T/U/V/W/Y 等(以 run_doctor 現碼為準,2026-08-24 審計:原文只列 4 個嚴重低估;S2=about_code 過期)(舊文保留:3/4 verified_by 雙向同步(stale/fail 驗證豁免,E1↔Check3 矛盾修 2026-07-15)、4/4 plan_refs 意圖鏈)+ 同名守衛 + frontmatter lint + Check T(★INVARIANT★→測試綁定)/ Check R(可逆性回退)/ Check H(漏標可逆性軟提醒,僅 --ci 掃 diff)+ Check P(失效檔案認領:inline-code 路徑指向已不存在檔案)+ Check E1/E2/E3(關係層:E1 失效背書 verified_by→stale/fail、E2 建在被推翻決策上 決策翻案而 typed 連入來源未跟上——鄰居有 decision_refs 時精化為只標指到那條、且 M3 rel-cascade 帳本有 terminal 判定(ts>=ended)即跳過＝主/補網不重報、E3 意圖鏈斷義 decision_refs 指向的決策已翻案+dangling 浮出;皆軟提醒)。`--ci` = `--strict` + 無色彩,且會寫 `.governance-log.jsonl`(寫者=doctor --ci＋anchor approve,scripts/lumos `_append_governance_log`(函式名錨;行號會漂,2026-08-24 時 ≈:435) 自述;原「唯一寫者」為漂移,2026-07-21 順手修真)。
- **遍歷 / 關聯**
  - `links <節點>` / `backlinks <節點>`(`cmd_links`,reverse=True 即 backlinks):列連出 / 連入節點 + 狀態。
  - `map <節點> [--depth 2]`(`cmd_map`):鄰域樹狀展開,`↺` 標已出現過(防環)。
  - `export [dot|mermaid] --folders <…>`(`cmd_export`):導出指定資料夾子圖——★格式參數要放在 --folders 前★(--folders 是 nargs=+,放後面會被當資料夾名靜默吃掉、輸出錯格式不報錯;2026-08-24 審計實測)。
- **結構化查詢(2026-08-16)**
  - `query [--tag 家族/值]… [--no-tag …] [--active] [--contract] [--linked <節點>] [--include-superseded] [--json]`(`cmd_query`):**WHERE over 標籤家族**——旗標一律 AND 疊加,不發明查詢語言(borrow zk `list` 旗標語意)。`--active`=status 不在收案態(done/pass/superseded/resolved/wontfix);`--contract` 沿用 `extract_contracts` 只認 KEY 行標準格式(散文提及不算);`--linked`=範圍縮到該節點連入+連出 1-hop 鄰居(不含錨點);預設排除 superseded(對齊 search 真遺忘)、bare 無條件 rc2(對齊 stale --candidate 慣例)。`--json` 輸出結構:`{results:[{node,status,tags}],hidden_superseded}`(tags=type/status 以外家族)。緣起與 Landmark 三情境實測見 [[Projects/圖譜結構化查詢_計劃]]。
- **決策 / 重驗 / 概覽**
  - `decisions [節點] [--superseded]`(`cmd_decisions`):讀單篇 ADR 決策;`--superseded` 全 vault 掃 `valid:false` 被推翻的決策。
  - `stale [--match <字串>] [--candidate]`(`cmd_stale`):`status:stale` 清單;`--match` 掃 valid_under + revalidate_when 命中(含 Archive);`--candidate --match <關鍵字>` 聚焦活躍 Verification 的 revalidate_when(排 Archive)= 「改 X 時該重驗哪幾篇」。bare `--candidate` 或空 `--match` 直接 rc2 拒絕(避免列全部變噪音)。
  - `recent --days N`(`cmd_recent`):近 N 天修改節點(mtime 排序)。
  - `stats`(`cmd_stats`):各資料夾節點數 + total。

## 關鍵設計
- **讀寫嚴格分軌**:這 14 個不改圖譜節點檔(context/show 寫 usage-local 事件帳(2026-10-04 前叫 usage-log,不進版控)、doctor --ci 寫 governance-log,其餘純讀);寫入走另外的寫入原語(見 [[Systems/lumos-cli-write]] 的表),經 `atomic_write_verify`(寫 tmp → re-parse 自驗 + lint 無新指紋 → atomic rename,任一步敗則 tmp 丟棄原檔不動)。詳見寫入原語節點。
- **doctor vs lint 分工**:doctor 全圖權威(跨節點 + [test:] 存在性);`lint <節點>` 單檔 node-local 快檢,predicts pre-push 會不會擋。寫節點當下 lint,收尾 doctor。
- **lint 另有一項軟提醒:開頭欄位的鍵打錯會被唸出來**(2026-09-06 全 repo 審視 #16)。出身:鍵打錯(例如把 `valid_under` 打成 `valid_unde`)以前是**所有檢查靜默略過**——那個欄位等於沒寫,而它可能正是承載回頭條件或驗證關聯的欄位。現在會指出哪個鍵不認得,並在只差一個字元時給出近名候選。
  - ★只算 warning 不升 error★:工具對未知欄位的立場是前向相容(消費專案與跨專案核心庫各有自己的欄位),升成 error 會讓別人的圖譜每次 lint 都被嘮叨。
  - 認得哪些鍵**是問工具、不是問這個圖譜**:除了一份固定清單,執行期還會併入工具自己的欄位常數(清單欄位與純連結欄位那兩份),所以那兩份之後再加欄位,這裡不必跟著改。★代碼審 r1 才修對★:初版清單是「掃本圖譜出現過的鍵」建的,漏掉兩個工具真的會讀、但本圖譜剛好沒節點寫的欄位,被誤報時提示文字說「不會被任何檢查讀到」——那句話本身是假的。
  - 別的圖譜有自己的欄位時,可以在專案的 `.lumos/config.json` 用 `extra_frontmatter_keys` 列進去。找設定檔的方式是**從圖譜目錄往上找設定檔本身、走到版控根就停**(不是寫死往上兩層——寫死的話,圖譜巢得更深的佈局會算到錯的地方,擴充口悄悄失效且不報錯)。
- **專案層 vs 機器層**:讀指令以 cwd `find_vault` 鎖本專案 vault(不受同名影響);install / bootstrap 是機器層(全域 `lumos` + user-scope skills),不在本節點範圍。

## 已知限制
- `search` 對 fenced/inline code 內字串預設看不到(需 `--code`);要查「散文裡剛好提到 ★ 字面」與「真合約標記」靠 `contracts` 的 KEY 行錨定區分,不靠 search。
- 同名節點:`find` 取第一個並印 `⚠ 同名筆記` stderr 警示;消歧靠資料夾前綴命名(`docs/<slug>-knowledge/`)。

## 相關
- 操作表權威:`CLAUDE.md`(入口三步 + 標籤規範)、`skills/lumos-project-notes/commands/INDEX.md`(子命令按情境分類索引;SKILL.md 的「25 子命令全覽」段已不存在——2026-08-24 審計訂正;現行總數以 `lumos --help` 為準,這裡不抄數字)。
- 實作落點:`scripts/lumos` `cmd_search`/`cmd_context`/`cmd_show`/`cmd_query`/`cmd_contracts`/`run_doctor`/`cmd_links`/`cmd_map`/`cmd_export`/`cmd_decisions`/`cmd_stale`/`cmd_recent`/`cmd_stats` + `load_vault`/`Env`/`find_vault`。
- 回歸測試:`scripts/test_lumos.py`(Python t_-prefixed)。
- 對稱寫入原語見 [[Systems/lumos-cli-write]];安裝 / 生命週期見 [[Systems/lumos-cli-lifecycle]];`lumos --help` 為現行權威。

## 近期修正

- **[2026-09-18] 取差異內容的呼叫一律關掉外部程式與文字轉換**:`impact --diff` 逐檔取 hunk 那次呼叫(以及本檔其餘四處取內容的呼叫)加了兩個防護旗標。★功能語意不變★——沒設文字轉換的專案輸出一樣;有設的專案,原本看到轉換後的內容,現在看到原始內容或「二進位檔不同」(轉換要執行專案指定的程式,關掉它就沒有);另外變的是「被打開的資料夾不能再用一份未提交的屬性檔指使我們執行任意指令」。為什麼列舉設定擋不住、三輪被打穿的過程、以及誠實邊界,單源 [[Systems/hook信任邊界]] 的〈第二個入口〉節。釘住的測試是 `t_lumos_content_diffs_all_disable_external_drivers`(掃全檔,釘的是性質不是行號)。
- 2026-07-11 export html 視覺化七項優化（使用者提案全採）：①標籤 LOD（重要度排名×相機距離預算,hover/選中恆顯）②驗證摺疊預設開（Verification 隱藏、母節點標 ✓N 徽章、選中母節點自動現形）③單擊容差（pointerup 位移<5px 兜底,修 3D 旋轉吃 click）＋2D/3D 切換（numDimensions+鎖旋轉）④搜尋 Enter 飛至最佳命中開面板（前綴>包含,同級取重要度）⑤「只看合約」chip（合約節點+其 verify 目標）⑥面板返回鈕（navStack;搜尋跳轉不入棧=已知取捨）⑦時間軸生長回放（節點 date/created,拉桿+▶ 播放）。真機驗證：Chrome 擴充+Playwright 雙路實測全過;t_export_html +10 骨架斷言。


- 2026-09-11 export html 節點名字與左下角圖例改醒目（使用者看交易專案的圖時要求）：節點名字從半透明霧白（再乘 0.62 透明度）改成不透明純白、陰影加深，一般標籤透明度係數 1、只留一點遠近淡出，被淡化的節點 0.14→0.25；圖例改純白 13px、標題不再用最暗色、底更不透明、色點與線條範例加大。同日第二、三個要求「線和流動不明顯」→全部調亮後「又太明顯、有點亂」，定案為分層：整體連線透明度 0.2→0.38；佔多數的一般連結維持細 0.35、顏色帶 55% 透明度（rgba(116,129,166,.55)）退到背景、箭頭 1.6；計劃線（#b98cff）與驗證線（#4fd6a8，都對齊圖例色）粗 0.7、箭頭 2.6；選中時相連線 2.6；流動粒子 2 顆、寬 1.2→1.9、速度 0.005→0.007、改用獨立亮色；淡化狀態的線（DIML）不變。教訓：整張圖一千多條線，一律調亮只會變亂，要分層——多數安靜、少數明顯。同日第四個要求：點選節點時自動清空搜尋框（畫面已切到「本身＋鄰居」、搜尋字卻還留著，使用者因此以為鄰居被搜尋字篩掉）；連帶修中文輸入法選字時按 Enter 被當成「搜尋並跳過去」（e.isComposing／keyCode 229 直接略過）。Playwright 真點實測：搜「檢索」點「檢索多詞回退_計劃」→搜尋框清空、選中、鄰域含不帶「檢索」的 4 個鄰居、側欄開；選字中 Enter 不跳、真 Enter 才跳。標籤 LOD（拉遠只留重要節點名字）不變。守衛 `t_export_html_labels_readable`（翻紅驗證：顏色改回霧白、透明度改回 0.2 都會紅）、`t_export_html_click_clears_search`。

- 2026-07-11 export html 視覺化修：節點面板關閉鈕 `#close` 被後繪的 `#phead`（透明背景）蓋住，真實點擊被攔截而程式呼叫正常——Playwright elementFromPoint 實測定位，補 `z-index:3`。教訓：疊層 UI 的可點性要用真實命中測試驗，不能只驗 handler 有綁。

## ★第一眼那幾個畫面(2026-09-07 全 repo 審視 #9)★

新手和 AI 第一次碰到這個工具就是這幾個畫面。這批改的全是訊息,不是功能。

### 找不到圖譜:三條路一個答案,而且不准回成功

同一件事(這個專案沒有圖譜),原本三種問法給三種答案——查檔案那條回一個碼加一句除錯口吻的話、查節點那條回另一個碼加白話擋下、**查改動範圍那條回成功並印「0 檔、固定席 0」**。

**最後那個最危險**:它看起來像查過了、結論是沒有相關筆記——而它根本沒有圖譜可查。**這兩件事差很多**:一個是還沒建圖譜,一個是真的沒關聯。

真因是那條路只在逐檔迴圈裡才發現沒圖譜,而「這個範圍 0 個檔」時迴圈根本不跑,於是一路走到最後印「0 篇」。文件本來就寫著它會回「圖譜缺」,只是走不到。

現在三條路統一:同一個退出碼、同一句話,而且明講這跟「查過了沒有」是兩件事,並給下一步指令。

### 打錯節點名:給候選,而且不要講寫入側的話

四支**讀取**指令(健康巡檢、看合約、看漂移史、決策重編)打錯名字時,印的都是「決策沒地方掛」——**那是寫入側專用的話**,白話化那批複製貼上時漏改。讀的人拿到一句對不上自己在做什麼的訊息,而且不給候選,只能自己回去猜名字。

現在打錯一個字會直接指出正確那篇(用既有的近名判準,不另引第二種),完全不像時給搜尋指令當退路。

### 打錯指令 / 裸打

打錯一個字母原本會印三份同樣的指令清單(usage 一串、英文提示、再逐個列一遍),而使用者要的只是「你是不是想打 doctor」。裸打時吐的是英文的「缺少必填參數」。

現在:打錯給近名建議、子命令那層指自己那層的說明;裸打給入口三步。

參數型別錯的白話翻譯要講對型別:整數參數收到非整數時講「要給整數」。原本講「要給數字」,
2026-09-10 記帳時 `--wallclock-min 9.7` 被擋、訊息卻說要給數字——9.7 就是數字,讀的人不知道錯在哪。
[test:t_bad_command_gives_near_name_not_wall_of_text]

### 說明段:不再手抄清單

手抄那份停在 10 個、實際 66 個,而且 argparse 會再印一遍(畫面上兩份)。**改法不是把清單補齊**——補齊的隔天又會過期。清單的單一來源交給 argparse 自己印,說明段只留定位與入口三步,**刻意不寫「共幾個」**(寫了就是另一個會過期的數字)。守衛盯的是「手抄清單不准長回來」。

## lumos events(2026-10-05,[[Projects/Lumos事件帳_計劃]])

- 唯讀讀 Claude 的 lumos-ledger 外掛寫的事件帳:沒給 `--session` 列最近 10 個會談(只依會談資料夾修改時間排序、只讀前 10 個的塊檔),給了就逐筆印;`--json` 給機器讀。塊檔依檔名排序、塊內照行序,壞行與版本不是 1 的行各自計數後略過。
- 找事件帳一律先解主 checkout(`_events_root`:git-common-dir 是 `.git` 資料夾就取上一層,失敗退回原根),所以在 worktree 裡跑讀的是主 checkout 那份。
- 回傳碼:沒有事件帳回 0(三段式印可能原因);`--session` 給不存在的編號回 2。`--session` 只收單層名稱(英數開頭,後面英數與 `._-`),空字串、`..`、斜線、絕對路徑、符號連結一律回 2 不讀;`--repo` 不是目錄回 2(沿用 `_anchor_repo_root`,不誤報成沒有事件帳)。只認 `\n` 斷行(JSON 字串裡的 U+2028 不算);版本只認整數 1;tool 缺 `ok` 印 ?、不算失敗;印到終端前消毒(代碼審 r2 改用既有的 `_esc_clean` 加 `_PATH_SPECIAL_CATS`,連雙向覆寫、零寬、孤立代理字元一起處理);`--json` 一律 ASCII 跳脫;解析失敗或巢狀過深都算壞行;塊檔是連結不讀;擋下訊息印到標準錯誤。規矩與綁定測試在 [[Systems/lumos事件帳]]。
- 讀進來時就把關(代碼審 r3):巢狀太深、單行太長算壞行,塊檔太大略過並計數;事件帳上層是連結時讀也不讀、回 2;`--repo` 給子目錄時當成那個 repo。上限數字與理由在 [[Systems/lumos事件帳]]。
- `--prune --days N` 例外會刪檔(N 是 1 到 36500 的半形整數,否則回 2 不刪;下限 1 就是最近 24 小時不刪的保護;另驗路徑與 worktree 登記),它的規矩寫在 [[Systems/lumos事件帳]]。測試:`t_events_reader_merges_chunks`、`t_events_reader_no_ledger`、`t_events_reader_from_worktree`、`t_events_prune_only_old_sessions`、`t_events_prune_edge_cases`、`t_events_prune_hardening`、`t_events_r3_hostile_output`、`t_events_r3_path_trust`。

## lumos rejections(2026-10-08,[[Projects/否決提案收齊查重_計劃]])

WHY:舊否決清單只收寫成結構的四種(WHY 行的不選、被翻案的決策、內文寫不做/停案/否決/不採的有效決策、作廢或否決的整篇),整張印給代理讀、由它按概念比對,工具不判新提案撞不撞 [出處:Projects/否決提案收齊查重_計劃] [因:零依賴下工具只能比字串,而概念相同、用詞不同正是設計審開案列近名節點接不住的情形] [不選:收計劃裡的「不做」小節(多半是這一版的範圍刀,約 350 條會淹掉清單)] [不選:另開否決資料夾(圖譜已有不選欄位與決策欄位,另開就是第二本帳)]
- 被翻案的決策跟 `lumos decisions --superseded` 共用 `_superseded_decisions`;那支的輸出格式由 `t_decisions_superseded_output_unchanged` 釘住。被翻案的決策即使內文寫不做,也只算一次翻案。
- 整篇只收 project 的 superseded、system 的 superseded/rejected 與 issue 的 wontfix(值都取自 `_STATUS_ENUM`,`t_rejections_retired_statuses_in_enum` 釘住);作廢的驗證紀錄不算否決提案,不收。
- 摘要的 WHY 走 `_slot_summary_entries`;正文的 WHY 行也走 `SYMBOL_RE`,只多剝列表項記號 `- `;同一篇內容一樣的只留一筆(去重前每欄先轉字串,決策欄位可能是區塊清單)。
- 有效決策只看前 120 字:全形引號裡的引述先用 `_drift_mask_quotes` 遮掉再切;用 `_NS_NEG_SEG_CUT_RE` 切子句,同一子句推翻/翻案寫在不做之前的不算(那是在推翻舊否決),別句的停案照算。
- `--json` 頂層是 `{"total", "results"}`,每條的來源欄叫 `node`、帶 .md,同 query、search;被翻案決策的 `context` 是推翻它的決策編號(區塊清單用逗號接),沒寫或空鍵是 null。
- 測試:`t_rejections_collects_sources`、`t_rejections_json_and_empty`、`t_rejections_retired_statuses_in_enum`。

## 指令說明表重名(2026-10-11)

- PITFALL:`lumos loop list --help` 印出 guard list 的說明 [出處:Projects/世界解重新註解2026-10_九類之外_調研 核對] [根因:說明對照表有兩個叫 list 的鍵,Python 字典後寫的蓋掉先寫的] [修法:重名的子指令改用「上層 子指令」當鍵,查表本來就先查這種鍵] [test:t_help_when_no_duplicate_keys](補:光禿的 list 鍵其實也被第三個同名子指令 decision-refs list 拿去當說明,拆鍵時要替每個同名子指令各補一條,`t_every_subcommand_has_when` 會抓漏)

## 防護狀態在附加工作樹裡不再誤報(2026-10-13)

WHY:`lumos enforcement` 在附加工作樹裡認得「core.hooksPath 指向同一個 repo 另一個工作目錄的 scripts/hooks」:生效的那份在、可執行就算 active,說明寫出生效的是哪一份;本工作目錄的同名 hook 跟生效那份內容不同就列 degraded(推送時跑的不是這份),本工作目錄沒有同名 hook 照樣 active(推送本來就跑生效那份),讀不到本工作目錄那份列 degraded 並講讀不到;「另一個工作目錄」要是那個工作目錄的根(--show-toplevel),指向 repo 內子資料夾的 scripts/hooks 不算;git 呼叫走 _lens_git、每次 3 秒,同進場時的預算 [出處:2026-10-13 世界解重新註解待實機確認的一條,實機確認後修] [因:core.hooksPath 存在所有工作樹共用的設定裡,原本只認「指向自己」,每個附加工作樹都把每次推送都在跑的兩道 git 閘印成 inactive,真掉了也沒訊號] [不選:直接放寬 _hooks_path_is_ours——拆除(deinit/teardown)共用它,放寬會讓工作樹裡的拆除去動主工作目錄的設定] [test:t_hooks_path_sibling_worktree]

## lint 的待決問題規則(2026-10-12,[[Projects/待決問題改存開頭欄位_計劃]])

- `_lint_new_rules` 多一條 `_nl_rule_pending_questions`(擋不擋照 note_lint.gate):開頭欄位 `pending_questions` 讀不懂逐處報檔案行號與該怎麼改;讀得懂時查必附、決策連結(格式、存在、沒作廢)、已驗的測試名在本篇驗收條款定義行的 `[test:]` 裡(不建平台測試索引;比法跟條款綁定同一套平台前綴規則 `resolve_test_refs`,單平台專案不切前綴)、不可逆不得自答、阻塞不得延後。[test:t_qfm_lint_attachments]
- 狀態是「交給AI」的題,健檢跟寫入指令問同一支規則,手改出來的也講得出是哪一題、違反哪一條;規則的家在 [[Systems/lumos-cli-write]]([[Projects/交給AI決定的回答_計劃]])。[test:t_handed_hand_edited]
- 讀不懂時 lint 逐處報檔案行號(每一種寫法各自一條斷言)。[test:t_qfm_strict_parse_fail_closed]
- 文法寫死在這個欄位專用的 `_pq_scan`(題目 2 格 `- id:`、鍵 4 格、值只收 `_yaml_quote` 寫得出的三種、拼錯的欄位名也擋;不掛在 `parse_decisions` 底下,決策清單的文法不同),規格閘、lint、`pitfalls --stage`、兩支寫入指令都呼叫同一支 `pq_parse`。已驗的測試名照條款綁定那一套平台前綴規則比(`resolve_test_refs`)。同一次判定裡每篇的決策只解析一次。

## security list 的 schema v2 與格子(2026-10-20,[[Projects/安全主張驗收閘_計劃]]〈一〉、[[Projects/資安風險提問分階段_計劃]])

- 雙讀:每一塊圍欄照自己的 `schema_version`(1 或 2)讀,同一庫可混用;v2 多認 `considerations`(頂層)、inventory 的 `actors` 與 surfaces 的 `kind`、`actor_ids`、`boundary_crossed`、controls 的 `threat_categories`、`actor_ids`、`threat_table_version`、`question_refs`,證據種類擴成十一種、例外多 `compensating` 與 `covers_kinds`;v1 塊出現 v2 鍵照舊是未列出的欄位。缺 `threat_categories` 的護欄(含 v1)列 `missing_field`。
- 護欄的 `assets`、`surfaces` 放行保留字面值 `@repo`(整個部署單位);其他 `@` 開頭照舊 reference_error。
- coverage 多三區:`cells`(入口 × 資產 × 類別,三類再乘角色;類別表在 [[Systems/資安威脅類別表]])、`cell_errors`(格子層錯誤,不進 errors、不改退出碼)、`applicability_pending_cells`。security list 不驗章(維持不執行程序):有 considerations 的格子標 `considered_unverified:<outcome>`;算不算數由 [[Systems/安全證據閘]] 驗核可鏈後判。讀取不完整或沒有有效 inventory 時 cells 整區 unknown;格子數超過 100000 只給計數。
- 文字輸出預設只印各狀態格子數與 open 格,`--all` 逐格;`--questions [--plan <計劃>] [--limit N]` 依 open 格輸出候選題(帶 `[cell:<id>]`、尾端附安全失敗附問;`--plan` 已有同一個 cell id 的不再輸出),只輸出不寫檔。
- 共用讀法:`_secinv_report(vault)`(security list、spec-gate 與專案檢查總表數護欄條數時共用);`_secinv_blocks` 的圍欄標記參數化(證據圍欄 `lumos-evidence-v1` 同一支邊界判定);待決問題連結的節點解析抽成 `_pq_node_target`(決策連結與護欄的 question_refs 共用)。綁的測試在 `t_seccell_*` 與 `t_secev_s46_v1_v2_mixed`。

## 接手視圖認得的路徑開頭(2026-12-17,[[Projects/路徑開頭與測試對應跟著模組走_計劃]])

接手視圖抽「計劃點名的程式檔」時,認得的開頭跟設計審鏡頭用同一份清單(固定六種加專案根第一層的資料夾),所以多模組專案裡 `core/…`、`feature/login/…` 底下的檔也列得出來。反引號裡形狀像檔案路徑、開頭卻認不得的,在檔案清單後面另印一行,JSON 多一欄 `unknown_prefix_files`。清單怎麼來、哪些不列、每行的字數上限,主說明在 [[Systems/派工鏡頭]],這裡不重講。

## 健檢的「Android 測試設定」段(2026-12-19,[[Projects/初始化列出模組與多模組設定寫法_計劃]])

健檢多一段軟提醒(段號 S23,不擋、不算進問題數、不寫帳),只在專案宣告了 Kotlin、Java 測試平台時才查。它收的是「設定寫了但很可能沒寫完」的四種:模組指令表有錯、指令還留著初始化骨架的佔位字、指令以 `./gradlew` 開頭而平台根底下沒有 `gradlew`、有兩個以上有單元測試資料夾的模組沒列進模組指令表。

幾個程式看不出理由的選擇:

- **判「有沒有宣告這兩種平台」不看載入結果**:設定檔是壞 JSON 或 profile 名字打錯時,載入會安靜退回 C# 預設,看起來像沒宣告;照那個判會替一份沒讀到的設定印「不適用」。改問專門回答「宣告成不成立」的那一支,讀不了或宣告不成立時印「這段沒查」(設計審第二輪兩席點到)。
- **只放別的設定、沒寫測試平台的設定檔算「不適用」**,不算宣告不成立:這種專案工具本來就照預設走,不是寫錯(第二輪鏡像核對抓到會誤報)。
- **「平台根沒有 gradlew」只認最單純的 `./gradlew` 開頭**,刻意不共用工具拆指令的那一套:那一套會認出 `cd android && ./gradlew …` 後半段的 `./gradlew`,而那一段的執行位置已經不是平台根,拿來判會誤報。先 `cd`、帶路徑、帶 `-p` 的寫法都能跑,不判。
- **「多個模組沒列進表」是推測**:工具不知道那些模組的測試會不會被用到。專案確定只測一個模組時這一行會一直在,沒有關掉的寫法;只剩一個沒列時不印(那一個可以就是預設指令服務的模組)。回頭條件寫在計劃的〈實務隱患〉。
- **不擋**:佔位字在真的要跑殺傷力驗證時已有事前檢查擋,表有錯在載入時與各道閘都會講;另外兩種是從設定字面推的,擋會誤傷。
- 行的順序先照種類(表有錯、佔位字、gradlew、沒列進表)再照平台名:一段預設只印三行,先看到的要是最確定的。
