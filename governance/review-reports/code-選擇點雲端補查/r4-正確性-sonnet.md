severity: major

### F1 遠端名帶斜線時主線一條也列不到,落後的本機 main 被當成唯一主線,拿掉平台宣告不再擋
severity: major
blocking: 是
file: `scripts/lumos:100168`
引句:「for pats in ([f"refs/remotes/*/{x}" for x in ("HEAD", "main", "master")], ["refs/heads/main", "refs/heads/master"]):」
歸因:這次修補造成
依據: `repro: 用 test_lumos 的既有輔助函式,把修前與修後兩版主程式各掛一次,跑同一個布局`
```
布局:_ckc_trunks + 遠端(預設分支 main=new、gone=拿掉宣告)
      git clone -o team/origin;checkout -b feat --track team/origin/gone
      本機 main 停在 old(--no-track,還沒有平台宣告)
呼叫:m._lens_trusted_ref(c, v["gone"])
      _ckd_push(c, fake, rng=new..gone, push=("team/origin","refs/heads/feat"), old=全零)

main    本機main=old  修前 讀 new          擋項 1 | 選擇點對帳:改到 1 支——沒查成 1
main    本機main=old  修後 讀 old          擋項 0 | 選擇點:這次不用處置(C#:沒有宣告 C# 測試平台)
develop 沒有本機main  修前 讀 new          擋項 1
develop 沒有本機main  修後 讀 no-mainline  擋項 1
main    沒有本機main  修前 讀 new          擋項 1
main    沒有本機main  修後 讀 no-mainline  擋項 1
```
- **哪個輸入**:遠端名含 `/`,例如 `team/origin`。
- **走到哪**:`for-each-ref` 樣式裡的 `*` 不跨斜線,遠端那一層回空,掉到第二層的本機 `main`、`master`。
- **壞在哪**:
  - 本機 `main` 落後時,讀到舊版設定,推送前那一道放行。上一輪甲組「讀到落後那條而少擋」在這個布局回來了。
  - 沒有本機 `main` 時回 `no-mainline`,排除資料夾、審查角色、目標架構那幾處讀不到主線宣告。
- **修前為什麼沒事**:`_trunk_ref` 用遠端的實際名字組 `refs/remotes/<遠端>/HEAD`,斜線不影響。
- **跟計劃不符**:計劃寫「遠端只有一條主線的專案不變」,這個布局只有一條主線,結果變了。
- **少見程度**:這種遠端名很少見,但後果是靜默放行。

### F2 多個分岔點時取歷史最長那一步,換成取第一個,新考題照綠
severity: minor
blocking: 否
file: `scripts/lumos:91968`
引句:「return _push_pick_base(root, r.stdout.split(), None, "", "", deadline=deadline)[0], None」
歸因:這次修補造成
依據: `repro: 載入修後主程式,令 _push_pick_base 回 (bases[0], "mut"),直接呼叫 T.t_choice_ci_trunk_layouts()`
```
✓ S1 本機記的預設分支是舊的 → 拿掉平台宣告照樣擋
…(10 條全部 ✓)
PASS/FAIL 10 0
```
- 這支考題的歷史是線性的,`merge-base --all` 只回一個分岔點。
- `t_choice_ci_default_branch` 用同一段歷史。這一支我沒能在 60 秒內跑完,照讀碼推演同樣只有一個分岔點。
- 兩條主線交叉合併、有多個分岔點的布局沒有考題。修前版本沒有這一步,所以沒有修前對照。

### F3 本機退路的樣式會前綴比對,名為 `master/wip` 的功能分支被當成主線
severity: minor
blocking: 否
file: `scripts/lumos:100168`
引句:「["refs/heads/main", "refs/heads/master"]):」
歸因:這次修補造成
依據: `repro: 沒有遠端、主線叫 trunk、簽出 master/wip,修前與修後各叫 _lens_trusted_ref(root, gone)`
```
修前 no-mainline
修後 gone
```
- `for-each-ref refs/heads/master` 不含萬用字元時,也會比中 `refs/heads/master/…`。
- 結果是讀到功能分支自己的設定。
- 條件很窄:沒有任何遠端主線,本機也沒有 `main`、`master`,又剛好有這種名字的分支。

### 複看結論

**上一輪甲組:本機記的預設分支過期,這個案例修好了**(一般遠端名)。

| 案例 | 修前 | 修後 |
|---|---|---|
| 記的是舊的 develop,起點在拿掉宣告那一支 | old | new |
| 同上,另有本機 develop | old | new |

分叉複本與本機 `main` 跟著功能分支那幾種布局,我只在修後跑過考題(帶 F2 那個改壞,它不影響單一分岔點),沒跑修前對照,所以「由這次修好」未判定。

**兩版讀到的版本相同**(`_lens_trusted_ref`):

| 案例 | 修前 | 修後 |
|---|---|---|
| 遠端 HEAD 指到不存在的分支 | new | new |
| 起點是主線舊頂端 | old | old |
| 多一個沒有共同祖先的遠端主線 | new | new |
| 淺層複本 | no-common-ancestor | no-common-ancestor |
| 另加 40 個遠端的舊主線 | new | new |

**其他檢查:**
- **`first_only` 綁在 `with_why`**:`with_why=True` 只有 `_risk_paths_result` 一個呼叫端,沒有別的路徑誤入。
- **`_trunk_ref` 殘留**:`scripts` 與圖譜裡搜不到。
- **未判定**:git 逾時、交叉合併多分岔點、雲端與本機讀到不同版本的布局。這三項我沒有實跑,不報發現。

### 圖譜固定席與證據包

- **`lumos-cli-lifecycle`(re-inject 合約)、`guard-kill`(離開碼與 JSON 合約)、`lumos-cli-read`(search 濾網)**:這次修補只動主線解析與它的考題、筆記,沒碰這些路徑,不影響。
- **`bound-tests-gate`**:沒改固定席跑測試的邏輯,不影響。
- **`pitfalls-code-loop`**:敏感路徑走 `first_only`,維持 `_mainline_ref` 的挑法,跟筆記新增的那行一致。那行寫「全部一起看」,在帶斜線的遠端名上不成立(F1)。
- **`專案檢查總表`、`code-loop守衛main-direct盲區`**:牽連的是 CI 與新專案檔,這次修補沒動。
- **`測試執行器`**:只改了考題內容,沒動執行器。
- **其餘只列名的節點**:我沒有逐篇打開。從修補差異看,沒有改到它們的指令介面。
- **新增殘留**:沒有新增。修補裡沒有新的索引列或問答列。
- **證據包**:0 筆,沒有可逐條回答的項目。秘密掃描那項是 partial(1 支檔沒看到),不影響上面的判定。

臨時目錄已用指定的那一行刪掉,repo 沒有改動。

最高等級:major
