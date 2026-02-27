# Banka Uygulaması – Backend

Spring Boot tabanlı banka uygulaması REST API’si. Müşteri, hesap, kart, adres ve transfer işlemlerini yönetir.

## Özellikler

- **Kimlik doğrulama**: JWT, kayıt, giriş, şifre sıfırlama
- **Doğrulama kodları**: E-posta (Mail) ve SMS (Twilio)
- **Hesaplar**: Vadesiz (checking) ve vadeli (saving) hesaplar
- **Kartlar**: Kredi kartı ve banka kartı (debit)
- **Adres yönetimi**: Müşteri adresleri
- **Transfer**: Para transferi
- **API dokümantasyonu**: Swagger (Springdoc OpenAPI)

## Teknolojiler

- Java 17
- Spring Boot 2.6.7
- Spring Security + JWT (Auth0 java-jwt)
- Spring Data JPA
- PostgreSQL (geliştirme için H2 kullanılabilir)
- Spring Mail, Twilio
- Springdoc OpenAPI (Swagger UI)
- Lombok

## Gereksinimler

- JDK 17
- Maven 3.6+
- PostgreSQL 12+ (veya H2)

## Kurulum

1. PostgreSQL’de `bankApp` veritabanını oluşturun (veya `application.properties` içinde H2 kullanın).

2. `src/main/resources/application.properties` dosyasını kendi ortamınıza göre düzenleyin:
   - Veritabanı URL, kullanıcı adı ve şifre
   - JWT secret ve süre
   - Twilio (SMS) ve mail ayarları

3. Projeyi derleyip çalıştırın:

```bash
mvn clean install
mvn spring-boot:run
```

Varsayılan port: **8080**

## API Endpoint’leri (özet)

| Base path | Açıklama |
|-----------|----------|
| `/bank/authentication` | Giriş, kayıt, şifre sıfırlama |
| `/bank/customers` | Müşteri işlemleri |
| `/bank/accounts/checkingAccounts` | Vadesiz hesaplar |
| `/bank/accounts/savingAccounts` | Vadeli hesaplar |
| `/bank/cards/debitCard` | Banka kartları |
| `/bank/...` (CreditCard) | Kredi kartları |
| `/bank/address` | Adres yönetimi |
| `/bank/transfer` | Transfer işlemleri |

## Swagger UI

Uygulama çalışırken API dokümantasyonu:

- **Swagger UI**: [http://localhost:8080/swagger-ui.html](http://localhost:8080/swagger-ui.html)

## Proje Yapısı (özet)

```
src/main/java/com/example/finalproject/
├── address/           # Adres
├── checkingAccount/   # Vadesiz hesap
├── common/            # Ortak (güvenlik, JWT, base entity)
├── creditCard/        # Kredi kartı
├── customer/          # Müşteri, auth, roller
├── debitCard/         # Banka kartı
├── email/             # E-posta
├── savingAccount/     # Vadeli hesap
├── transfer/          # Transfer
├── validation/        # Validasyon (TC, e-posta, telefon, şifre)
└── verificationCode/ # Doğrulama kodu
```

## Test

```bash
mvn test
```

## Notlar

- Hassas bilgileri (şifre, JWT secret, Twilio token vb.) `application.properties` içinde tutmayın; production’da ortam değişkeni veya secret manager kullanın.
- CORS, frontend’in çalıştığı origin’e (örn. `http://localhost:3000`) izin verecek şekilde yapılandırılmalıdır.
