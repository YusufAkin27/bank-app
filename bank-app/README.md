# Banka Uygulaması – Frontend

React tabanlı banka uygulaması arayüzü. Backend API ile haberleşerek giriş, hesap, kart ve adres işlemlerini sunar.

## Özellikler

- **Kimlik doğrulama**: Giriş, kayıt, şifre sıfırlama
- **Doğrulama**: E-posta ve giriş doğrulama kodları
- **Ana sayfa**: Hesap özeti ve hızlı işlemler
- **Profil**: Görüntüleme ve düzenleme
- **Adres yönetimi**: Adres ekleme ve listeleme
- **İletişim yönetimi**: Kişi listesi
- **Banka kartı**: Banka kartı oluşturma
- **Ayarlar**: Uygulama ayarları

## Teknolojiler

- React 18
- Chakra UI
- React Router 6
- Formik & Yup
- Axios
- Framer Motion

## Gereksinimler

- Node.js (v14+)
- npm veya yarn
- Çalışan backend API

## Kurulum

```bash
npm install
npm start
```

Varsayılan adres: [http://localhost:3000](http://localhost:3000)

## Scriptler

| Komut | Açıklama |
|-------|----------|
| `npm start` | Geliştirme sunucusu (port 3000) |
| `npm run build` | Production build |
| `npm test` | Testler |

## Proje Yapısı

```
src/
├── components/   # Navbar, Card, Accounts, vb.
├── context/      # AuthContext
├── pages/        # Sayfa bileşenleri
├── services/     # API servisleri
├── App.js
└── index.js
```

## Rotalar

| Rota | Sayfa |
|------|--------|
| `/` | Giriş |
| `/register` | Kayıt |
| `/forgot-password` | Şifremi unuttum |
| `/reset-password/*` | Şifre sıfırlama |
| `/home` | Ana sayfa |
| `/verifyCode` | E-posta doğrulama |
| `/verifyLoginCode` | Giriş doğrulama |
| `/profile`, `/profile-edit` | Profil |
| `/setting` | Ayarlar |
| `/address-management`, `/createAddress` | Adres |
| `/contact-management` | İletişim |
| `/createDebitCard` | Kart oluşturma |
| `/termsPage` | Kullanım koşulları |

## Backend

API istekleri backend’e (`/bank/...` endpoint’leri) gider. Backend’in çalışır ve CORS ayarlarının frontend’e izin verir durumda olması gerekir.
