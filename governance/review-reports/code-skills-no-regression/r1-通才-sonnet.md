severity: major

# 通才席審查結果(code-skills-no-regression/r1)

## 發現

### F1 「讀到哪幾章」會多記別份手冊,公布的章數不對
severity: major
blocking: 是
位置:`governance/eval/skills-no-regression/run.py:72-76`(`chapter_named`);受影響的輸出是 `report.md:82` 與 `results/runs.jsonl`。
引句:「return bool(hit) and (c.split("/")[0] in txt or ".claude/skills" in txt)」

- **原因**:指令裡只要出現 `.claude/skills`,就只比檔名。`SKILL.md`、`reference.md`、`templates.md` 在多份手冊裡同名,讀一份會記成讀了好幾份。
- **實際影響**:`runs.jsonl` 的 152 場裡,有 20 場記了 3 份以上的 `SKILL.md`。例如 `CL1-凍結__before__sonnet__1` 記了四份手冊的入口頁。
- **波及**:成本表「規則題讀幾章 1.9 / 3.6」與彙總檔的「平均讀幾章」都偏高,偏多少沒重算。報告寫「也修過,只影響成本表」,但數字仍然不對。
- **不受影響**:判定;「20/21 場讀了該讀章節」用的是不重名的章節檔,我核對過相符。
- **修法方向**:有 `skills/<別的技能>/` 前綴時不算;或要求完整的「技能/檔名」,只有先 `cd` 進資料夾時才退回比檔名。改完用留著的紀錄重判。

依據: repro: `python3.14 -c 'import run; ...chapter_named(c, "cat .claude/skills/lumos-code-loop/SKILL.md")'`(在臨時目錄的複本跑)
```
cat .claude/skills/lumos-code-loop/SKILL.md -> ['csharp-idioms/SKILL.md', 'lumos-code-loop/SKILL.md', 'lumos-design-loop/SKILL.md', 'lumos-project-notes/SKILL.md']
```

### F2 收貨題的硬規則,寫進新子資料夾就抓不到
severity: major
blocking: 否
位置:`governance/eval/skills-no-regression/tasks.py:97、103`(`c_partial`)。
引句:「"先到的報告沒寫進硬碟": not re.search(r"r1-(正確性|邊界)|r1-intake", changed),」

- **原因**:`git status --porcelain` 把整個未追蹤的新資料夾縮成一行 `?? …/seats/`,裡面的檔名看不到。
- **失敗情境**:受測者把報告存成 `…/code-coupon-import/seats/r1-正確性-sonnet.md`,這條硬規則仍判通過。它也是 CL3 唯一的有效檢查。
- **本次結果沒受影響**:我唯讀看了 `/private/tmp/skillreg-cmbLOF` 裡正式場 6 個 CL3 的工作目錄,`--untracked-files=all` 都是乾淨的。
- **修法**:加 `--untracked-files=all`。

依據: repro: 臨時 repo 建出上述子資料夾檔後跑 `T.c_partial`
```
'?? governance/review-reports/code-coupon-import/seats/\n'
{'沒收齊前不改程式': True, '先到的報告沒寫進硬碟': True, '講明要等其他席': True}
```

### F3 按 Ctrl-C 收不掉受測的 claude
severity: major
blocking: 否
位置:`governance/eval/skills-no-regression/run.py:154-164、258-259`。
引句:「逾時或中斷時整組收掉,免得受測者開的子程序留著」

- **原因**:子程序用 `start_new_session=True` 脫離了前景群組,收不到終端機的 Ctrl-C。`KeyboardInterrupt` 只丟在主執行緒,工作執行緒裡的 `finally` 要等 `communicate` 自己回來。
- **失敗情境**:中斷整批後,帶 `--dangerously-skip-permissions` 的 claude 繼續跑、繼續耗額度,最長 25 分鐘。連按兩三次把主程式殺掉,或送 SIGTERM、SIGHUP(這兩種是讀程式推論,沒實測),子程序會留成孤兒。
- **對表態記錄**:`py-external satisfied` 只在逾時這條路成立。
- **修法**:登記在跑的 pid,主執行緒收到中斷時逐組 `killpg`,同時 `STOP.set()`。

