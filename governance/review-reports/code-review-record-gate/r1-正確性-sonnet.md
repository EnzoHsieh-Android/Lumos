severity: major

## F1 同一次改動把新增告警閘放寬時,`--strict` 整段失效,工具壞掉也放行

severity: major
blocking: 是

依據: repro: 見下方腳本(先跑對照組,再跑同改動放寬組)

引句:「strict = strict and cfg["mode"] == "block"」

file: `scripts/lumos:116823`

**輸入**:一個合併請求同時做兩件事:把 `.lumos/config.json` 的 `lint_new.gate` 改成 `warn`(或 `off`),而且檢查命令跑不出結果(工具壞掉、逾時、拉不到規則)。

**走法**:
1. `_lint_new_verdict` 裡的 `_lint_new_relax`(`scripts/lumos:60576`)發現是同一次放寬,所以照放寬前的 `block` 判。
2. 外層的 `_codeloop_lint_new_step` 讀的卻是工作目錄的 `cfg["mode"]`,值是 `warn`,於是把 `strict` 關掉。
3. 結果 `_lint_decl_broken` 與 `_lint_new_unjudged` 都不跑,走舊的自動放行,rc 0。

這違反計劃「新增告警那道設成會擋時,凡是沒能檢查都算」,因為這次實際上就是照會擋的設定在判。修法方向:改用判定結果裡的有效模式 `lv["mode"]`;`_lint_decl_broken` 那條早退也要用同一個有效模式。

## F2 命令用 `PATH=…` 前綴時,工具明明在卻被判成「沒裝」,`--strict` 放行

severity: major
blocking: 是

依據: repro: 見下方腳本第三組

引句:「words = [w for w in words if not re.match(r"[A-Za-z_][A-Za-z0-9_]*=", w)]」

file: `scripts/lumos:54234`

**輸入**:`lint.json` 寫 `PATH=<某目錄>:$PATH mylint {LINT_FILES} > {LINT_SARIF_OUT}`。常見寫法是 `PATH=node_modules/.bin:$PATH eslint …`。`mylint` 存在,但執行時以 rc 3 掛掉。

**走法**:`_lint_new_cli_missing` 把 `PATH=` 這個詞濾掉,再用父程序的 PATH 問 `command -v mylint`,答案是沒有。紀錄寫 `absent="mylint"`,`_lint_new_unjudged` 把它當「確定沒裝」扣掉,`--strict` rc 0。

這違反計劃「確定沒裝才算沒裝,其他都是判不清」。文字輸出也會誤導人去裝一個已經在的工具。修法方向:命令帶 `PATH=` 指定時回 `None`(判不清),或帶著那個指定去問。

### 重現步驟(前兩條共用)

把 repo 的 `scripts/` 複製到臨時目錄 `$W/s`,存成 `$W/repro.sh`。參數依序是:目錄名、命令開頭、是否放寬。

```bash
set -e
L=$W/s/lumos; R=$W/$1; mkdir -p $R/.lumos; cd $R
git init -q -b main .; git config user.email a@b; git config user.name a
printf '{"py": ["%s {LINT_FILES} > {LINT_SARIF_OUT}"]}\n' "$2" > .lumos/lint.json
echo '{}' > .lumos/config.json
echo 'x = 1' > a.py; git add -A; git commit -qm base; B=$(git rev-parse HEAD)
echo 'y = 2' >> a.py
if [ -n "$3" ]; then echo '{"lint_new": {"gate": "warn"}}' > .lumos/config.json; fi
git add -A; git commit -qm head; H=$(git rev-parse HEAD)
set +e
LUMOS_SKIP_BOUND_TESTS=1 python3.14 $L code-loop check --strict --diff $B..$H --at-sha $H --branch main --repo .
echo "rc=$?"
```

呼叫方式(第三組先在 `$W/bin/mylint` 放一支內容是 `exit 3` 的可執行檔):
- 對照組:`bash repro.sh r1 true ""`
- F1:`bash repro.sh r2 true relax`
- F2:`bash repro.sh r3 "PATH=$W/bin:\$PATH mylint" ""`

