# Modern Network Access Control (NAC) System

Bu proje, yerel ağ güvenliğini ve kimlik doğrulamasını sağlamak amacıyla geliştirilmiş kapsamlı bir AAA (Authentication, Authorization, Accounting) mimarisidir. FreeRADIUS'un esnek yönlendirme yeteneklerini, FastAPI'nin modern ve asenkron backend gücü ile birleştirerek dinamik bir Policy Engine (Kural Motoru) altyapısı sunar.

## Özellikler
- **FreeRADIUS 3.2**: Ağa bağlantı (`802.1X` vs) isteklerini karşılayan protokol yönetim aracı.
- **FastAPI Policy Engine**: Ağ yetkilendirme ve kısıtlama kararlarını (`rlm_rest` ile) dinamik olarak sağlayan ve kontrol eden yapı.
- **Kimlik Doğrulama:** PAP (Şifre tabanlı) ve opsiyonel bonus olan MAB (MAC Adresi tabanlı yetkilendirme) desteklenmektedir. 
- **Security Check:** Brute-Force ataklarına karşı Redis üzerinden saniye kısıtlaması (Rate Limiting).
- **Accounting Logging:** Kullanıcı oturum süreleri ve veri kullanımları PostgreSQL'e yazılmakta, anlık oturumlar Redis'te cachelenmektedir.

## Kurulum ve Çalıştırma
Projeyi çalıştırmak için sisteminizde sadece `Docker` ve `Docker Compose` kurulu olmalıdır. Harici bir veri tabanı yönetimi gerekmez.

1. Kurulum klasörüne girin ve aşağıdaki komutu terminalden çalıştırın:
```bash
docker compose up -d --build
```
2. Servislerin sağlıklı `(healthy)` bir şekilde bağlandıklarından emin olmak için:
```bash
docker compose ps
```

## Test Adımları

Sistemin kurulduğundan ve AAA bileşenlerinin (PostgreSQL vs) doğru çalıştığından emin olmak için aşağıdaki CLI araçlarını Containerların içinden çağırabilirsiniz:

### 1- PAP (Şifreli) Doğrulaması (radtest)
PostgreSQL otomatik yapılandırıldığında varsayılan bir kullanıcı (`testuser`, şifre: `testpass123`) yaratılır. Şu komutla test edebilirsiniz:
```bash
docker exec -it nac_freeradius radtest testuser testpass123 localhost 0 testing123
```
*Beklenen Sonuç: `Access-Accept` mesajı dönecektir.*

### 2- MAB (MAC Adresi) Doğrulaması (radclient)
Akılsız cihazlarda MAC tabanlı doğrulama için pakette sadece MAC adresini şu şekilde simüle edebilirsiniz:
```bash
echo "User-Name=AA:BB:CC:00:11:22, User-Password=AA:BB:CC:00:11:22, Calling-Station-Id=AA:BB:CC:00:11:22" | docker exec -i nac_freeradius radclient localhost auth testing123
```
*Beklenen Sonuç: `Access-Accept`*

### 3- Accounting (Oturum Yönetimi) Testi
Yeni bağlanan bir kullanıcının Başlama (Start) paketini ağ cihazı ağzından gönderelim:
```bash
echo "User-Name=testuser, Acct-Session-Id=12345, Acct-Status-Type=Start, NAS-IP-Address=10.0.0.1" | docker exec -i nac_freeradius radclient localhost acct testing123
```

Kayıtlı aktif oturumların Redis cache üzerinden sorgulanması için yerleşik API'ı görüntüleyebilirsiniz. (Loglardan ve DB'den bağımsız gerçek zamanlı tepki verir):
```bash
curl http://localhost:8000/sessions/active
```
