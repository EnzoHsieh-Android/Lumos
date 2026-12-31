severity: minor

### F1 混合種類的問句沒講是哪一類,也沒講答 y 代表確認了什麼
severity: minor
blocking: 否
引句:「kind = kinds.pop() if len(kinds) == 1 else "放行(其中有要逐筆看的)"」
file: `scripts/lumos:58467`
依據: repro: python3.14 /tmp/lumos-seat-work/code-csharp-starter-guards/r5-correctness/ack/ask.py(真的開假終端跑 `lint-waive`,答 n;下面摘兩版的同一個輸入)
```
keys=[secret:…, plain1, plain2]  args=[secret:…, --ack, --all]
6be892302: 把 3 條 AI 放的秘密掃描放行(標了就是你看過、確定不是真的秘密)標成看過嗎?
6068b6cd1: 把 3 條 AI 放的放行(其中有要逐筆看的)標成看過嗎?
```
1. 輸入是指定一筆秘密或套件漏洞指紋,再加 `--ack --all`,而且清單裡還有一般放行。
2. 問句不說混進來的是秘密、介面契約還是套件漏洞,也不帶「確定不是真的秘密」這類後果句。
3. 如果這串指令是 AI 叫人照貼的,人答 y 時從畫面上看不出自己正在替哪一類背書。
4. 修前的寫法在「特殊那筆排第一」時會把 3 條全叫秘密掃描,也是錯的。「一般那筆排第一」時只叫新增告警,這次確實修好了。
5. 只少了資訊,標記結果沒有變。

歸因:有證據的修復回歸(只限「特殊那筆排第一」這個排列;上面兩版同一輸入的輸出)。

### F2 新測試擋不住「同一類多筆也講成混合」
severity: minor
blocking: 否
引句:「for argv, says in ((["secret:x", "--ack", "--all"], "其中有要逐筆看的"), (["secret:x", "--ack"], "確定不是真的秘密"), (["--ack", "--all"], "新增告警放行")):」
file: `scripts/lumos_tests/test_csharp_starter.py:496`
依據: repro: 在自己的複本把 `len(kinds) == 1` 改成 `len(targets) == 1`,再跑 `python3.14 scripts/test_lumos.py -k t_guard_waiver_named`
```
11 passed, 0 failed
```
1. 三組輸入裡,「全同種」那組只有一筆一般放行(另外兩筆要逐筆看,`--all` 不含)。
2. 所以改壞成「超過一筆就講混合」,測試照樣全綠。兩筆一般放行會被問成「其中有要逐筆看的」。
3. 只影響問句措辭。反方向的改壞(退回只看第一筆)測試抓得到:我改壞後是 10 passed、1 failed。

歸因:未判定(這段是本次新增的測試,修前沒有可比的版本)。

## 版本不合實跑

**現場**:每案一個小專案加本機裸版本庫,掛鉤用 repo 本地的 `core.hooksPath`,全域 git 設定與 HOME 隔開,照常 `git push origin feat`。叫了哪些子指令,是用 `sitecustomize` 記的,沒改任何一版的檔。

指令:`/tmp/lumos-seat-work/code-csharp-starter-guards/r5-correctness/run.sh <案名> <掛鉤版本> <主程式版本>`

| 組合 | 掛鉤 / 主程式 | 結束碼 | 遠端收到 | 兩道新檢查 |
|---|---|---|---|---|
| 對照 | 6068 / 6068 | 0 | 有 | 有叫 |
| 甲一 | 6068 / e673(版本 4) | 1 | **沒有** | 整次擋在握手 |
| 甲二 | 6068 / 6be(版本 4) | 1 | **沒有** | 整次擋在握手 |
| 乙一 | 6be / 6068 | 0 | 有 | 有叫 |
| 乙二 | e673 / 6068 | 0 | 有 | **沒叫** |
| 重現修前 | 6be / e673 | 0 | 有 | 叫了,但沒有這指令,放行 |

