severity: major

## F1 長檔名縮短後藏住了 NUL,壞掉的壓縮檔變成「沒掃」且無法放行
severity: major
blocking: 是
引句:「return f"{name[:NAME_SHOW // 2]}…{hashlib.sha256(name.encode('utf-8', 'surrogateescape')).hexdigest()[:16]}…{name[-NAME_SHOW // 4:]}"」
歸因:有證據的修復回歸。兩版對同一個倉庫跑 `lumos secret-scan`,修前是可放行的命中,修後是「沒掃」。
依據: repro: 在臨時倉庫提交一支 PAX tar,唯一項目的 pax `path` = `"a"*600 + "\0" + "b"*400`,然後跑 `python3.14 <修後或修前>/scripts/lumos secret-scan --diff HEAD~1..HEAD --repo <臨時倉庫>`
```
修後(0aff1f393):
擋下:秘密掃描——沒掃:探針與要看的內容寫不進一次性倉庫(git fast-import 失敗(128))。… 處理:看暫存資料夾能不能寫、磁碟滿了沒有、記憶體夠不夠
  (出路只有整道略過或改 warn,沒有 lint-waive)

修前(c43307b1f):
  - a.tar 整支檔 [lumos-unscannable-archive] 提交 0aa29f7d 裡面有壞掉的檔名;指紋 secret:ed15:3a8e:70f0:23a3
      lumos lint-waive secret:ed15:3a8e:70f0:23a3 --rule lumos-unscannable-archive --file a.tar --note "<為什麼放行>"
```
- **原因**:`_store` 用 `"\0" in name` 擋壞檔名,但現在傳進來的 `name` 是 `_shown` 縮短過的,中間那段的 NUL 被省掉了。
- **後果**:完整的 `rel` 仍帶著 NUL,經 `tree_path`(保留最後 800 位元組)寫進 fast-import,git 以 128 失敗。
- **違反的行為**:檔案本身壞掉,卻被說成磁碟或記憶體問題,而且永遠擋下、不能逐筆放行。這正是修補第 4 項要消掉的情形。
- **輕重說明**:只有刻意做出來的 tar 才會觸發(zip 會在 NUL 處截掉檔名,碰不到),實務機率極低。照「做出錯的行為」的定義標 major,要降級由你裁。
- **修法**:在 `_inner` 裡對原始的 `name` 先查 NUL,再縮短。

## F2 檔名長度上限漏掉 gz、xz 那一層
severity: minor
blocking: 否
引句:「full = f"{label}!{_shown(name)}"」
歸因:有證據的原有漏查(修補第 10 項沒修完整)。直接呼叫兩版的 `unpack`,輸入是 tar 裡一支名為 `"d"*100000+".gz"` 的 gz:修前回報名 200,010 字,修後仍有 100,775 字。
依據: file: `scripts/leak_scan_guard.py:163`
- `_store` 遞迴時傳的是 `rel.rsplit("/", 1)[-1]`,也就是沒縮短過的原名。
- `open` 的 gz、xz 分支再把它接成 `f"{label}!{_bare(base)}"`,中間沒有經過 `_shown`。
- 這支裡面有命中時,擋下訊息和放行指令會印出十萬字以上;pax 名稱接近 1 MiB 時,放行指令會超過系統的參數長度上限。

## F3 長檔名測試寫了「照著放行真的放得掉」,但沒有測
severity: minor
blocking: 否
引句:「三萬字的名字 → 命中照報、那一行與放行指令不超過幾千字、照著放行真的放得掉」
歸因:未判定(這次新增的測試)。
依據: file: `scripts/lumos_tests/test_secret_scan_archive.py:1`(函式 `t_secret_scan_archive_long_names`)
- 函式最後只檢查指紋不同、最長行少於三千字,沒有呼叫 `_ss_waive`,也沒有重跑。
- 如果縮短後的名稱讓放行失效,這支照樣綠。

## 證據包
誤報: Edef9b72d44df, E46e3d2635e96, E504761dadf81, E3fb9f52753d7, Ed32a372287b7, Ef16095c12fb9, Eca7caeab1070, E47f12d3812c9, Edf397c39a6cf, Eb7fce258de7f, E1ae4a2be9751, E568df5d6c25a, Ed93ba90fb3ad 理由:指到的行不是函式呼叫而非開檔,就是用 `with` 收檔;唯一沒用 `with` 的批次檔由 `_flush` 或 `close` 收掉。

誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176 理由:這些是棧別提問,這次修補沒有新增協程、平行或外呼,記憶體面的問題沒超出上面三條。

## 固定席筆記與角色鏡頭
- **固定席**:search、guard kill、design-loop、bound-tests、測試假綠這幾篇的合約,修補沒有碰到對應的程式路徑。secret-scan 節點的「打不開當命中、可放行」只有 F1 那個輸入破壞。
- **be-api-compat**:`--json` 的欄位形狀沒變。超過 1,000 字的壓縮檔內檔名,指紋會跟修前不同。
- **be-authz**:沒有端點,不適用。
- **新增殘留**:派工資料說算不出來,我也沒有另外翻帳本核對。

## 驗過什麼、沒驗什麼
- **分批(第 1 項)**:用真的 gitleaks、把每批行數上限調成 200,改同一支含舊假私鑰的檔四次。修前誤報 1 筆,修後乾淨,確認修好。
- **例外分流(第 4 項)**:對 zip、tar、gz、xz 隨機改壞位元組約 40 萬次(記憶體檔與實體檔各半),沒有任何例外漏出 `Unscannable`。
- **tar 讀取限制(第 3 項)**:5 MiB 的一般成員照常打開。
- **只讀程式、沒實跑**:`is_archive` 同表判種類、`tool_env` 分離、共用取路徑函式、合併寫入失敗訊息、符號連結補讀。這幾處沒找到會出錯的輸入。
- **沒跑的**:repo 的任何測試函式。淺複製、備用物件庫、相對路徑的組合也沒有實驗。
- **順帶一提**:`_found` 裡的 `_read_links` 排在 `self.hits += hits` 之前,它逾時時那批合併命中不會被列出。整次仍判沒掃,不會說成乾淨,所以沒立成發現。

我的臨時目錄已用指定的字面指令刪除。

模型:claude-sonnet-5-6。總結:分批誤報確實修好;檔名縮短帶進一個回歸(F1),gz、xz 層的長度上限沒修到(F2)。
