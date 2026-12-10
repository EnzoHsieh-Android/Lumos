using System.Text;
using Microsoft.Extensions.Configuration;
using Microsoft.IdentityModel.Tokens;

namespace Samples.Good;

// ★已知誤報★:金鑰是從設定讀的,卻會被停放級的 cs-auth-tvp-literal-signing-key 命中——
// 規則只看引數裡有沒有字面字串,分不出那個字串是金鑰本身還是設定鍵名。
// 留著當「這條為什麼不接閘」的證據;自檢(--fp-must-hit)要求它一定被停放級命中、而且不被接閘與覆核級命中。
public class KnownFalsePositiveConfigKey
{
    public SymmetricSecurityKey Build(IConfiguration config)
    {
        return new SymmetricSecurityKey(Encoding.UTF8.GetBytes(config["Jwt:SigningKey"]!));
    }
}
