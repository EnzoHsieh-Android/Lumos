severity: minor

我審了文件包 r2-repair-docs.patch 的每個 hunk,也對照了真檔 scripts/hooks/pre-push 和 scripts/lumos。結論是文件包沒有 major。文件、筆記和 skill 寫的行為都對得上程式。三項主要查核如下:
- 作廢標記與綁定測試名都沒問題。
- 殘留機制只剩下面兩條 minor。
- 兩步回退實驗在 scripts/lumos 留新版的前提下可重現。

### 對照程式的結果

- **握手文字**:`06-代碼審與推送.md` 和 `08-自動跑的.md` 寫的握手兩種擋下(版本對不上、lumos 跑不起來)與掛鉤輸出一致。`pre-push` 的 `_ha_ok` 判斷分出「回 0 或 2」與「其他非零」兩條,訊息各是「版本對不上」和「lumos 跑不起來」。
- **彙總文字**:「沒有簡版彙總」「推送彙總沒印出來」「沒擋下印一行」都和 `pre-push` 約 942 行起那段一致。
- **閘表**:`_PUSH_GATES` 恰好 12 道,中文名和 `06-代碼審與推送.md` 列的 12 道逐字相同。
- **知識庫判法**:`bound-tests-gate` 新 WHY 和計劃範圍 1 寫的「`docs/*-knowledge`、`docs/knowledge`、根目錄 `MOC/` 加 `Verification/` 或 `Systems/`」,等於 `_vault_in` 與 `pre-push` 486–493 行的判法。
- **指令總數**:`lumos --help` 數出來是 112,和 ARCHITECTURE.md 與 reference.md 一致,`hook-api` 也已列進 reference.md。
- **HELP_WHEN**:`push-summary` 和 `hook-api` 兩條都有登記,內容和掛鉤行為一致。

### 作廢標記與綁定

- 我逐一核對這包動到的筆記:
  - 凡是 `[test:]` 指的名字,在 `scripts/test_lumos.py` 都存在。
  - 凡是 `[test-gone:]` 指的名字,都已不在檔裡。
  - 唯一抓到 0 的是 `秘密掃描與套件弱點接進推送前_計劃.md` 裡一條以逗號串起的既有長清單,不是這次改的。
- 計劃 S1–S12 的 `spec-trace` 結果是 12 條款、懸空 0、壞名 0。
- 留痕驗過審查 S11、秘密掃描 S42 作廢後,`spec-trace` 都顯示「靠人 / 已撤除」,沒有懸空。
- 這批筆記 `lumos lint` 都是 0 問題。pitfalls-code-loop 有一個 `[until:2026-12-15]` 過期警告,不在這次改動裡。

### 殘留掃描

我在 skills、README、ARCHITECTURE.md、`scripts/hooks`、`.github`、`scripts/templates` 和圖譜 Systems 掃了下列字樣,沒有漏網的現行說法:
- `pp_cl_reason`
- `pp_plain_summary`
- `簡版彙總`
- 讀 lumos 原始碼找旗標的探針
- `--keep-going` 字樣探測
- 秘密掃描、介面契約差異的註冊字樣探測

唯一還在的探針是測試執行器那三個(`--shard`、`--suite`、`--graph`),這是使用者裁定留著的,筆記有寫。

### 回退實驗

我把 `scripts/hooks/pre-push` 和 `scripts/test_lumos.py` 換回 3e2c24da3、scripts/lumos 留新版(在我的臨時 clone),結果如下:

| 指令 | 結果 |
|---|---|
| `-k push_summary` | 11 passed |
| `-k cl_reason` | 5 passed |
| `-k command_index` | 16 passed |
| `-k every_subcommand` | 1 passed |
| `-k docs_command_count` | 4 passed |
| `-k contract_diff` | 逾時被我中止,不計入 |
| `-k secret_scan` | 逾時被我中止,不計入 |
| `doctor --ci --capped` | rc 0 |

- 計劃回退節寫的 `-k prepush 698 passed` 我沒重跑。
- 回退後 `doctor` 會列 19 條「[test:] 指不到真測試」,但標明不計入問題數。
- 我模擬改到 `bound-tests-gate` 後跑 `note-shape --diff`,沒被擋(rc 0)。所以「第一步退完會被筆記形狀卡住」我沒能重現,不列為 finding。

### 發現

**1.**
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md`(patch 第 253 行附近,〈進度〉節的 context 行,這次沒標作廢)
引句:「代碼審判定的版本探測是讀檔找 `"--keep-going"` 字樣,不執行 lumos,所以不在「中斷就停」清單上」
- **失敗場景**:三個月後的人讀〈進度〉這段「第二批要沿用的細節」,會以為掛鉤還在讀 lumos 原文找 `--keep-going`。
- **跟程式對不上的地方**:這個探測已拆掉,而且 `pre-push` 現在的「中斷就停」清單有兩條 `code-loop`:`中斷就停:code-loop|代碼審判定|代碼審判定 code-loop check` 和 `中斷就停:code-loop|代碼審判定|推 tag 時的安全證據判定 ...`。
- **為何沒修**:同一份計劃的做法 3、6、回退都補了「已拆」註記,只有這一行漏了。
- **歸因**:未判定,這是修補之前就存在的漏標。我沒有分別在修前和修後版本重跑 grep 比對。

**2.**
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Issues/推送前收集第五輪放行的小缺口.md:25`(這次的 patch 沒動它,是殘留掃描時發現的)
引句:「`push-summary` 失敗時的簡版彙總把 ref 名原樣印出,沒有清 C1 控制字元與雙向覆寫、沒有截長度(資安 F1)。」
- **失敗場景**:這張 Issue 的 `status: open`,`about_code` 是空的,症狀 4 描述的 `pp_plain_summary` 已經刪掉。後面的人照它去找這個函式修 ref 名消毒,找不到,也看不出它已隨簡版彙總一起消失。
- **缺口**:計劃範圍 8 列了要同步的筆記,沒列這張 Issue。
- **歸因**:未判定,這是範圍外的漏同步。

### 圖譜鏡頭

派工詞附的「LUMOS-LENS」寫「這次沒附固定席節點(鏡頭計算超時)」,所以沒有固定席筆記可逐條答。我自己判了這次牽連的節點:

- **Systems/bound-tests-gate**:新增和改寫的 WHY 與現行掛鉤行為一致,不破壞它宣稱的合約。
- **Systems/pitfalls-code-loop**:`--push-old` 那條已改成「不再判 lumos 認不認得這個旗標」,和掛鉤現況一致。
- **殘留問答**:「這次新增的殘留」段沒有附,所以沒有問答編號或字樣被改動重問的問題可答。

總結:最高嚴重度 minor
