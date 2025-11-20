# 📱 Telegram Web Manager

Modern, şık ve güvenli Telegram üye yönetim web uygulaması. Dark gradient tema ile tasarlanmış, tamamen web tabanlı arayüz.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-cyan.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Özellikler

- 🚀 **Hızlı Transfer**: Gruplar arası otomatik üye transferi
- 🎨 **Modern UI**: Dark gradient TailwindCSS tasarım
- 🔒 **Güvenli**: 2FA desteği ve şifreli session yönetimi
- 📊 **Real-time**: Canlı ilerleme takibi ve loglar
- 💾 **Veritabanı**: SQLite ile tam log/history
- 🌐 **Web Tabanlı**: Kurulum gerektirmez, sadece tarayıcı

## 🎯 Özellikler Detay

### 🔐 Güvenlik
- Telegram 2 Faktörlü Doğrulama (2FA) desteği
- Şifreli session dosyaları
- Güvenli API credential yönetimi

### ⚡ Performans
- Asenkron Telegram işlemleri
- WebSocket real-time updates
- Akıllı rate limiting
- Ayarlanabilir bekleme süreleri

### 📈 Analytics
- Transfer geçmişi kayıtları
- Başarı/Başarısızlık istatistikleri
- Detaylı log kayıtları
- Grup yönetimi

## 🛠️ Kurulum

### Gereksinimler
- Python 3.8 veya üzeri
- pip (Python package manager)

### Adımlar

1. **Repository'yi klonlayın**
```bash
git clone <repo-url>
cd telegramb
```

2. **Virtual environment oluşturun** (Önerilen)
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows
```

3. **Bağımlılıkları yükleyin**
```bash
pip install -r requirements.txt
```

4. **Environment değişkenlerini ayarlayın**
```bash
cp .env.example .env
# .env dosyasını düzenleyin ve SECRET_KEY'i değiştirin
```

5. **Uygulamayı başlatın**
```bash
python app.py
```

6. **Tarayıcınızda açın**
```
http://localhost:5000
```

## 📖 Kullanım

### 1. Telegram API Credentials
- [my.telegram.org](https://my.telegram.org) adresinden API ID ve API Hash alın
- Login sayfasında credentials'ları girin

### 2. Giriş Yapma
- Telefon numaranızı girin (+905xxxxxxxxx formatında)
- Telegram'dan gelen SMS kodunu girin
- 2FA aktifse şifrenizi girin

### 3. Üye Transfer
- Dashboard'dan "Start Transfer" seçin
- Kaynak grup linki/username girin
- Hedef grup linki/username girin
- Bekleme süresini ayarlayın (önerilen: 3-5 saniye)
- "Start Transfer" butonuna tıklayın
- Canlı ilerlemeyi takip edin

## 📁 Proje Yapısı

```
telegramb/
├── app.py                 # Flask ana uygulama
├── config.py              # Konfigürasyon
├── database.py            # Veritabanı yardımcıları
├── models.py              # SQLAlchemy modelleri
├── telegram_service.py    # Telegram client yönetimi
├── requirements.txt       # Python bağımlılıkları
├── .env                   # Environment değişkenleri
├── .gitignore            # Git ignore
├── README.md             # Bu dosya
├── templates/            # HTML şablonları
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── transfer.html
│   ├── groups.html
│   ├── history.html
│   └── settings.html
├── static/               # Statik dosyalar
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       └── transfer.js
├── sessions/             # Telegram session files
└── instance/             # SQLite veritabanı
```

## ⚙️ Ayarlar

### Bekleme Süresi
- **Önerilen**: 3-5 saniye
- **Minimum**: 1 saniye
- **Risk**: Çok kısa süreler spam tespitine neden olabilir

### Rate Limiting
- Telegram API limitlerini aşmamak için dikkatli olun
- Spam tespit edilirse hesabınız geçici olarak kısıtlanabilir

## 🔧 Geliştirme

### Debug Modu
```bash
# .env dosyasında
DEBUG=True
```

### Database Reset
```bash
rm -rf instance/
python app.py  # Yeni veritabanı oluşturulur
```

## ⚠️ Önemli Notlar

1. **Spam Koruması**: Telegram'ın rate limit kurallarına uyun
2. **Yetkilendirme**: Hedef grupta admin yetkisi gereklidir
3. **Gizlilik**: Bazı kullanıcıların gizlilik ayarları eklemeyi engelleyebilir
4. **Session Güvenliği**: Session dosyalarını güvende tutun
5. **Production**: Production'da SECRET_KEY'i mutlaka değiştirin

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit edin (`git commit -m 'Add amazing feature'`)
4. Push edin (`git push origin feature/amazing-feature`)
5. Pull Request açın

## 📄 Lisans

Bu proje MIT lisansı altında lisanslanmıştır.

## 🙏 Teşekkürler

- [Telethon](https://github.com/LonamiWebs/Telethon) - Telegram client library
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [TailwindCSS](https://tailwindcss.com/) - CSS framework

## 📞 Destek

Sorunlar için GitHub Issues kullanın.

---

**⚡ Made with 💜 by Modern Web Development**