關鍵輸出:
- **對照**:`全套測試之前 16 道閘沒有擋下(沒擋 13、這次沒檢查 3:簽名檔沒提交、圖譜健檢、規格閘)`
- **甲一、甲二**:`擋下:…掛鉤要掛鉤介面第 5 版以上;lumos hook-api 離開碼 0,輸出:LUMOS-HOOK-API: 4`。叫過的子指令只有 `python-path python-path hook-api`。
- **乙一**:通過,彙總和對照相同,`vuln-scan`、`dotnet-checks` 都有叫。
- **乙二**:`沒擋 11、這次沒檢查 3:…、沒留下結果 2:套件漏洞、C# 起點檢查`,推送成功。
- **重現修前**:`擋下:沒有「vuln-scan」這個指令。` → `套件漏洞這次沒檢查(離開碼 2),放行。`,`dotnet-checks` 同樣。

**是不是真的擋下**:
- 「新掛鉤配舊主程式」是真的擋下,遠端沒收到提交。
- 乙二沒擋,是設計如此。握手只驗「主程式不低於掛鉤要求」。計劃寫明舊掛鉤不叫 `hook-api` 的那個方向不握手(`docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:81`、`:110`)。舊掛鉤根本不知道有這兩道,彙總只列「沒留下結果」。這不是本次改動造成的。

## 混合種類問句的三種輸入(6068)
- **全同種**(兩筆一般,另有一筆秘密被 `--all` 排除):`把 2 條 AI 放的新增告警放行標成看過嗎?`
- **混合**(秘密加一般,秘密排前或排後):`把 3 條 / 2 條 AI 放的放行(其中有要逐筆看的)標成看過嗎?`
- **只有一筆**:`把 1 條 AI 放的秘密掃描放行(標了就是你看過、確定不是真的秘密)…`;套件漏洞那筆同樣講出自己的類別。

與這次改動無關:`choice:` 類放行跟著 `--all` 時被叫成「新增告警放行」,修前版本輸出相同,屬措辭問題。

## 三問
1. **上一輪那條重大修好了嗎**:修好了。兩邊版本都是 5,甲一、甲二實跑擋下。在 6be 上跑 `t_prepush_hook_api_flags_pinned` 是紅的(指紋 `1e495ad4e4edd770`,釘的是舊值),所以計劃筆記說「守它的測試本來就會紅」屬實。
2. **有沒有弄壞別的或夾帶**:沒看到夾帶。改動只有兩個版本號、問句、對應測試、一段計劃紀錄。6068 上三支測試通過:`flags_pinned` 7/0、`mismatch_blocks` 17/0、`guard_waiver_named` 11/0。
3. **跟旁邊同類寫法一不一樣**:版本加一的做法跟主線資料庫升級那次(3→4,提交 `8feb7cb6c`)一致。本機看到的 `Lumos/main`(`a207e5afe`)仍是版本 4,掛鉤與主程式相對 e673 沒有差異。

## 固定席與證據
- **固定席**:
  - `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read` 的合約:不影響。這批沒碰合約測試判定、`guard kill`、re-inject、search。
  - `code-loop守衛main-direct盲區`、`pitfalls-code-loop`、`測試執行器`:不影響,範圍判定與執行器沒改。
  - `測試假綠形態`:新問句測試有斷言「真的問了」;覆蓋缺口見 F2。
  - 只列名的那些節點我沒有打開讀。
- **誤報**:誤報: E44f2e0583bd4, E312632f2e388 理由:兩處都用 `with open` 會自動關檔,而且不在這批改動裡。

## 沒驗的
- 沒跑 `dotnet`,所以沒驗兩道新檢查在有違規時真的回 1 擋下。要驗的話請編排者在開了 `vuln_scan.gate`、`dotnet_checks.gate` 的 C# 小專案代跑。
- 沒跑整套測試或推送閘挑測試那套。
- 雲端流程與 Windows 沒驗。
- 沒有 fetch 真的遠端,主線現況只看本機的追蹤參照。

真的 repo 沒有改動。臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/r5-correctness` 留給編排者清。

最高等級:minor
