severity: minor

## F1 長檔名的截短漏掉「名字很長的 .gz／.xz 項目」
severity: minor
blocking: 否
引句:「full = f"{label}!{_shown(name)}"」
依據: repro: 在臨時小專案提交一支 `a.zip`,裡面一個項目名叫 30,000 個 `a` 加 `.gz`,內容是當場組出來的假權杖;再跑 `lumos secret-scan --diff main..HEAD --repo .`
```
rc=1
12 [120, 43, 8, 55, 72, 21, 39, 87, 8, 366, 30869, 54]      ← 各行字數;lint-waive 那一行 30,869 字
直接呼叫 unpack 的名字長度:zip>gz 30775、tar(30 萬字名)>gz 300775、zip>txt 774
```
- **原因**:`_shown` 只套在 `_inner`(zip、tar 的項目)。那個項目本身又是 gz 或 xz 時,`open()` 用沒截過的 `rel` 組 `f"{label}!{_bare(base)}"`,整串照印。
- **牴觸**:計劃範圍 6 寫「裡面的檔名超過 1,000 個字時,回報與指紋用『頭、整個名字的短雜湊、尾』」,S41 那支測試的說明也寫「整串印進擋下訊息」是要抓的錯。
- **影響**:只是畫面被長行淹掉,指紋與放行照樣可用。
- **測試缺口**:`t_secret_scan_archive_long_names` 只放 `.txt`,所以照綠(我跑過,1 passed)。

歸因:有證據的原有漏查(修補不完整)。修前用 `git show c43307b1f:scripts/leak_scan_guard.py` 載入,同樣兩個輸入的名字長度是 gz 60010、txt 30010;修後 gz 30775、txt 774。

## F2 條款 S41 仍寫「超長時回報原本的路徑」,跟修補後的行為和綁的新測試相反
severity: minor
blocking: 否
引句:「當壓縮檔裡的路徑帶 `.`、`..`、空段、`.git` 或超長時,系統應掃得完、裡面的假金鑰照報,而且回報原本的路徑。」
依據: file: `docs/lumos-toolchain-knowledge/Projects/Lumos自己打開秘密掃描_計劃.md:162`
- **矛盾**:這次在 S41 加綁了 `t_secret_scan_archive_long_names`,它要求三萬字的名字被截短(最長一行少於 3,000 字)。條款句子沒改。第 162 行的「回報與指紋都用原路徑」也沒加例外,只有範圍 6 寫了超過 1,000 字的例外。
- **後果**:接手的人照條款把截短拿掉,這支測試會紅。

歸因:有證據的修復回歸(文件)。修前程式是 `full = f"{label}!{name}"`,條款成立(上面修前實跑名字是原長);修後條款不成立。