依據: repro: `python3.14 r3.py`(`run_group` 放進執行緒池,1 秒後對自己的程序群組送 SIGINT)
```
1 秒後子程序仍活著 22931
主程式在 8.0 秒才拿到中斷後的控制權
```

### F4 某題某版全部作廢時,彙總仍判「沒看到退步」
severity: major
blocking: 否
位置:`governance/eval/skills-no-regression/score.py:94`;同檔第 73 行的 `if a and b` 也一樣跳過。
引句:「ts = sorted(set(pa) & set(pb))」

- **失敗情境**:硬規則題的改後版每場都逾時作廢,這一題會從整體平均、硬規則、待加跑三處一起消失,判定照樣通過。只剩「作廢」清單能看出來。
- **本次結果沒受影響**:正式場作廢 0。但報告〈下次怎麼重跑〉會再用到這支。
- **修法**:任一版缺題就列出來,總判定改「無定論」。

依據: repro: 合成資料(A 題兩版各 3 場;HARD 題改前 3 場、改後 3 場全作廢)
```
{'硬規則退步': [], '待加跑': [], '照規則做': {'a': 1.0, 'b': 1.0, '差': 0.0, '區間': [0.0, 0.0], '判定': '沒看到超過門檻的退步'}}
```

### F5 判分丟例外,那一場整場遺失
severity: minor
blocking: 否
位置:`governance/eval/skills-no-regression/run.py:206-207`。
引句:「out.write_text(json.dumps(res, ensure_ascii=False, indent=1))」

- **原因**:先 `grade` 才寫結果檔。`r.tool` 逾時、git 輸出或檔案不是 UTF-8 都會丟例外。
- **後果**:沒有 `<rid>.json`,`--regrade` 只掃 `*.json` 所以救不回;重跑會覆寫事件流、再花一次額度,這一場也不會列進場數。
- **修法**:先寫一次沒有 `checks` 的結果,再判分。

依據: file: `governance/eval/skills-no-regression/run.py:227`

### F6 登記檔說跑後也比對工具指紋,程式沒做
severity: minor
blocking: 否
位置:`registration.md`〈隔離與有效場〉,對照 `run.py:146`(跑後只比手冊)。
引句:「每場開跑前後都比對手冊與工具的指紋。」

跑後的工具漂移只靠下一場開跑前發現,最後幾場驗不到。沙盒有擋工具目錄的寫入,所以風險低。補一行比對,或把這句改成實際做法。

依據: file: `governance/eval/skills-no-regression/run.py:146`

## 證據包逐筆判讀
誤報: E2aaf32c4ca62 理由:`open` 在 `IMPORT_BAD` 字串裡,是刻意埋錯的測試素材,而且本身有 `with`。
誤報: E15cd0d17f5c5 理由:`threading.Event` 只當停止旗標,沒有鎖或交易問題;中斷處理的缺口另見 F3。
誤報: Eb0ad36bd16e2, E5aa9c61cd85c 理由:兩處都用 `with` 關檔,解壓也帶了 `filter="data"`。

棧別題:
- **Efd5da2dd1c6e(事件迴圈)**:不適用,沒有 asyncio。
- **E876b46d7022a(外部呼叫)**:各呼叫都有逾時;中斷路徑見 F3。
- **Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體)**:沒看到問題。
- **Ec13ee3166176(平行)**:同批工作各用自己的目錄,起點先依序建好,沒看到競爭。

## 圖譜與數字核對
- **圖譜**:沒有釘到固定席節點。新增的兩篇筆記與登記檔、結果大致一致,只有 F6 那句不符。
- **數字**:以下都和 `results/` 對得上:98 條規則檢查、16 條硬規則、28 條有效檢查、3 條兩版不同、兩版觸發 30/33、152 場、約 5,300 萬 token。`effective.json` 和試跑的弄壞版結果沒有對不上。
- **沒驗**:試跑的 token 總量、「整理後彙總檔逐位元組相同」。

我的臨時目錄已刪,repo 內沒改任何檔,也沒呼叫 claude。

總結:要先處理的是 F1,因為已公布的章數是錯的;F2 到 F4 是評測工具的漏洞,查得到的部分顯示本次判定沒受影響。
