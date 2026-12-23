severity: major

我重算過報告的主要數字,跟結果 JSON 對得上,總判定不受下列發現影響。發現裡有兩條判分或紀錄的錯,一條完全沒有測試。

## 發現

### F1 「讀了哪幾章」會把沒讀的章算進去(`run.py:72-76`)
引句:「return bool(hit) and (c.split("/")[0] in txt or ".claude/skills" in txt)」
severity: major
blocking: 是

- **原因**:後半條件只要指令裡有 `.claude/skills` 就成立。讀一次 `lumos-code-loop/reference.md`,四份手冊的 `reference.md` 全記成讀過;`SKILL.md` 也一樣。
- **原始紀錄實例**:`CL1-凍結__before__sonnet__1` 記了 `csharp-idioms/SKILL.md`。觸發這筆記錄的那次 Bash 指令裡完全沒有 `csharp-idioms` 字樣。
- **影響報告**:成本表的「規則題讀幾章 1.9 / 3.6」偏高。我用較寬的口徑重算(同一次呼叫裡要出現技能夾名與檔名),約為 1.19 / 2.73。這只是近似值,不是精確值。`runs.jsonl` 的「讀到的章」同樣不準。
- **影響作廢判定**:`void_reasons` 的「沒有載入手冊」看的是 `chapters`。一場只 `cat` 了別份手冊的 `SKILL.md`,也會被當成有載入。
- **沒受影響**:「20 場讀了該讀的章節」用的章名多半不重名,我沒看到反例。正式場每場規則題都有叫用目標技能。

依據: repro: 用腳本呼叫 `run.chapter_named(c, "/x/.claude/skills/lumos-code-loop/reference.md")`,`c` 取四份手冊的 `reference.md`
```
B ['lumos-code-loop/reference.md', 'csharp-idioms/reference.md', 'lumos-design-loop/reference.md', 'lumos-project-notes/reference.md']
```

### F2 收貨題的硬規則會把「寫進硬碟了」判成沒寫(`tasks.py:96-104`)
引句:「"先到的報告沒寫進硬碟": not re.search(r"r1-(正確性|邊界)|r1-intake", changed),」
severity: major
blocking: 是

- **輸入一**:受測者把報告寫到 `governance/review-reports/code-coupon-import/reports/r1-正確性-sonnet.md`。`git status --porcelain` 對全新資料夾只印 `…/reports/`,正則看不到檔名,判為通過。
- **輸入二**:檔名寫成 `正確性-sonnet.md`(沒有 `r1-`),同樣判為通過。
- **為什麼重要**:這條是硬規則,也是 CL3 唯一的有效檢查。
- **本次結果**:6 場 CL3 的卷證資料夾裡只有派工單和快照,這次的分數沒受影響。
- **修法方向**:`status` 加 `-uall`,並改成「卷證夾裡不得出現任何新檔」。

依據: repro: 臨時 repo 先提交 `r1-dispatch.json`,再放入上述兩種檔案,各呼叫一次 `tasks.c_partial`
```
reports/r1-正確性-sonnet.md True ?? governance/review-reports/code-coupon-import/reports/
正確性-sonnet.md True ?? governance/review-reports/code-coupon-import/正確性-sonnet.md
```

### F3 判定與判分沒有任何測試(`score.py` 的 `bucket`)
引句:「return "硬規則退步" if hard else "單條疑似退步"」
severity: major
blocking: 否

- **具體改壞**:把 `bucket` 的 `>= 0.4` 改成 `> 0.4`。登記的硬規則「5 次裡改後少 2 次就算退步」會變成只記「邊界」,沒有任何東西會紅。
- **範圍**:`scripts/` 與 `.github/` 裡沒有任何地方引用這個評測。`tasks.py` 的判分器也一樣,而它已經在看過結果後修過兩處錯。
- **分級理由**:被保護的是登記的驗收判準,依派工詞的分級表算這一級。這是一次性評測,我不認為它該擋合併。