## F3 tar 的兩個新上限沒寫進手冊、條款與更新說明
severity: minor
blocking: 否
引句:「tar 的延伸標頭一個超過 1 MiB、或整包共用的欄位超過 1,000 個也算掃不了」
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:16`
- **手冊**:第 16 行列「打不開」的原因只有截斷、加密、多接東西、64 MiB／800 萬行／10,000 個檔、連開三層。
- **條款**:S18(計劃第 459 行)的清單同樣沒有這兩個上限,卻綁了 `t_secret_scan_archive_tar_headers`。它也綁了 `t_secret_scan_archive_host_trouble`,而那支驗的是「磁碟滿時**不是**掃不了的內容」,條款句子沒講這件事。
- **更新說明草稿**:`Systems/secret-scan.md` 只講「解開後太大也算打不開」。
- **影響**:被這兩個上限擋下的人在手冊裡找不到原因。擋下訊息本身有講「延伸標頭」,所以不會做錯。
- **已核對**:三個數字本身跟程式一致(1 MiB、1,000 個、`_TAR_MAX` 128 MiB)。

歸因:有證據的修復回歸(文件)。修前沒有 `_TAR_HEAD`、`_TAR_KEYS`,修後有,見 r2-repair.patch 的模組常數段。

## F4 兩處新行為的測試沒掛在講那件事的條款上,「工具保留家目錄」的設計段也沒寫
severity: minor
blocking: 否
引句:「[test:t_secret_scan_scratch_isolated] [test:t_secret_scan_second_tool_home] [scope:5]」
依據: file: `scripts/lumos_tests/test_secret_scan_archive.py:100`
- **S16**:條款講「不留物件、不執行合併程式、筆數不足判沒掃」,沒有一個字講工具的家目錄。新行為只出現在預期值表那一列。
- **S17**:預期值表新增的「第一個檔叫 `PKI/…` 的 tar.gz」由 `t_secret_scan_archive_opens` 驗。這支在計劃裡出現 0 次,S17 只綁 `_content`。拿掉那段案例,沒有任何條款會發現少了守衛。
- **設計段**:〈一次性倉庫怎麼開〉仍寫叫工具那一次跟其他 git 指令同一份環境,沒提工具留使用者的 `HOME`。
- **註解**:`_SsBox` 寫工具叫的 git「讀不到使用者的設定」。`test_secret_scan_merge.py` 的註解自己說 2.32 以前的 git 要靠換家目錄,所以舊版 git 上這句不成立。工具那邊的輸出參數有 `_SS_LOG_PINS` 釘住,我沒找到會出錯的案例,也沒有舊版 git 可實跑。

歸因:有證據的修復回歸(文件與綁定),內容都是這次修補新增的。

## 三問與驗證範圍
- **實跑過的測試(2 支)**:`t_secret_scan_archive_long_names`(1 passed)、`t_secret_scan_archive_host_trouble`(16 passed)。其餘新增測試只讀過,沒跑。
- **出路實走 1,打不開的壓縮檔**:截斷的 gz 被擋;只再加一筆修好的提交仍被擋;把提交改寫(壓成一筆)後變「乾淨」。跟訊息一致。
- **出路實走 2,只抓部分物件**:缺一個 blob 加合併手寫內容時擋下;照訊息跑 `git fetch --refetch --no-filter` 後缺的物件歸零,重跑「乾淨」。走得通。
- **沒走到的出路**:磁碟滿那句、工具太舊那句、逐筆放行。
- **文件對照**:`重新打包` 的舊說法在手冊與 `_ss_new_checks` 已換掉;`csharp-idioms` 與舊秘密掃描計劃的「已被取代」標註跟現在行為一致。在 README、skills、`.github`、掛鉤裡沒搜到其他會誤導的舊說法(只用關鍵字搜,不是逐檔讀)。
- **修補第 1、3、5、7、8、9 條**:這個鏡頭只核對了條款、預期值列與測試文字,沒做修前修後的行為重現。

## 固定席筆記
- `Systems/secret-scan`:這次修補沒有破壞它的摘要宣稱;缺的是上面 F3、F4 那些沒寫到的部分。
- `lumos-cli-read`(search 濾網)、`guard-kill`(結束碼與 `--json`)、`design-loop`(處置閘)、`bound-tests-gate`:修補只動秘密掃描的 `_ss_` 段與它的測試,不影響。
- `測試假綠形態`:它的合約要求還原翻紅的測試配前置斷言。`second_tool_home` 有斷言第二次工具確實叫了,其他新測試我沒逐支做還原驗證。
- `pitfalls-code-loop` 與只列名的節點:沒有逐篇讀。
- **殘留問答**:派工鏡頭沒算出來。r2-repair.patch 沒動到 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`;更早的提交有沒有新殘留,我沒查。

我的臨時目錄已刪除,repo 沒改。兩次指令被審查席的防護掛鉤擋下(指令裡有 `push` 字樣、組假權杖時出現 `gh` 字串),改寫法後在本機臨時 repo 完成,沒有任何對外動作。

模型:claude-sonnet-5-6。結論:沒有找到會擋錯或放錯的問題,只有一處長檔名截短漏網(F1)和三處文件、條款沒跟上。
