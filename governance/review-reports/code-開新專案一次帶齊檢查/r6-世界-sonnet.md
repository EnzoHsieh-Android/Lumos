severity: major

### F1 秘密掃描:工具照副檔名整檔略過,帳上仍寫全部查完

severity: major
blocking: 是
歸因:有證據的原有漏查(略過行為是工具原有的;這次修補新增「改檔名混不進來」的宣稱,並讓帳寫 0)
引句:「★看內容不看副檔名★,改個檔名混不進來」

依據:
- gitleaks 預設設定 https://raw.githubusercontent.com/gitleaks/gitleaks/master/config/gitleaks.toml 的全域 allowlist `paths` 含:
  - `(?i)\.(?:bmp|gif|jpe?g|png|svg|tiff?)$`
  - `(?i)\.(?:docx?|xlsx?|pdf|bin|socket|vsidx|v2|suo|wsuo|.dll|pdb|exe|gltf)$`
  - 同一清單另有字型副檔名、`node_modules` 與鎖定檔等路徑。
- 本機用 gitleaks 8.30.1 重現:
  1. 暫存 repo 開 `secret_scan.gate=block`。
  2. 提交 `creds.pdf`、`creds.bin`、`creds.png`,內容都是一行純文字的假 GitHub 權杖。
  3. `lumos secret-scan --diff` 印「秘密掃描:乾淨」,`--json` 的 unseen 全是 0。
  4. 治理帳寫 `"kind": "passed" … "undecided": 0`。
  5. 同一內容改名 `creds.txt` 立刻命中 `github-pat`。另提交只含權杖的 `logo.svg`,一樣是 0 命中、unseen 全 0。

影響:這些檔沒有 NUL,不進 `_ss_nul_undone`,總表會把沒看過的東西打成「已生效」。修法方向二選一:讓工具不套路徑略過;或自己拿同一份路徑規則比對,被略過又不是開頭位元組認得的圖片或字型,就計入 undecided。

### F2 字型簽章 00 01 00 00 會把 Access 資料庫認成字型

severity: minor
blocking: 否
歸因:有證據的原有漏查(舊版所有含 NUL 的檔都不計;這次要把資料庫類計入,但漏了這一種)
引句:「_SS_MEDIA_HEADS = (b"\x89PNG\r\n", b"\xff\xd8\xff", b"GIF87a"」

依據:
- WHATWG https://mimesniff.spec.whatwg.org/ 把 `00 01 00 00` 列為 `font/ttf`。
- libmagic https://raw.githubusercontent.com/file/file/master/magic/Magdir/fonts 對同一簽章註明「# GRR: below test is too general」,並另外檢查表數與表名。
- libmagic https://raw.githubusercontent.com/file/file/master/magic/Magdir/database 用第 4 個位元組起的 `Standard Jet DB`、`Standard ACE DB` 認 Microsoft Access Database。這兩種檔的開頭同樣是 `00 01 00 00`。

重現:內容是 `\0\1\0\0Standard Jet DB\0Password=hunter2\0` 的 `app.mdb`,`file` 判成 Microsoft Access Database,`_ss_nul_undone` 回 0,也就是被當固定盲點。Access 檔常放帳密與連線字串。

修法方向:`00 01 00 00` 開頭、而第 4 個位元組起是 `Standard ` 的,不算字型。

其餘簽章逐條對過 WHATWG 表:ICO、GIF87a/89a、JPEG、wOFF、wOF2、OTTO、ttcf 一致。PNG 只比前 6 個位元組(規格是 8 個),WEBP 只比 `RIFF????WEBP`(規格多一個 `VP`),兩者我沒找到會誤認的實例。

### F3 合併逐筆檢查的 5 秒不是真的上限

severity: minor
blocking: 否
歸因:未判定(新碼的宣稱與行為不一致,沒有造出慢案例實測)
引句:「合計最多花 _SS_MERGE_SECS 秒,來不及看的算判不出。」

依據:
- 程式 `_ss_merges_undone` 只在每筆開始前看 `time.monotonic() >= end`。
- 裡面呼叫的 `_nodehome_merge_own_changes` 沒拿到剩餘時間:`_nodehome_git` 預設每次 20 秒,`_nodehome_cat_blobs` 預設 60 秒。
- git 文件 https://git-scm.com/docs/git-log 說 remerge 是「Remerge two-parent merge commits to create a temporary tree object」,也就是要重做一次合併,大合併的單筆成本沒有上界。

後果只是推送變慢,不會造成假通過。

### 對四點的對照結論

1. **共同出口加計數**:方向合理。業界的同類坑是「略過被回報成成功」,GitHub 文件對條件略過的工作寫的是 The job reports "Success"(https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)。本修補用「認得的狀態才算查完」避開了它。F1 是同一類坑的另一個入口:工具自己安靜略過,沒有任何句子可以走那個出口。
2. **照開頭位元組認圖片與字型**:方向對,缺口是 F1 與 F2。`_SS_LOG_PINS` 已釘 `--text`,`.gitattributes` 標 binary 不是缺口。
3. **合併提交**:方向對。
   - git 文件寫明「merge commits will not show a diff」。
   - `--cc` 的 dense-combined 會略掉「the merge result picks one of them without modification」的區塊,所以用 remerge-diff 比 `--cc` 合適。
   - remerge 只處理兩個上一版,章魚合併算判不出,處理正確。
   - 文件另警告 remerge 的輸出「is subject to change」。這裡只取 `--name-status`,風險小。
   - 二進位衝突挑一邊時仍會列在 remerge-diff 裡(實測),之後因含 NUL 算成判不出,偏保守。
4. **環境變數略過留一筆**:方向對,沒有發現缺陷。這一點我沒找到專講這種做法的一手規格,只做了程式閱讀。

### 建議(不算 finding)

- BMP、TIFF、CUR、HEIC、AVIF 不在簽章表裡,含這類檔的推送會退回「還沒驗到」。這是偏保守的方向,可視需要補。
- F1 修好後,可加一支測試:純文字權杖放在 `.svg` 或 `.bin` 時,帳上的 undecided 不得為 0。

暫存目錄已刪,repo 沒有改動。開工時就有的 `cap-retro.json` 未提交修改不是我造成的。沒有跑測試,也沒讀別席報告。

Sources:
- [WHATWG MIME Sniffing](https://mimesniff.spec.whatwg.org/)
- [git-log 文件](https://git-scm.com/docs/git-log)
- [gitleaks.toml](https://raw.githubusercontent.com/gitleaks/gitleaks/master/config/gitleaks.toml)
- [gitleaks README](https://raw.githubusercontent.com/gitleaks/gitleaks/master/README.md)
- [file: Magdir/fonts](https://raw.githubusercontent.com/file/file/master/magic/Magdir/fonts)
- [file: Magdir/database](https://raw.githubusercontent.com/file/file/master/magic/Magdir/database)
- [GitHub required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)
