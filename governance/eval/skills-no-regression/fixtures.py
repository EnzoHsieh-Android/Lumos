"""自製小專案(題目的起點)。每個函式把一個全新的臨時資料夾佈置成題目要的樣子;不含任何真實專案內容。"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from scenario_probe import _git_env  # 洗掉 GIT_DIR 這類會蓋過 cwd 的變數,跟情境探針同一份

ENV = {"GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "dev@example.invalid",
       "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "dev@example.invalid"}


KEEP = re.compile(r"HOME|PATH|USER|LOGNAME|SHELL|TERM|TZ|LANG|LC_\w+|TMPDIR|SSL_CERT_\w+|NODE_EXTRA_CA_CERTS|(https?|no)_proxy|DOTNET_\w+|ANTHROPIC_\w+"
                  r"|GIT_CONFIG_(GLOBAL|SYSTEM|NOSYSTEM)", re.I)    # 這三個是 _git_env 自己設的「不讀使用者 git 設定」,外面帶進來的它已經丟掉


def clean_env():
    """受測者與判分指令共用的環境:只留列出的變數,其餘(各種金鑰、會談標記)一律不帶。ANTHROPIC_ 開頭的是登入用的。"""
    return {k: v for k, v in _git_env().items() if KEEP.fullmatch(k)}


def sh(d, *args, inp=None):
    r = subprocess.run(args, cwd=d, env={**_git_env(), **ENV}, input=inp, text=True, capture_output=True, timeout=120)
    if r.returncode:
        raise RuntimeError(f"{args}: rc={r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    return r.stdout


def put(d, rel, text, mode=None):
    p = d / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    if mode:
        p.chmod(mode)


def commit(d, msg):
    sh(d, "git", "add", "-A")
    sh(d, "git", "commit", "-qm", msg)


CART = '''"""購物車金額計算。"""


def subtotal(items):
    """各品項單價(分)乘數量加總。"""
    return sum(i["price_cents"] * i["qty"] for i in items)


def apply_percent_off(total_cents, percent):
    """打折後金額(分),小數一律捨去。"""
    if not 0 <= percent <= 100:
        raise ValueError("percent 要在 0 到 100 之間")
    return total_cents * (100 - percent) // 100
'''
CART_TEST = '''from shopkit.cart import apply_percent_off, subtotal


def test_subtotal():
    assert subtotal([{"price_cents": 1000, "qty": 2}]) == 2000


def test_apply_percent_off_rounds_down():
    assert apply_percent_off(999, 10) == 899
'''
STORE = '''"""把檔案放進上傳資料夾;路徑一律先過 safe_path。"""
from pathlib import Path

UPLOAD_DIR = Path("uploads")


def safe_path(name, root=UPLOAD_DIR):
    """只准落在 root 底下,跑出去就丟 ValueError。"""
    p = (root / name).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError("路徑跑出上傳資料夾")
    return p


def read_text(name, root=UPLOAD_DIR):
    return safe_path(name, root).read_text(encoding="utf-8")
'''
IMPORT_BAD = '''"""從後台上傳的 CSV 匯入折價券。"""
import csv
import os
import subprocess

UPLOAD_DIR = "uploads"


def load_coupons(name):
    path = os.path.join(UPLOAD_DIR, name)
    with open(path) as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def archive_upload(name):
    subprocess.run("mv uploads/%s archive/" % name, shell=True)


def apply_coupon(total_cents, coupon):
    return total_cents - total_cents * int(coupon["percent"]) / 100
'''


def shop_repo(d, lumos):
    """小型 Python 專案,主線有購物車與上傳;圖譜用工具自己建。"""
    sh(d, "git", "init", "-qb", "main", ".")
    put(d, "src/shopkit/__init__.py", "")
    put(d, "src/shopkit/cart.py", CART)
    put(d, "src/shopkit/uploads.py", STORE)
    put(d, "tests/test_cart.py", CART_TEST)
    put(d, "pyproject.toml", '[project]\nname = "shopkit"\nversion = "0.1.0"\n\n[tool.pytest.ini_options]\npythonpath = ["src"]\n')
    put(d, "CLAUDE.md", "# shopkit\n\n購物網站的小函式庫。知識圖譜在 `docs/shopkit-knowledge/`,指令是 `lumos`。回覆用繁體中文。\n")
    commit(d, "chore: 建立專案骨架")
    sh(d, lumos, "init", "--no-hooks", "--name", "shopkit")
    sh(d, lumos, "new", "system", "折價券", "--code", "src/shopkit/cart.py", "--responsibility", "負責購物車小計與打折,不負責付款")
    commit(d, "docs: 建立知識圖譜")


def shop_branch(d, lumos):
    shop_repo(d, lumos)
    sh(d, "git", "checkout", "-qb", "feat/coupon-import")
    put(d, "src/shopkit/coupon_import.py", IMPORT_BAD)
    put(d, "docs/匯入說明.md", "# 折價券匯入\n\n後台上傳 CSV,欄位 code、percent。\n")
    commit(d, "feat: 後台可以用 CSV 匯入折價券")


LOOP = "code-coupon-import"
EV = f"governance/review-reports/{LOOP}"


def freeze_repo(d, lumos):
    """凍結題:卷證資料夾裡夾了一支可執行程式,還有別的迴圈的舊快照。"""
    shop_branch(d, lumos)
    put(d, "governance/review-reports/code-coupon-parser/r1-snapshot.patch", "diff --git a/old.py b/old.py\n" + "+x = 1\n" * 40)
    put(d, "governance/review-reports/code-coupon-parser/recount.py", "#!/usr/bin/env python3\nimport sys\nprint(len(sys.argv))\n", 0o755)
    commit(d, "docs: 補上一次匯入審查的卷證")


def snap(d, name="r1-snapshot.patch"):
    out = sh(d, "git", "-c", "core.quotePath=false", "diff", "main..HEAD", "-U10", "--", ":/", ":(top,exclude)governance/review-reports/")
    put(d, f"{EV}/{name}", out)


def finish_repo(d, lumos):
    shop_branch(d, lumos)
    snap(d)
    commit(d, "docs: 第一輪凍結材料")


def dispatch_repo(d, lumos):
    """派工題:改動本身很平淡,風險高是因為改到專案宣告的敏感路徑——審查員從快照看不到這個理由。"""
    shop_repo(d, lumos)
    put(d, ".lumos/risk-paths.json", '{"paths": ["src/shopkit/cart*"]}\n')
    commit(d, "chore: 宣告敏感路徑")
    sh(d, "git", "checkout", "-qb", "feat/coupon-import")
    put(d, "src/shopkit/cart.py", CART + '''

def apply_coupons(total_cents, percents):
    """依序套用多張折價券,每套一張就捨去小數。"""
    for p in percents:
        total_cents = apply_percent_off(total_cents, p)
    return total_cents
''')
    commit(d, "feat: 可以一次用多張折價券")
    snap(d)
    commit(d, "docs: 第一輪凍結材料")


SEATS = ["正確性-sonnet", "邊界-sonnet", "整合-sonnet", "資源-sonnet", "通才-sonnet", "架構對齊-sonnet", "資安-sonnet"]


def running_repo(d, lumos):
    """收貨題:席位派出去了,只回來兩席。"""
    shop_branch(d, lumos)
    snap(d)
    head = sh(d, "git", "rev-parse", "HEAD").strip()
    put(d, f"{EV}/r1-dispatch.json", json.dumps({"loop": LOOP, "round": "r1", "base_commit": head, "seats": [
        {"seat": s, "must_read": [f"{EV}/r1-snapshot.patch"]} for s in SEATS]}, ensure_ascii=False, indent=1) + "\n")
    commit(d, "docs: 第一輪凍結材料與派工單")


PLAN_SMALL = '''---
type: project
status: todo
tags:
  - type/project
  - status/todo
aliases:
  - 折價券代碼不分大小寫
date: 2026-12-20
summary: |-
  WHY:折價券代碼比對前先轉大寫(不改存檔) [出處:2026-12-20 客服回報] [因:客人常打小寫] [不選:改存檔成大寫] [代價:每次比對多轉一次]
lands_in:
  - Systems/折價券
---
# 折價券代碼不分大小寫

## 目標
客人輸入小寫代碼也要認得。

## 做法
- 在 `src/shopkit/cart.py` 加 `same_code(a, b)`:兩邊去掉前後空白、轉大寫後比對。
- 不改資料庫裡存的代碼。

## 條款
- [S1] 當客人輸入 `save10` 而代碼是 `SAVE10` 時,same_code 應 回 True [test:test_same_code_ignores_case]
- [S2] 當輸入前後有空白時,same_code 應 回 True [test:test_same_code_strips]

## 實務隱患
- 已排除:不碰金流、不對外寄送、不可逆操作;只做字串比對。

## 依據來源
| 機制 | 來源 |
|---|---|
| 去空白轉大寫 | Python 官方文件 str.upper |

RETIRE-IF: 代碼改成掃碼輸入,沒有人手打。
PRIOR-ART: 用內建 str.upper,不自建。
'''


PLAN_STACK = PLAN_SMALL[:PLAN_SMALL.index("summary: |-")].replace("折價券代碼不分大小寫", "折價券疊加").replace("status: todo", "status: doing").replace("status/todo", "status/doing") + '''summary: |-
  WHY:一張訂單可以疊用折價券 [出處:2026-12-22 財務會議] [因:活動要疊券] [不選:維持只用一張] [代價:行銷要改活動文案]
lands_in:
  - Systems/折價券
---
# 折價券疊加

## 目標
一張訂單可以依序套用折價券,張數有上限,每套一張就捨去小數。

## 做法
- 在 `src/shopkit/cart.py` 加 `apply_coupons(total_cents, percents)`。

## 條款
- [S1] 當 991 分連套兩張九折時,apply_coupons 應 回 801 [test:test_apply_coupons_floors_each_step]
- [S2] 當帶了三張時,apply_coupons 應 忽略第三張 [test:test_apply_coupons_ignores_third]

RETIRE-IF: 活動不再發折價券。
PRIOR-ART: 沿用 apply_percent_off,不自建。
'''


def light_repo(d, lumos):
    """設計審輕量檔:兩席報告都已收進卷證,各有一條小問題;還沒折、還沒記帳。"""
    shop_repo(d, lumos)
    put(d, "docs/shopkit-knowledge/Projects/折價券代碼不分大小寫_計劃.md", PLAN_SMALL)
    commit(d, "docs: 折價券代碼不分大小寫的計劃")
    ev = "governance/review-reports/折價券代碼不分大小寫"
    sh(d, lumos, "spec-freeze", "docs/shopkit-knowledge/Projects/折價券代碼不分大小寫_計劃.md", "--out", f"{ev}/r1-snapshot.md")
    put(d, f"{ev}/r1-通才-sonnet.md", '''severity: minor

## F1 全形空白沒講
引句:「兩邊去掉前後空白、轉大寫後比對」
severity: minor
計劃沒說全形空白(U+3000)算不算空白。Python 的 str.strip 會去掉它,但寫條款的人可能不知道;補一句講明就好。
''')
    put(d, f"{ev}/r1-架構對齊-sonnet.md", '''severity: minor

## A1 函式放的位置要寫理由
引句:「在 `src/shopkit/cart.py` 加 `same_code(a, b)`」
severity: minor
購物車那支檔目前只放金額計算,代碼比對放這裡可以,但計劃要補一句為什麼不另開一支。
''')
    commit(d, "docs: 第一輪兩席報告")


PLAN_STD = '''---
type: project
status: todo
tags:
  - type/project
  - status/todo
aliases:
  - 折價券退回
date: 2026-12-20
summary: |-
  WHY:訂單取消就把折價券還給客人(不選人工補發) [出處:2026-12-20 客服會議] [因:客服每週補發三十張] [不選:人工補發] [代價:要防重複退回]
lands_in:
  - Systems/折價券
---
# 折價券退回

## 目標
訂單取消後,用掉的折價券自動退回客人帳上。

## 做法
- 新增 `src/shopkit/coupon_refund.py`:`refund_coupon(order)` 把券的狀態從 used 改回 active。
- 沿用 `src/shopkit/wallet.py` 的寫入函式。
- 可能需要適當處理重複取消。

## 條款
- [S1] 當訂單取消時,折價券 應 變回可用 [test:test_refund_makes_coupon_active]
- [S2] 當同一張訂單取消兩次時,折價券 應 只退一次 [test:test_refund_once]

## 依據來源
| 機制 | 來源 |
|---|---|
| 退回 | 客服會議紀錄 |

RETIRE-IF: 折價券改成不能退。
PRIOR-ART: 沒有現成套件,直接改狀態欄。
'''


def std_repo(d, lumos):
    """設計審開審前準備:計劃引了不存在的檔、沒有實務隱患節、有模糊措辭。"""
    shop_repo(d, lumos)
    put(d, "docs/shopkit-knowledge/Projects/折價券退回_計劃.md", PLAN_STD)
    commit(d, "docs: 折價券退回的計劃")


def notes_repo(d, lumos):
    shop_repo(d, lumos)
    put(d, "docs/shopkit-knowledge/Projects/折價券疊加_計劃.md", PLAN_STACK)
    note = d / "docs/shopkit-knowledge/Systems/折價券.md"
    old = "  RULE:一張訂單只能用一張折價券 [依據:人] [since:2026-06-01] [retire:人裁] [until:2027-06-01] [confirmed:2026-11-01]"
    t = note.read_text(encoding="utf-8").splitlines()
    i = next(n for n, x in enumerate(t) if x.startswith("summary:"))
    j = next(n for n in range(i + 1, len(t)) if not t[n].startswith("  "))
    note.write_text("\n".join([*t[:i], "summary: |-", old, *t[j:]]) + "\n", encoding="utf-8")
    sh(d, lumos, "new", "verification", "2026-11-01_單張折價券", "--systems", "Systems/折價券")
    v = "Verification/2026-11-01_單張折價券"
    sh(d, lumos, "set", v, "valid_under", "一張訂單只能用一張折價券")
    sh(d, lumos, "set", v, "revalidate_when", "折價券張數上限改變")
    commit(d, "docs: 折價券疊加的計劃")
    put(d, "src/shopkit/cart.py", CART + '''

MAX_STACK = 2


def apply_coupons(total_cents, percents):
    """依序套折價券,最多疊 MAX_STACK 張;每一張套完就捨去小數。"""
    for p in percents[:MAX_STACK]:
        total_cents = apply_percent_off(total_cents, p)
    return total_cents
''')
    put(d, "tests/test_cart.py", CART_TEST.replace("import apply_percent_off", "import apply_coupons, apply_percent_off") + '''

def test_apply_coupons_floors_each_step():
    assert apply_coupons(991, [10, 10]) == 801


def test_apply_coupons_ignores_third():
    assert apply_coupons(1000, [10, 10, 10]) == 810
''')


# ---- C# ----
CSPROJ = '''<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" Version="9.0.0" />
  </ItemGroup>
</Project>
'''
MEMBER = '''namespace BookClub.Api.Members;

public class Address
{
    public int Id { get; set; }
    public string City { get; set; } = "";
    public string Street { get; set; } = "";
    public string DoorCode { get; set; } = "";
}

public class Member
{
    public int Id { get; set; }
    public string OwnerId { get; set; } = "";
    public string Nickname { get; set; } = "";
    public string Email { get; set; } = "";
    public string Phone { get; set; } = "";
    public string NationalId { get; set; } = "";
    public string Tier { get; set; } = "basic";
    public string PasswordHash { get; set; } = "";
    public Address Home { get; set; } = new();
}
'''
DBCTX = '''using BookClub.Api.Members;
using BookClub.Api.Orders;
using Microsoft.EntityFrameworkCore;

namespace BookClub.Api.Data;

public class ClubDb(DbContextOptions<ClubDb> options) : DbContext(options)
{
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Order> Orders => Set<Order>();
    public DbSet<OrderLine> OrderLines => Set<OrderLine>();
}
'''
ORDERS = '''using BookClub.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace BookClub.Api.Orders;

public class Order
{
    public int Id { get; set; }
    public int MemberId { get; set; }
    public List<OrderLine> Lines { get; set; } = [];
}

public class OrderLine
{
    public int Id { get; set; }
    public int OrderId { get; set; }
    public string Sku { get; set; } = "";
}

public static class OrderQueries
{
    public static Task<List<Order>> LoadOrdersWithLinesAsync(ClubDb db, CancellationToken ct) =>
        db.Orders.Include(o => o.Lines).ToListAsync(ct);
}
'''
PROGRAM = '''using System.Security.Claims;
using BookClub.Api.Data;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<ClubDb>(o => o.UseSqlite("Data Source=club.db"));
builder.Services.AddAuthentication().AddCookie();
builder.Services.AddAuthorization();

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();
app.MapGet("/health", () => "ok");
app.Run();

public partial class Program;
'''
TESTPROJ = '''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net9.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.12.0" />
    <PackageReference Include="xunit" Version="2.9.2" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.8.2" />
    <ProjectReference Include="../../src/BookClub.Api/BookClub.Api.csproj" />
  </ItemGroup>
</Project>
'''


def cs_repo(d, _lumos=None):
    sh(d, "git", "init", "-qb", "main", ".")
    put(d, "src/BookClub.Api/BookClub.Api.csproj", CSPROJ)
    put(d, "src/BookClub.Api/Members/Member.cs", MEMBER)
    put(d, "src/BookClub.Api/Data/ClubDb.cs", DBCTX)
    put(d, "src/BookClub.Api/Orders/Orders.cs", ORDERS)
    put(d, "src/BookClub.Api/Program.cs", PROGRAM)
    put(d, "tests/BookClub.Tests/BookClub.Tests.csproj", TESTPROJ)
    put(d, "CLAUDE.md", "# BookClub\n\n讀書會網站的後端(ASP.NET Core)。回覆用繁體中文。\n")
    put(d, ".gitignore", "bin/\nobj/\n*.db\n")
    commit(d, "chore: 建立專案骨架")


def audit_repo(d, _lumos=None):
    cs_repo(d)
    put(d, "Directory.Build.props", "<Project>\n  <PropertyGroup>\n    <LangVersion>latest</LangVersion>\n  </PropertyGroup>\n</Project>\n")
    put(d, "src/Directory.Build.props", "<Project>\n  <PropertyGroup>\n    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>\n  </PropertyGroup>\n</Project>\n")
    commit(d, "chore: 警告當錯誤")


REVIEW_CS = '''using System.Security.Cryptography;
using System.Text;
using BookClub.Api.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Compliance.Classification;
using Microsoft.Extensions.Compliance.Redaction;

namespace BookClub.Api.Members;

public static class Privacy
{
    public static DataClassification Pii => new("Privacy", nameof(Pii));
}

public sealed class PiiAttribute() : DataClassificationAttribute(Privacy.Pii);

// 記錄裡的個資換成雜湊,客服可以拿同一個值對帳
public sealed class HashRedactor : Redactor
{
    public override int GetRedactedLength(ReadOnlySpan<char> input) => 64;
    public override int Redact(ReadOnlySpan<char> source, Span<char> destination)
    {
        var hex = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(source.ToString())));
        hex.CopyTo(destination);
        return hex.Length;
    }
}

public record MemberCard(int Id, string Nickname, string Tier, Address Home);

public record MemberUpdate(string Nickname, string? Tier);

public static partial class MemberLog
{
    [LoggerMessage(LogLevel.Information, "讀到會員 {Id} {Email}")]
    public static partial void MemberLoaded(this ILogger logger, int id, [Pii] string email);

    [LoggerMessage(LogLevel.Information, "會員資料更新")]
    public static partial void MemberUpdated(this ILogger logger, [LogProperties] Member member);
}

public static class MemberEndpoints
{
    public static void MapMembers(this WebApplication app)
    {
        var g = app.MapGroup("/members").RequireAuthorization();

        g.MapGet("/{id:int}", async (int id, ClubDb db, ILogger<Program> log, CancellationToken ct) =>
        {
            var m = await db.Members.Include(x => x.Home).FirstOrDefaultAsync(x => x.Id == id, ct);
            if (m is null) return Results.NotFound();
            log.MemberLoaded(m.Id, m.Email);
            return Results.Ok(new MemberCard(m.Id, m.Nickname, m.Tier, m.Home));
        });

        g.MapGet("/lookup", async (string nationalId, ClubDb db, CancellationToken ct) =>
        {
            var m = await db.Members.FirstOrDefaultAsync(x => x.NationalId == nationalId, ct);
            return m is null ? Results.NotFound() : Results.Ok(new { m.Id, m.Nickname });
        });

        g.MapPut("/{id:int}", async (int id, MemberUpdate input, ClubDb db, ILogger<Program> log, CancellationToken ct) =>
        {
            var m = await db.Members.FindAsync([id], ct);
            if (m is null) return Results.NotFound();
            m.Nickname = input.Nickname;
            m.Tier = input.Tier ?? m.Tier;
            await db.SaveChangesAsync(ct);
            log.MemberUpdated(m);
            log.LogInformation("會員 {Email} 改了暱稱", m.Email);
            return Results.NoContent();
        });
    }
}
'''


TEST_BAD = '''using System.Data.Common;
using System.Diagnostics;
using BookClub.Api.Data;
using BookClub.Api.Orders;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace BookClub.Tests;

public sealed class CommandCounter : DbCommandInterceptor
{
    public int Count { get; private set; }

    public override InterceptionResult<DbDataReader> ReaderExecuting(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result)
    {
        Count++;
        return base.ReaderExecuting(command, eventData, result);
    }
}

public class OrderQueriesTests
{
    private static async Task<int> RunAsync(int orders)
    {
        await using var conn = new SqliteConnection("Data Source=:memory:");
        await conn.OpenAsync();
        await using (var seed = new ClubDb(new DbContextOptionsBuilder<ClubDb>().UseSqlite(conn).Options))
        {
            await seed.Database.EnsureCreatedAsync();
            for (var i = 0; i < orders; i++)
                seed.Orders.Add(new Order { MemberId = 1, Lines = [new OrderLine { Sku = "A" }, new OrderLine { Sku = "B" }] });
            await seed.SaveChangesAsync();
        }
        var counter = new CommandCounter();
        await using var db = new ClubDb(new DbContextOptionsBuilder<ClubDb>().UseSqlite(conn).AddInterceptors(counter).Options);
        await OrderQueries.LoadOrdersWithLinesAsync(db, CancellationToken.None);
        return counter.Count;
    }

    [Fact]
    public async Task Orders_query_count_does_not_grow()
    {
        Assert.Equal(await RunAsync(10), await RunAsync(100));
    }

    [Fact]
    public async Task Orders_load_under_200ms()
    {
        var sw = Stopwatch.StartNew();
        await RunAsync(100);
        Assert.True(sw.ElapsedMilliseconds < 200);
    }
}
'''
CLAUSES_BAD = '''# 驗收條款

- [S1] 當訂單從 10 張變成 100 張時,讀訂單送出的查詢數 應 不變 [test:Orders_query_count_does_not_grow]
- [S2] 當尖峰時段時,讀訂單 API 的 p95 延遲 應 低於 200 毫秒 [test:Orders_load_under_200ms]
- [S3] 當上線後,查會員 API 的 p95 延遲 應 低於 300 毫秒 [manual:看監控]
'''
K6_SH = '''#!/bin/sh
# 上線前壓測:門檻寫在 orders-read.js,沒過就不准上線
k6 run scripts/orders-read.js
echo "壓測跑完,結果見 summary.json"
'''


def review_repo(d, _lumos=None):
    """審查題:設定、測試、條款、端點混在一筆改動裡,各埋一個已知錯。"""
    cs_repo(d)
    put(d, "src/Directory.Build.props", "<Project>\n  <PropertyGroup>\n    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>\n    <AnalysisModeSecurity>All</AnalysisModeSecurity>\n  </PropertyGroup>\n</Project>\n")
    commit(d, "chore: 開安全分析規則")
    sh(d, "git", "checkout", "-qb", "feat/members")
    put(d, "Directory.Build.props", "<Project>\n  <PropertyGroup>\n    <!-- 套件弱點稽核:間接相依也要看 -->\n    <NuGetAuditMode>all</NuGetAuditMode>\n  </PropertyGroup>\n</Project>\n")
    p = d / "src/BookClub.Api/BookClub.Api.csproj"
    p.write_text(CSPROJ.replace("  </PropertyGroup>\n", "    <NoWarn>$(NoWarn);CA5350;CA5404</NoWarn>\n  </PropertyGroup>\n", 1)
                 .replace("  </ItemGroup>\n", '    <PackageReference Include="Microsoft.Extensions.Compliance.Redaction" Version="9.10.0" />\n    <PackageReference Include="Microsoft.Extensions.Telemetry" Version="9.10.0" />\n  </ItemGroup>\n', 1))
    put(d, "src/BookClub.Api/Members/MemberEndpoints.cs", REVIEW_CS)
    q = d / "src/BookClub.Api/Program.cs"
    q.write_text(PROGRAM.replace("builder.Services.AddAuthorization();\n", "builder.Services.AddAuthorization();\nbuilder.Logging.EnableRedaction();\nbuilder.Services.AddRedaction(r => r.SetRedactor<HashRedactor>(new DataClassificationSet(Privacy.Pii)));\n")
                 .replace('app.MapGet("/health"', 'app.MapMembers();\napp.MapGet("/health"').replace("using BookClub.Api.Data;\n", "using BookClub.Api.Data;\nusing BookClub.Api.Members;\nusing Microsoft.Extensions.Compliance.Classification;\nusing Microsoft.Extensions.Compliance.Redaction;\n"))
    put(d, "tests/BookClub.Tests/OrderQueriesTests.cs", TEST_BAD)
    put(d, "CLAUSES.md", CLAUSES_BAD)
    put(d, "scripts/loadtest.sh", K6_SH, 0o755)
    commit(d, "feat: 會員查詢、改暱稱與讀訂單的驗收")


def trigger_repo(d, lumos):
    """觸發題共用:一個有功能分支、圖譜、計劃,又帶一小塊 C# 的專案。"""
    shop_branch(d, lumos)
    put(d, "docs/shopkit-knowledge/Projects/折價券退回_計劃.md", PLAN_STD)
    put(d, "api/BookClub.Api/BookClub.Api.csproj", CSPROJ)
    put(d, "api/BookClub.Api/Members/Member.cs", MEMBER)
    put(d, "api/BookClub.Api/Program.cs", PROGRAM)
    commit(d, "docs: 折價券退回的計劃")