跑出的輸出(節錄):

```
--- r1 對照
擋下:判不清:新增告警檢查有 1 條命令沒跑完:true {LINT_FILES} > {LINT_SARIF_OUT}——…
rc=1
--- r2 同一次放寬成 warn
提醒:這次推送把新增告警閘從 block 放寬成 warn,照放寬前的設定判;放寬從下一次推送起生效
✅ code-loop check: OK——可以推(…tier=standard)
  提醒:新增告警閘:沒能完整檢查(跑了 0 條檢查命令、…自動放行並記帳(1 條命令跑不出可解析的結果…))
rc=0
--- r3 PATH= 前綴
✅ code-loop check: OK——可以推(…tier=standard)
  提醒:新增告警閘:沒能完整檢查(跑了 0 條檢查命令、…)
rc=0
```

## F3 健檢對換行續寫的呼叫會誤報「CI 沒呼叫」

severity: minor
blocking: 否

依據: file: `scripts/lumos:87794`

引句:「if re.search(r"code-loop check\b[^\n]*--diff", body):」

**輸入**:消費專案的流程檔把指令寫成兩行,`python3 scripts/lumos code-loop check --strict \` 換行後接 `--diff "$BEFORE..$SHA" …`。

**結果**:`[^\n]*` 跨不過換行,doctor 每次都說「專案 CI 沒呼叫」,並要求再貼兩步。這只是提醒,不擋。此條由讀正則判定,沒有另跑。

## 證據包逐筆

誤報: E7a5880c5d95d 理由:`replay.py` 第 70 行附近是 `with Path(OUT).open("a", …) as fh`,離開區塊就關檔。

Efd5da2dd1c6e(py-eventloop 表態 na):同意。`replay.py` 全是同步的 `subprocess.run`,沒有事件迴圈。

併發類題目依派工指示視為範圍外。資安掃描那一路標「沒檢查」,我也沒有另做秘密掃描。

## 固定席筆記逐條

| 節點 | 判定 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不破壞。後盾多了合併請求那一趟,推主線照舊查。 |
| `Systems/bound-tests-gate`(★INVARIANT★) | 不破壞。合約測試「紅/懸空/證不出就擋」那段沒改;線上照舊用 `LUMOS_SKIP_BOUND_TESTS` 跳過。 |
| `Systems/測試假綠形態`(★INVARIANT★) | 不影響程式行為。本次新測試我沒有逐支做翻紅驗證。F1、F2 兩個組合要補先紅的測試。 |
| `Systems/design-loop`、`lumos-cli-read`、`lumos-cli-lifecycle`、`guard-kill` | 不影響。diff 沒動處置閘、search、re-inject、guard kill 的路徑。 |
| `Systems/pitfalls-code-loop`(★RISK★) | 不帶 `--strict` 時,表態與算分級的重構走法等價。帶 `--strict` 時的缺口即 F1、F2。 |
| 超出上限只列名的節點 | 未逐篇讀,不下判斷。 |

尾端沒有附「這次新增的殘留」段,也沒有帶「⚠帶殘留」徽章的合約行。

## 角色鏡頭與其他查過的路徑

- **be-api-compat**:`merge_case` 欄位只在 `--strict` 時出現。`_merge_side_caught_up` 改回三個值,唯一的呼叫端已跟上。舊版 lumos 配新流程範本會因不認得 `ci-range` 而紅,範本註解有寫。沒有發現問題。
- **be-authz**:這次沒有新增或改動任何端點,不適用。
- **範圍起點**:40 個 0 或找不到舊頂端、而且頂端已在主線上時,`--strict` 仍放行。這是既有的「沒有新東西」規則,不算判不清,我沒有列為發現。
- **git 輸出解析**:`_codeloop_own_changes` 用的 `log -z --remerge-diff --name-only`,在 git 2.54 實測檔名前沒有多餘換行。

臨時目錄已刪,repo 內沒有改任何檔。

總結:最高嚴重度 major(F1、F2)。

實際型號:claude-sonnet-5-6(Sonnet 5.6)
