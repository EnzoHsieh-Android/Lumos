using System.Net.Http;

namespace Samples.Bad;

public class CertValidationDisabled
{
    public HttpClientHandler AcceptAll()
    {
        return new HttpClientHandler { ServerCertificateCustomValidationCallback = (message, cert, chain, errors) => true };   // BAD
    }

    public HttpClientHandler Dangerous()
    {
        var handler = new HttpClientHandler();
        handler.ServerCertificateCustomValidationCallback = HttpClientHandler.DangerousAcceptAnyServerCertificateValidator;      // BAD
        return handler;
    }

    public HttpClientHandler AcceptAllWrapped()
    {
        var handler = new HttpClientHandler();
        handler.ServerCertificateCustomValidationCallback =                                                                      // BAD:等號後換行(自動排版常見)
            (message, cert, chain, errors) => true;
        return handler;
    }

    public HttpClientHandler AcceptAllArrowWrapped()
    {
        return new HttpClientHandler
        {
            ServerCertificateCustomValidationCallback = (message, cert, chain, errors)                                           // BAD:參數列後換行
                => true,
        };
    }
}
