using System.Net.Http;
using System.Net.Security;

namespace Samples.Good;

public class CertValidationKept
{
    public HttpClientHandler Default()
    {
        return new HttpClientHandler();                      // 不設回呼就是預設驗證
    }

    public HttpClientHandler Pinned(string thumbprint)
    {
        return new HttpClientHandler
        {
            ServerCertificateCustomValidationCallback = (message, cert, chain, errors) =>
                errors == SslPolicyErrors.None && cert != null && cert.Thumbprint == thumbprint,
        };
    }
}
