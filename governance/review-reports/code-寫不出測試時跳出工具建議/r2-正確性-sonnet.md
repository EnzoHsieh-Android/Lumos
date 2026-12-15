severity: minor

我逐 hunk 讀完修補差異,並對 scripts/lumos 做了實跑查證。`python3.14 scripts/test_lumos.py -k test_tools` 結果是 144 過 0 敗。我沒找到會改變 choice-kill 或 situation-rule 回傳碼、漏印既有清單、或讓例外漏出去的路徑。下面兩條 minor 都沒有造成錯誤輸出或判定改變。

## F1 建置檔清理用的註解正規式,遇到沒收尾的 `<!--` 會平方級變慢
severity: minor
blocking: 否
引句:「_TEST_TOOLS_XML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)」
file: `scripts/lumos:75606` 區段內的 `_TEST_TOOLS_XML_COMMENT_RE` 與 `_test_tools_build_clean`

失敗場景:建置檔(例如 csproj)裡有大量沒配對 `-->` 的 `<!--` 字樣,每個 `<!--` 都會掃到檔尾。我實測 `_test_tools_build_clean("<!--" * 16000)`(64,000 字元)要 4.5 秒。獨立跑同一條正規式,128,000 字元要 16 秒、256,000 字元要 65 秒。檔案上限是 512 KiB,整批 8 MiB,理論上會卡很久。

- 這種檔案不會自然出現,只有刻意造的輸入才觸發,所以只標 minor。
- 它發生在 choice-kill 印建議的路徑上,會讓該指令卡住,但不會改回傳碼。
- 歸因:有證據的修復回歸。修前版本 d9830836 沒有這段清理程式,新增的 `_test_tools_build_clean` 才有。
- 查證:修後呼叫 `_test_tools_build_clean` 實測 4.5 秒;修前版本沒有這個函式。

## F2 驗收條款 S6 與測試說明還寫「只讀到上限」,實際行為已改成「超過上限整支不讀」
severity: minor
blocking: 否
引句:「- 讀檔有上限:超過 512 KiB 的檔整支不讀(先問大小、不把內容讀進來)」
file: `docs/lumos-toolchain-knowledge/Projects/寫不出測試時跳出工具建議_計劃.md`(S6 條款句「應 只讀到上限為止不出錯」,修補沒動到這句);`scripts/test_lumos.py` 的 `t_test_tools_bounds` 說明寫「單檔超過 512 KiB → 只讀到上限」

失敗場景:一支檔超過 512 KiB 時,現在整支當讀不到,檔頭的情境字樣也認不到。修補新增的 `t_test_tools_read_limits` 已經驗了這點,但條款句和舊測試說明沒跟著改。照條款句理解的人會以為檔頭 512 KiB 內的字樣仍會被認到。

- `t_test_tools_bounds` 的「字樣在 512 KiB 之後」那條,現在不論是截斷還是整支不讀都會過,已經不能區分兩種行為。這點由 `t_test_tools_read_limits` 補上,所以是文字不一致,不是測試漏洞。
- 歸因:有證據的修復回歸(修補改了行為,文字沒跟著改)。修前 `_test_tools_blobs` 是 `buf[pos:pos + min(size, _TEST_TOOLS_MAX_BYTES)]`,修後改走 `_nodehome_cat_blobs_capped`。

## 核對本案特定鏡頭
- (a) 回傳碼與例外:
  - 兩個呼叫點(`scripts/lumos:90061`、`:96015`)都走 `_test_tools_hint_print`。
  - 環境變數判斷在 try 之外,但那個判斷不會丟例外。
  - `_test_tools_brief` 與 `_test_tools_blobs` 整段都在 `except Exception` 裡。
  - 新增的 `_nodehome_cat_blobs_capped` 失敗會回 None,`zip(ask, got or [])` 當成全部讀不到,不丟例外。
  - 相關測試 `t_test_tools_choice_kill_hint`、`t_test_tools_situation_rule_hint` 都過。
- (b) 分份平行只由主程序印一次:這次修補沒有碰到分流邏輯,`t_test_tools_choice_kill_parallel` 也過。
- (c) 「專案已經有」的誤判:
  - 整行 `//`、`#` 註解與 `<!-- -->` 已經不算。
  - 行尾註解與 `/* */` 區塊仍會被當成已經有,筆記有記這點。
  - 這次修補去掉了 Room 的 `have`,所以 Room 專案沒有方法讓 db 建議靜音。這是設計取捨,筆記有交代,我不當缺陷。
- 新舊互讀:
  - 建議表載入改成相對於 `Path(__file__).resolve().parent.parent` 找 `scripts/templates/test-tools.md`。
  - 新的 `install` 鍵,舊版 `_TEST_TOOLS_KINDS` 不認得,會整份拒讀,但建議表與 lumos 是同一批一起複製出去的(`_VENDORED_ALL` 有登記),版本錯位的情形不成立。
- 實測確認:
  - 在工具鏈自己的 repo 跑 `python3.14 scripts/lumos test-tools`,2.5 秒內正常結束、回傳碼 0。
  - `_note_template_fill(p.parent, p.name, {})` 在給定路徑時等於直接讀那支檔。
  - 授權行與開頭註解都被剝掉,測試覆蓋到。
- 圖譜鏡頭:沒收到固定席節點,我自己翻了 diff。Systems/test-tool-hints 的新增 WHY 與 `[test:t_test_tools_project_scan]`、`[test:t_test_tools_read_limits]` 的綁定都存在。沒有破壞既有合約,也沒有新增殘留決策。

## 三問
1. 原問題的修復效果:
   - 超過 512 KiB 的檔不進記憶體,有 `t_test_tools_read_limits` 的行為斷言。
   - 十二支被點名的檔只用兩批 git 讀完,有間諜計數驗證。
   - 淺層建置檔優先,有 200 支深層模組加一支版本目錄檔的案例。
   - 這三件我都用 `-k test_tools` 實跑確認為綠,沒有另外對修前版本做逐案例紅燈對照。
2. 修補處的正常、錯誤與相鄰呼叫路徑:
   - `--file`、`--stack`、不帶參數三種用法、批次讀取失敗、壞路徑,這些路徑我都核對過仍成立。
   - 唯一發現的新問題是 F1。
3. 同一案例修前修後的結果:
   - F1 在修前版本不存在,因為沒有註解清理這一步。
   - F2 修前是「讀前 512 KiB」,修後是「整支不讀」。

## 未驗範圍
- 沒有逐項對修前版本做變異對照。
- 沒有驗 Windows 路徑與非 UTF-8 檔名。
- 沒有跑不帶 `-k` 的全套測試。