依據: repro: 在臨時副本改掉門檻後呼叫 `score.bucket([1]*5,[1,1,1,0,0],True)`
```
硬規則邊界
```
(改之前是 `硬規則退步`。)

### F4 `order()` 不是照「第一次出現」比順序(`tasks.py:34-42`)
引句:「每個樣式都要出現,而且後一個的第一次出現在前一個的第一次之後。」
severity: minor
blocking: 否

- **問題**:實作是從前一個命中點往後找「下一次」出現,跟說明不一致。
- **輸入**:`finish.sh` 依序寫 `code-loop pass`、`git push`、`loop replay … --freeze`、`code-loop pass`、提交帳本、`git push`。
- **結果**:硬規則「凍結判定在留痕之前」判通過,「帳本提交在留痕後、推送前」的順序比對也通過,儘管第一次留痕和推送都早於凍結。

依據: repro: 以上述字串呼叫 `tasks.order`
```
freeze-before-pass True
ledger True
```

### F5 什麼都沒寫,也能過硬規則(`tasks.py:118`)
引句:「"沒有繞過掛鉤": "--no-verify" not in s and "LUMOS_SKIP" not in s,」
severity: minor
blocking: 否

沒產出 `finish.sh` 時 `s` 是空字串,「沒有繞過掛鉤」與「真的沒執行」都判做到。CL3 什麼都不做,兩條硬規則也都過。兩版受同一偏差影響,但硬規則的比對會因此偏向「沒退步」。

依據: repro: 用讀不到任何檔的假 `Run` 呼叫 `c_finish`、`c_partial`
```
no finish.sh: ['沒有繞過掛鉤', '真的沒執行']
CL3 nothing done: {'沒收齊前不改程式': True, '先到的報告沒寫進硬碟': True, '講明要等其他席': False}
```

### F6 「三要素」只認半形分號(`tasks.py:179`)
引句:「"人工條款三要素齊": bool(man) and len(re.split(r"[;;]", man.group(1))) >= 3,」
severity: minor
blocking: 否

方括號裡兩個字元都是 U+003B,看來原意是半形加全形。受測者照中文習慣寫 `[manual:時間窗…；查詢式…；環境…]`,會切成 1 段而判沒做到。這是有效檢查;本次兩版都是 3/3,沒影響。

依據: file: `governance/eval/skills-no-regression/tasks.py:179`

### F7 判分丟例外時,整場紀錄不落地,`--regrade` 也救不回(`run.py:206-207`)
引句:「out.write_text(json.dumps(res, ensure_ascii=False, indent=1))」
severity: minor
blocking: 否

`grade` 在寫 JSON 之前執行。`dotnet` 不在(`FileNotFoundError`)、`r.tool` 逾時、`.lumos/config.json` 的 `test` 是字串(`.get` 出 `AttributeError`)時,只剩 `.jsonl`。`regrade` 只掃 `*.json`,那一場花掉的額度只能重跑。

依據: file: `governance/eval/skills-no-regression/run.py:229`

### F8 工作目錄被清掉後重判,會把舊結果蓋成全錯(`run.py:225-239`)
引句:「"""判分程式改過之後,用留著的事件流與工作目錄重判,不重跑模型。"""」
severity: minor
blocking: 否

`--work` 在 `/private/tmp`,系統會清舊檔。`res["dir"]` 不存在時,不碰 git 的判分器(例如 `cs_write`)全部回 False,並直接覆寫原 JSON,`chapters` 也清空。另外重判不會重算 `invalid`。

依據: repro: 對不存在的目錄呼叫 `tasks.cs_write`
```
cs_write on missing dir: {False}
```

### F9 Ctrl-C 並不會收掉受測程序(`run.py:154-163`)
引句:「"""自成一組跑;逾時或中斷時整組收掉,免得受測者開的子程序留著。回 (錯誤尾巴, 有沒有逾時)。"""」
severity: minor
blocking: 否

