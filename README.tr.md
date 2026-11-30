# NextSupport

[English](README.md) · [Deutsch](README.de.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md)

> Uygulama kodu ve yerel Compose projesi şu anda Framework içinde kalmaktadır; bağımsız kod aktarımı ve doğrulaması ayrı çalışmadır. Bu depo çalışan bir kurulum iddiasında bulunmaz.
>
> [Kaynak tanım](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextSupport/README.tr.md)

- **Bağımsız ürün deposu:** [NextSupport](https://github.com/human-centered-computing/nextsupport)

Uygulama kodu ve yerel Compose projesi şu anda Framework içinde kalmaktadır; bağımsız kod aktarımı ve doğrulaması ayrı çalışmadır. Bu depo çalışan bir kurulum iddiasında bulunmaz.

Bu modül ayrı kurulur ve ortak NextID girişini kullanır. Harran ayarları ve marka dosyaları yalnızca özel NextConfig deposunun harran.edu.tr dizininden okunur. 30 Kasım 2026 tarihinde yerel giriş ve servis kontrolleri yapıldı. Gerçek kullanıcılar ve canlı veriler taşınmadı; canlı sisteme geçiş yapılmadı. Ayrıntılar ve kaynak geçmişi için İngilizce README ile migration-provenance.json dosyasına bakın.

## Kaynak ve Docker komutları

Ürün kaynağı bu bağımsız depodadır. Framework tanım ve mimari başvurusudur. Harran ayarları NextConfig altından alınır.

```bash
docker build -t hcc/nextsupport:local .
cd ../nextconfig/harran.edu.tr/NextSupport
./run.sh up -d --build
# Hazırlık sonrası eşdeğer Docker komutu:
docker compose --env-file .runtime/deployment.env -f docker-compose.yml up -d --build
```

Parolalar ve TLS anahtarları Git'e veya imaja yazılmaz. Her modül ayrı proje/veritabanı yaşam döngüsüne sahiptir; ortak giriş NextID üzerinden yapılır.

## Alan adıyla yerel çalıştırma

```bash
cd ../nextconfig/harran.edu.tr/NextSupport
./run.sh up -d --build
```

Tüm kaynaklar sabitlenmiş HCC depo sürümlerinden alınır; eski NETXLIFE klasörü çalışma bağımlılığı değildir. Yerel alan adı ve sertifika kurulumundaki yönetici adımı NextConfig içinde açıklanır. Yeni adresler https://nextlife.harran.edu.tr ve https://nextid.harran.edu.tr olacaktır.