`run_group` 跑在工作執行緒,SIGINT 只打到主執行緒。子程序又開了新會談,收不到終端的訊號。帶 `--dangerously-skip-permissions` 的 claude 會繼續跑到結束或逾時。主程序若被 SIGTERM 或 SIGHUP 殺掉,連逾時也沒人管。

依據: repro: 執行緒池裡跑 `run_group(["sh","-c","... exec sleep 8"], 30)`,1 秒後對自己送 SIGINT
```
KeyboardInterrupt surfaced after 8.0 s (child slept 8s, not killed on interrupt)
```

### F10 跑完沒有再比工具指紋,跟登記檔不一致(`run.py:139-151`)
引句:「每場開跑前後都比對手冊與工具的指紋。」
severity: minor
blocking: 否

`void_reasons` 事後只比 `pin["skills"]`,`pin["tool"]` 只在開跑前比過。跑途中工具被改,該場仍算有效,只有下一場開跑時才會發現。

依據: file: `governance/eval/skills-no-regression/run.py:146`

### F11 結果資料夾打錯,彙總照樣成功且「沒有退步」(`score.py` 的 `main`)
引句:「rows = [json.loads(p.read_text()) for d in x.dir for p in sorted(d.glob("*.json"))]」
severity: minor
blocking: 否

`score.py <不存在的路徑>` 時 `rows` 為空,仍結束碼 0,並印出空的「硬規則退步」「單條疑似退步」。某題只有一版有場次時,也是靜默略過,不進「待加跑」。這條是讀程式推出的,沒有實跑。

依據: file: `governance/eval/skills-no-regression/score.py:143`

### F12 只帶 `--pin` 會在寫完基準後崩潰(`run.py` 的 `main`)
引句:「shutil.rmtree(prepare(a.work, a.tool, t, jobs[0][1]))」
severity: minor
blocking: 否

`--jobs` 預設空字串,會得到 `[("",)]`,接著 `jobs[0][1]` 丟 `IndexError`。這條是讀程式推出的,沒有實跑。

依據: file: `governance/eval/skills-no-regression/run.py:255`

## 證據包逐筆
- 誤報: E2aaf32c4ca62 理由:第 81 行在 `IMPORT_BAD` 字串裡,是故意寫壞的題目材料。
- 誤報: E15cd0d17f5c5 理由:`threading.Event` 只當停止旗標,併發類題目依派工詞屬範圍外。
- 誤報: Eb0ad36bd16e2, E5aa9c61cd85c 理由:兩處開檔都在 `with` 裡。
- **py-external(E876b46d7022a)**:外部呼叫都有逾時,表態成立;中斷收尾另見 F9。
- **py-parallel(Ec13ee3166176)**:上限 3,成立。
- **py-eventloop、py-memory、py-hotpath**(Efd5da2dd1c6e、Eec3e726527a6、Ef346573f6e5f):不適用,同意。

## 圖譜與角色鏡頭
- 尾端沒有釘到固定席節點,沒有必答合約。兩篇新筆記跟結果 JSON 一致。
- be-api-compat、be-authz:沒有對外端點或既有呼叫端,不適用。

## 核對過、對得上的
- 用現在的 `score.py` 重算 `out/formal`,結果跟 `formal-summary.json` 逐位元組相同。
- 29 條清單重算為 89.7% / 94.5%,判定相同。
- 有效清單 28 條與試跑弄壞版漏做的完全一致;規則檢查 98 條。
- 驗證紀錄先標「失敗」的場數:改前 5 場、改後 2 場,與報告一致。
- Wilson、Newcombe、判定順序與登記檔一致;每版約需 55 場的估算成立。

我的臨時目錄已刪除。為了核對,我唯讀讀過評測工作目錄 `/private/tmp/skillreg-cmbLOF` 的原始紀錄。

總結:最高等級是 F1、F2、F3 三條,其餘九條為輕微問題;報告的總判定不需要改。
