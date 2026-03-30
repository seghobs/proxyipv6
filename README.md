# 🌐 IPv6 Proxy Manager v4.0

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3%2B-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlite.org)
[![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-00d4ff?style=flat-square)](https://socket.io)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

**IPv6 Proxy Manager**, sunucunuzdaki IPv6 adreslerini kullanarak toplu HTTP/SOCKS5/Squid proxy oluşturmak, yönetmek ve izlemek için geliştirilmiş kapsamlı bir Flask web uygulamasıdır.

---

## 📋 İçindekiler

- [Özellikler](#-özellikler)
- [Mimari](#-mimari)
- [Gereksinimler](#-gereksinimler)
- [Kurulum](#-kurulum)
- [Yapılandırma](#️-yapılandırma)
- [Kullanım](#-kullanım)
- [Proje Yapısı](#-proje-yapısı)
- [Modüller](#-modüller)
- [API Referansı](#-api-referansı)
- [Veritabanı Şeması](#-veritabanı-şeması)
- [Güvenlik](#-güvenlik)
- [Sorun Giderme](#-sorun-giderme)
- [Geliştirme](#-geliştirme)

---

## ✨ Özellikler

### Proxy Yönetimi
- 🔄 **Toplu Proxy Üretimi** — Tek tıkla 10.000'e kadar IPv6 proxy oluşturma
- 🌍 **Çoklu Protokol** — HTTP, SOCKS5 ve Squid proxy desteği
- 🔐 **Kimlik Doğrulamalı Proxy** — Kullanıcı adı/şifre korumalı proxy seçeneği
- 📊 **Multi-Subnet** — Birden fazla IPv6 subnet üzerinden proxy dağıtımı
- ⚡ **Hız Testi** — Proxy performansı ölçümü (latency, throughput)
- 💚 **Sağlık Kontrolü** — Otomatik proxy sağlık izleme

### Web Arayüzü
- 🎨 **Modern Dark Theme** — Inter font, glassmorphism efektleri, gradient tasarım
- 📡 **Real-time WebSocket** — Anlık istatistik güncellemeleri
- 📱 **Responsive Tasarım** — Bootstrap 5 ile tam uyumlu
- 🔔 **Bildirim Sistemi** — Toast bildirimleri
- 📈 **Dashboard** — Canlı grafikler ve özet istatistikler

### Sistem Yönetimi
- 👤 **Kullanıcı Yönetimi** — Rol tabanlı erişim kontrolü (admin/user)
- 🛡️ **Rate Limiting** — API istek sınırlaması (100 istek/dakika)
- 📝 **Detaylı Loglama** — Tüm işlemlerin kayıt altına alınması
- 💾 **Yedekleme/Geri Yükleme** — Otomatik ve manuel yedekleme
- 🚫 **Kara Liste** — IP bazlı erişim engelleme
- 📊 **Raporlama** — Günlük, aylık ve performans raporları

---

## 🏗 Mimari

```
┌───────────────────────────────────────────────────────┐
│                    Web Tarayıcı                        │
│           (Bootstrap 5 + JavaScript + WebSocket)       │
└──────────────────────┬────────────────────────────────┘
                       │ HTTP / WebSocket
┌──────────────────────▼────────────────────────────────┐
│                  Flask App (app.py)                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │   Auth   │ │  Proxy   │ │Blacklist │ │  Backup  │ │
│  │ Blueprint│ │ Blueprint│ │Blueprint │ │Blueprint │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ │
│  ┌────┴─────┐ ┌────┴─────┐ ┌────┴─────┐ ┌────┴─────┐ │
│  │ SpeedTst │ │  Health  │ │  Logger  │ │ Reports  │ │
│  │ Blueprint│ │ Blueprint│ │Blueprint │ │Blueprint │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┴─────┘ │
│  ┌────┴─────┐ ┌────┴─────┐ ┌────┴─────┐               │
│  │Dashboard │ │WebSocket │ │RateLimt  │               │
│  │ Blueprint│ │ SocketIO │ │Middleware│               │
│  └──────────┘ └──────────┘ └──────────┘               │
└──────────────────────┬────────────────────────────────┘
                       │
┌──────────────────────▼────────────────────────────────┐
│              SQLite Database (WAL Mode)                 │
│   proxies │ users │ blacklist │ backups │ logs │ stats  │
└───────────────────────────────────────────────────────┘
```

---

## 📦 Gereksinimler

### Yazılım
| Bileşen | Minimum Versiyon | Açıklama |
|---------|-----------------|----------|
| Python | 3.8+ | Ana çalışma ortamı |
| Flask | 2.3+ | Web framework |
| Flask-SocketIO | 5.3+ | WebSocket desteği |
| Requests | 2.31+ | HTTP istemci |
| Werkzeug | 2.3+ | Güvenlik araçları |

### Proxy Servisleri (Üretim — Linux)
| Servis | Amaç |
|--------|------|
| 3proxy | HTTP/SOCKS5 proxy sunucusu |
| Squid | Squid proxy sunucusu |

> **Not:** Windows ortamında Demo modu ile 3proxy/Squid olmadan arayüzü test edebilirsiniz.

---

## 🚀 Kurulum

### 1. Depoyu Klonlayın

```bash
git clone <repo-url> proxy_olusturuc
cd proxy_olusturuc
```

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

veya

```bash
pip install flask flask-socketio requests werkzeug
```

### 3. Uygulamayı Başlatın

#### Geliştirme / Demo Modu (Windows & Linux)
```bash
python app.py
```

#### Demo Modu (In-memory DB)
```bash
python app.py --demo
```

#### Üretim Modu (Linux — Root gerekli)
```bash
sudo FLASK_ENV=production python app.py --port 8080
```

#### Özel Port ile
```bash
python app.py --port 8080 --host 0.0.0.0
```

### 4. Tarayıcıda Açın

```
http://localhost:5000
```

**Varsayılan giriş bilgileri:**
| Alan | Değer |
|------|-------|
| Kullanıcı Adı | `admin` |
| Şifre | `admin123` |

> ⚠️ **Önemli:** İlk girişten sonra şifrenizi mutlaka değiştirin!

---

## ⚙️ Yapılandırma

### Ortam Değişkenleri

Tüm ayarlar ortam değişkenleri aracılığıyla özelleştirilebilir:

| Değişken | Varsayılan | Açıklama |
|----------|-----------|----------|
| `FLASK_ENV` | `development` | Ortam: `development`, `production`, `demo` |
| `SECRET_KEY` | Otomatik üretilir | Flask oturum anahtarı |
| `DB_FILE` | Platform'a göre (aşağıya bakın) | SQLite veritabanı dosya yolu |
| `LOG_FILE` | Platform'a göre | Log dosyası yolu |
| `BACKUP_DIR` | Platform'a göre | Yedekleme dizini |
| `HOST` | `0.0.0.0` | Sunucu adresi |
| `PORT` | `5000` | Sunucu portu |
| `LOG_LEVEL` | `INFO` | Log seviyesi |
| `DEMO_MODE` | `false` | Demo modu |

### Platform Bazlı Varsayılan Yollar

| Dosya | Windows | Linux |
|-------|---------|-------|
| Veritabanı | `./data/proxy_manager.db` | `/etc/ipv6proxy/proxy_manager.db` |
| Log | `./logs/manager.log` | `/var/log/ipv6proxy/manager.log` |
| Yedekler | `./data/backups/` | `/etc/ipv6proxy/backups/` |
| Kara Liste | `./data/blacklist.txt` | `/etc/ipv6proxy/blacklist.txt` |

### Konfigürasyon Profilleri

| Profil | `FLASK_ENV` | Debug | Demo | Veritabanı |
|--------|-------------|-------|------|-----------|
| **DevelopmentConfig** | `development` | ✅ | ✅ | Dosya |
| **ProductionConfig** | `production` | ❌ | ❌ | Dosya |
| **DemoConfig** | `demo` | ✅ | ✅ | In-memory `:memory:` |

### Diğer Yapılandırma Parametreleri

```python
# Rate Limiting
RATE_LIMIT_ENABLED = True       # Rate limiting açık/kapalı
RATE_LIMIT_REQUESTS = 100       # Pencere başına maksimum istek
RATE_LIMIT_WINDOW = 60          # Pencere süresi (saniye)

# Sağlık Kontrolü
HEALTH_CHECK_INTERVAL = 300     # Otomatik kontrol aralığı (saniye)
HEALTH_CHECK_TIMEOUT = 10       # Kontrol zaman aşımı (saniye)

# WebSocket
WS_PING_INTERVAL = 25           # Ping aralığı (saniye)
WS_PING_TIMEOUT = 60            # Ping zaman aşımı (saniye)

# Proxy Varsayılanları
DEFAULT_PROXY_COUNT = 100       # Varsayılan proxy sayısı
DEFAULT_PROXY_PORT = 3128       # Varsayılan başlangıç portu
DEFAULT_PROXY_TYPE = 'http'     # Varsayılan proxy tipi

# Yedekleme
BACKUP_RETENTION_DAYS = 30      # Yedek saklama süresi (gün)
AUTO_BACKUP_ENABLED = False     # Otomatik yedekleme
AUTO_BACKUP_INTERVAL = 86400    # Yedekleme aralığı (saniye)
```

---

## 📖 Kullanım

### Proxy Üretme
1. Dashboard'dan **"Yeni Proxy"** butonuna tıklayın
2. Parametreleri girin:
   - **Proxy Sayısı:** 1 — 10.000
   - **Başlangıç Portu:** 3128 (varsayılan)
   - **Proxy Tipi:** HTTP / SOCKS5 / Squid
   - **Subnet:** Kullanılacak IPv6 subnet'i
   - **Kimlik Doğrulama:** İsteğe bağlı kullanıcı adı/şifre
3. **"Üret"** butonuyla proxy'leri oluşturun

### Proxy Yönetimi
- **Proxy Listesi** sayfasından tüm proxy'leri görüntüleyin
- Her proxy için: Durdur/Başlat, Sil, Hız Testi, Sağlık Kontrolü
- Toplu silme ve filtreleme özellikleri

### Kara Liste
- IP adresi veya aralığı bazında engelleme
- Toplu ekleme (bulk add) desteği
- İçe/Dışa aktarma

### Yedekleme
- Manuel yedek alma
- Otomatik yedekleme zamanlama
- Geçmiş yedeklerden geri yükleme
- Yedek dosyasını indirme

### Raporlar
- **Genel Bakış:** Toplam proxy, aktif/pasif dağılımı
- **Trafik Raporu:** Günlük/haftalık istek ve bant genişliği
- **Performans Raporu:** Latency ortalamaları, hata oranları
- **Sağlık Raporu:** Proxy durumu dağılımı
- **Kullanım Raporu:** Kullanıcı aktiviteleri

---

## 📂 Proje Yapısı

```
proxy_olusturuc/
│
├── app.py                      # Ana Flask uygulaması ve giriş noktası
├── config.py                   # Yapılandırma sınıfları (platform bağımsız)
├── requirements.txt            # Python bağımlılıkları
├── README.md                   # Bu dosya
│
├── models/
│   ├── __init__.py
│   └── database.py             # SQLite veritabanı ORM katmanı
│
├── modules/
│   ├── __init__.py             # Modül dışa aktarımları
│   ├── auth.py                 # Kimlik doğrulama & kullanıcı yönetimi
│   ├── proxy.py                # Proxy oluşturma, silme, yönetim
│   ├── blacklist.py            # IP kara liste yönetimi
│   ├── backup.py               # Yedekleme & geri yükleme
│   ├── ipv6.py                 # IPv6 adres tespiti & yönetimi
│   ├── speedtest.py            # Proxy hız testi & benchmark
│   ├── health.py               # Proxy sağlık kontrolü
│   ├── logger.py               # Loglama & log yönetimi
│   ├── reports.py              # Raporlama & istatistik
│   ├── dashboard.py            # Dashboard verileri & sistem bilgisi
│   ├── websocket.py            # WebSocket event'leri & real-time yayın
│   └── rate_limit.py           # API istek sınırlaması
│
├── templates/
│   ├── base.html               # Ana şablon (sidebar, header, footer)
│   ├── login.html              # Giriş sayfası
│   ├── index.html              # Ana dashboard sayfası
│   ├── dashboard.html          # Detaylı dashboard
│   ├── proxies.html            # Proxy listesi & yönetim
│   ├── blacklist.html          # Kara liste yönetimi
│   ├── health.html             # Sağlık kontrolü sayfası
│   ├── backup.html             # Yedekleme sayfası
│   ├── logs.html               # Log görüntüleme
│   ├── reports.html            # Rapor sayfası
│   ├── settings.html           # Ayarlar sayfası
│   ├── 404.html                # 404 Hata sayfası
│   ├── 500.html                # 500 Hata sayfası
│   └── modals/
│       └── generate.html       # Proxy üretme modal'ı
│
├── static/
│   ├── css/
│   │   └── style.css           # Ana stil dosyası (Dark Theme)
│   └── js/
│       ├── common.js           # Ortak fonksiyonlar (API, toast, logout)
│       ├── dashboard.js        # Dashboard JS
│       ├── proxy.js            # Proxy yönetim JS
│       ├── blacklist.js        # Kara liste JS
│       ├── backup.js           # Yedekleme JS
│       ├── health.js           # Sağlık kontrolü JS
│       ├── logs.js             # Log görüntüleme JS
│       ├── reports.js          # Raporlama JS
│       └── settings.js         # Ayarlar JS
│
└── data/                       # (Otomatik oluşturulur — Windows)
    ├── proxy_manager.db        # SQLite veritabanı
    └── backups/                # Yedekleme dosyaları
```

---

## 🧩 Modüller

### AuthModule (`/auth`)
Kimlik doğrulama ve kullanıcı yönetiminden sorumludur.

| Özellik | Açıklama |
|---------|----------|
| Oturum Yönetimi | Flask session tabanlı, 24 saat geçerli |
| Şifre Güvenliği | `werkzeug.security` ile PBKDF2 SHA256 hash |
| CSRF Koruması | Her oturum için benzersiz CSRF token |
| Rol Sistemi | `admin` ve `user` rolleri |
| Varsayılan Admin | İlk çalıştırmada otomatik oluşturulur |

### ProxyModule (`/api/proxy`)
Proxy yaşam döngüsü: oluşturma, silme, toggle, bulk işlemleri.

| Özellik | Açıklama |
|---------|----------|
| Toplu Üretim | Tek seferde 10.000'e kadar proxy |
| Çakışma Tespiti | IPv6/port duplicate kontrolü |
| Konfigürasyon | 3proxy / Squid otomatik yapılandırma |
| Bulk Silme | Çoklu proxy toplu silme |

### BlacklistModule (`/api/blacklist`)
IP bazlı engelleme listesi yönetimi.

| Özellik | Açıklama |
|---------|----------|
| Tek/Toplu Ekleme | Tek IP veya liste olarak ekleme |
| Arama | IP bazlı filtreleme |
| İçe/Dışa Aktarma | JSON formatında import/export |

### BackupModule (`/api/backup`)
Veritabanı ve konfigürasyon yedekleme/geri yükleme.

| Özellik | Açıklama |
|---------|----------|
| Manuel Yedekleme | İsteğe bağlı yedek oluşturma |
| Otomatik Yedekleme | Zamanlı yedekleme görevi |
| Geri Yükleme | Mevcut yedeklerden geri yükleme |
| İndirme | Yedek dosyasını `.tar.gz` olarak indirme |
| Temizlik | Eski yedekleri otomatik silme |

### IPv6Module (`/api/ipv6`)
IPv6 adres tespiti, ekleme, kaldırma ve subnet yönetimi.

| Özellik | Açıklama |
|---------|----------|
| Otomatik Tespit | Sistem IPv6 adreslerini keşfetme |
| Arayüz Listesi | Ağ arayüzlerini listeleme |
| Adres Yönetimi | Dinamik IPv6 adresi ekleme/kaldırma |
| Subnet Üretimi | Baz adresten yeni adres oluşturma |
| Önbellek | Tespit sonuçlarını cache'leme |

### SpeedTestModule (`/api/speedtest`)
Proxy performans ölçümü.

| Özellik | Açıklama |
|---------|----------|
| Tek Proxy Testi | Belirli bir proxy için hız ölçümü |
| Çoklu Test | Paralel test (ThreadPoolExecutor) |
| Benchmark | Birden fazla URL ile kapsamlı test |
| Leaderboard | En hızlı proxy sıralaması |
| Geçmiş | Test sonuç geçmişi |

### HealthModule (`/api/health`)
Proxy erişilebilirlik ve sağlık kontrolü.

| Özellik | Açıklama |
|---------|----------|
| Tek Kontrol | Belirli proxy sağlık kontrolü |
| Toplu Kontrol | Tüm aktif proxy'leri kontrol etme |
| Otomatik Kontrol | Arka plan sağlık izleme (thread) |
| Sağlık Raporu | Healthy/unhealthy dağılımı |
| Geçmiş | Kontrol sonuç geçmişi |

### LoggerModule (`/api/logs`)
Uygulama loglama ve log yönetimi.

| Özellik | Açıklama |
|---------|----------|
| Seviye Filtreleme | INFO, WARNING, ERROR, DEBUG |
| Modül Filtreleme | Modül bazlı log gösterimi |
| Tarih Aralığı | Zaman bazlı filtreleme |
| Arama | Mesaj içeriğinde arama |
| Dışa Aktarma | JSON formatında log export |
| Temizlik | Eski logları silme |

### ReportsModule (`/api/reports`)
İstatistik ve rapor oluşturma.

| Özellik | Açıklama |
|---------|----------|
| Genel Bakış | Sistem özet raporu |
| Trafik Raporu | Günlük bant genişliği ve istek istatistikleri |
| Performans Raporu | Latency ve hata analizleri |
| Sağlık Raporu | Proxy sağlık dağılımı |
| Kullanım Raporu | Kullanıcı aktivite özeti |
| Günlük/Aylık | Periyodik raporlar |

### DashboardModule (`/api/dashboard`)
Dashboard widget'ları için veri sağlayıcı.

| Özellik | Açıklama |
|---------|----------|
| İstatistikler | Proxy/trafik/IPv6 özet verileri |
| Sistem Bilgisi | Platform, Python versiyonu, bellek durumu |
| Grafik Verileri | Chart.js uyumlu veri formatı |
| Bildirimler | Sistem uyarıları (sağlıksız proxy, eski yedek vb.) |
| Son Aktivite | Son log kayıtları |

### WebSocketModule
Real-time veri yayını ve anlık iletişim.

| Özellik | Açıklama |
|---------|----------|
| Otomatik Yayın | Her 5 saniyede istatistik güncellemesi |
| API İstekleri | WebSocket üzerinden CRUD işlemleri |
| Bildirim | Anlık uyarı yayını |
| İstemci Takibi | Bağlı istemci sayısı |

### RateLimiter
API istek sınırlaması middleware'i.

| Özellik | Açıklama |
|---------|----------|
| Sliding Window | Kayan pencere algoritması |
| Admin Muafiyeti | Admin kullanıcılar muaf |
| Özel Limitler | Endpoint bazlı özel limit desteği |
| Durum Sorgulama | Kalan istek sayısı bilgisi |

---

## 📡 API Referansı

### Kimlik Doğrulama

| Endpoint | Method | Açıklama | Auth |
|----------|--------|----------|------|
| `POST /auth/login` | POST | Kullanıcı girişi | ❌ |
| `POST /auth/register` | POST | Yeni kullanıcı kaydı | ❌ |
| `POST /auth/logout` | POST | Oturum kapatma | ✅ |
| `GET /auth/profile` | GET | Kullanıcı profili | ✅ |
| `POST /auth/change-password` | POST | Şifre değiştirme | ✅ |
| `GET /auth/users` | GET | Kullanıcı listesi | 🔒 Admin |
| `GET /auth/token` | GET | CSRF token alma | ✅ |

#### Giriş Örneği
```bash
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

**Yanıt:**
```json
{
  "success": true,
  "user": {"id": 1, "username": "admin", "role": "admin"},
  "csrf_token": "abc123..."
}
```

---

### Proxy Yönetimi

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/proxy/list` | GET | Proxy listesi (sayfalı) |
| `POST /api/proxy/create` | POST | Yeni proxy oluştur |
| `GET /api/proxy/<id>` | GET | Proxy detayı |
| `DELETE /api/proxy/<id>` | DELETE | Proxy sil |
| `POST /api/proxy/<id>/toggle` | POST | Proxy aç/kapat |
| `POST /api/proxy/bulk-delete` | POST | Toplu silme |
| `POST /api/proxy/cleanup` | POST | Tüm proxy'leri temizle |
| `GET /api/proxy/stats/<id>` | GET | Proxy istatistikleri |
| `POST /api/proxy/check-duplicate` | POST | Çakışma kontrolü |

#### Proxy Listesi Parametreleri
| Parametre | Tip | Varsayılan | Açıklama |
|-----------|-----|-----------|----------|
| `page` | int | 1 | Sayfa numarası |
| `per_page` | int | 50 | Sayfa başına kayıt |
| `status` | string | — | Filtre: `active`, `stopped` |
| `type` | string | — | Filtre: `http`, `socks5`, `squid` |

#### Proxy Oluşturma Örneği
```bash
curl -X POST http://localhost:5000/api/proxy/create \
  -H "Content-Type: application/json" \
  -b "session=..." \
  -d '{
    "count": 100,
    "port_start": 3128,
    "type": "http",
    "subnet_index": 0,
    "auth": false
  }'
```

---

### Kara Liste

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/blacklist/list` | GET | Kara liste (sayfalı) |
| `POST /api/blacklist/add` | POST | IP ekle |
| `DELETE /api/blacklist/remove/<id>` | DELETE | IP kaldır |
| `GET /api/blacklist/check/<ip>` | GET | IP kontrol |
| `POST /api/blacklist/bulk-add` | POST | Toplu ekleme |
| `POST /api/blacklist/bulk-remove` | POST | Toplu silme |
| `POST /api/blacklist/clear` | POST | Listeyi temizle |
| `GET /api/blacklist/export` | GET | Dışa aktar |
| `POST /api/blacklist/import` | POST | İçe aktar |

---

### Yedekleme

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/backup/list` | GET | Yedek listesi |
| `POST /api/backup/create` | POST | Yeni yedek oluştur |
| `POST /api/backup/restore/<id>` | POST | Yedekten geri yükle |
| `GET /api/backup/download/<id>` | GET | Yedek dosyasını indir |
| `DELETE /api/backup/delete/<id>` | DELETE | Yedeği sil |
| `POST /api/backup/auto-backup` | POST | Otomatik yedekleme ayarla |
| `POST /api/backup/cleanup` | POST | Eski yedekleri temizle |

---

### IPv6

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/ipv6/detect` | GET | IPv6 tespit |
| `GET /api/ipv6/interfaces` | GET | Ağ arayüzleri |
| `GET /api/ipv6/addresses` | GET | IPv6 adres listesi |
| `POST /api/ipv6/add` | POST | IPv6 adresi ekle |
| `POST /api/ipv6/remove` | POST | IPv6 adresi kaldır |
| `POST /api/ipv6/subnet/generate` | POST | Subnet adresleri üret |
| `GET /api/ipv6/status` | GET | IPv6 durumu |

---

### Hız Testi

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `POST /api/speedtest/run` | POST | Hız testi başlat |
| `POST /api/speedtest/test/<id>` | POST | Tek proxy testi |
| `GET /api/speedtest/history/<id>` | GET | Test geçmişi |
| `POST /api/speedtest/benchmark` | POST | Kapsamlı benchmark |
| `GET /api/speedtest/leaderboard` | GET | En hızlı proxy'ler |

---

### Sağlık Kontrolü

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `POST /api/health/check/<id>` | POST | Tek proxy kontrolü |
| `POST /api/health/check-all` | POST | Tüm proxy'leri kontrol et |
| `GET /api/health/history/<id>` | GET | Kontrol geçmişi |
| `GET /api/health/status` | GET | Genel sağlık durumu |
| `POST /api/health/auto-check/start` | POST | Otomatik kontrolü başlat |
| `POST /api/health/auto-check/stop` | POST | Otomatik kontrolü durdur |
| `GET /api/health/auto-check/status` | GET | Otomatik kontrol durumu |
| `GET /api/health/unhealthy` | GET | Sağlıksız proxy listesi |
| `GET /api/health/report` | GET | Sağlık raporu |

---

### Loglar

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/logs/list` | GET | Log listesi (sayfalı, filtreli) |
| `GET /api/logs/modules` | GET | Modül listesi |
| `GET /api/logs/stats` | GET | Log istatistikleri |
| `POST /api/logs/clear` | POST | Logları temizle |
| `GET /api/logs/export` | GET | Logları dışa aktar |
| `GET /api/logs/<id>` | GET | Log detayı |
| `POST /api/logs/search` | POST | Log arama |
| `GET /api/logs/errors` | GET | Hata logları |
| `GET /api/logs/warnings` | GET | Uyarı logları |

---

### Raporlar

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/reports/overview` | GET | Genel bakış raporu |
| `GET /api/reports/traffic` | GET | Trafik raporu |
| `GET /api/reports/performance` | GET | Performans raporu |
| `GET /api/reports/health` | GET | Sağlık raporu |
| `GET /api/reports/usage` | GET | Kullanım raporu |
| `GET /api/reports/daily` | GET | Günlük rapor |
| `GET /api/reports/monthly` | GET | Aylık rapor |
| `GET /api/reports/export/<type>` | GET | Rapor dışa aktarma |

---

### Dashboard

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `GET /api/dashboard/stats` | GET | Dashboard istatistikleri |
| `GET /api/dashboard/quick-stats` | GET | Hızlı özet |
| `GET /api/dashboard/system-info` | GET | Sistem bilgileri |
| `GET /api/dashboard/recent-activity` | GET | Son aktiviteler |
| `GET /api/dashboard/chart-data` | GET | Grafik verileri |
| `GET /api/dashboard/notifications` | GET | Bildirimler |

---

### WebSocket Olayları

#### İstemci → Sunucu
| Olay | Açıklama |
|------|----------|
| `connect` | Bağlantı kurma |
| `disconnect` | Bağlantı kesme |
| `subscribe` | Kanal aboneliği |
| `unsubscribe` | Abonelik iptali |
| `ping` | Bağlantı kontrolü |
| `get_stats` | İstatistik isteği |
| `api_request` | API istekleri |

#### Sunucu → İstemci
| Olay | Açıklama |
|------|----------|
| `connected` | Bağlantı onayı |
| `stats_update` | İstatistik güncellemesi (her 5s) |
| `api_response` | API yanıtı |
| `notification` | Bildirim |
| `proxy_update` | Proxy durum değişikliği |
| `pong` | Ping yanıtı |

---

## 🗄 Veritabanı Şeması

### proxies
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | TEXT PK | Benzersiz proxy kimliği |
| ipv6 | TEXT | IPv6 adresi |
| port | INTEGER | Port numarası |
| type | TEXT | Proxy tipi (http/socks5/squid) |
| auth | INTEGER | Kimlik doğrulama (0/1) |
| username | TEXT | Kullanıcı adı |
| password | TEXT | Şifre |
| status | TEXT | Durum (active/stopped) |
| health_status | TEXT | Sağlık durumu (healthy/unhealthy/unknown) |
| created_at | TEXT | Oluşturulma tarihi |
| updated_at | TEXT | Güncellenme tarihi |
| subnet_index | INTEGER | Subnet indeksi |
| bytes_sent | INTEGER | Gönderilen byte |
| bytes_received | INTEGER | Alınan byte |
| request_count | INTEGER | İstek sayısı |

### users
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | Kullanıcı ID |
| username | TEXT UNIQUE | Kullanıcı adı |
| password_hash | TEXT | Hash'lenmiş şifre |
| email | TEXT | E-posta |
| role | TEXT | Rol (admin/user) |
| is_active | INTEGER | Aktif durumu |
| created_at | TEXT | Kayıt tarihi |
| last_login | TEXT | Son giriş |

### blacklist
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | Kayıt ID |
| ip | TEXT UNIQUE | Engellenen IP |
| reason | TEXT | Engelleme sebebi |
| added_at | TEXT | Eklenme tarihi |
| added_by | TEXT | Ekleyen kullanıcı |

### backups
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | Yedek ID |
| filename | TEXT | Dosya adı |
| filepath | TEXT | Dosya yolu |
| size | INTEGER | Dosya boyutu (byte) |
| created_at | TEXT | Oluşturulma tarihi |
| description | TEXT | Açıklama |

### logs
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | Log ID |
| level | TEXT | Seviye (INFO/WARNING/ERROR/DEBUG) |
| module | TEXT | Kaynak modül |
| message | TEXT | Log mesajı |
| details | TEXT | Detaylar (JSON) |
| ip_address | TEXT | İstemci IP |
| user_id | INTEGER | Kullanıcı ID (FK) |
| created_at | TEXT | Zaman damgası |

### stats
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | İstatistik ID |
| proxy_id | TEXT | Proxy ID (FK) |
| timestamp | TEXT | Zaman damgası |
| requests | INTEGER | İstek sayısı |
| bytes_in | INTEGER | Gelen byte |
| bytes_out | INTEGER | Giden byte |
| errors | INTEGER | Hata sayısı |
| latency | REAL | Gecikme (ms) |

### health_checks
| Sütun | Tip | Açıklama |
|-------|-----|----------|
| id | INTEGER PK | Kontrol ID |
| proxy_id | TEXT | Proxy ID (FK) |
| status | TEXT | Sonuç (healthy/unhealthy) |
| latency | REAL | Gecikme (ms) |
| error_message | TEXT | Hata mesajı |
| checked_at | TEXT | Kontrol zamanı |

### Diğer Tablolar
- **sessions** — Oturum bilgileri
- **scheduled_tasks** — Zamanlanmış görevler
- **api_keys** — API anahtar yönetimi

---

## 🔒 Güvenlik

### Uygulanan Önlemler

| Önlem | Durum | Açıklama |
|-------|-------|----------|
| Şifre Hashleme | ✅ | PBKDF2 + SHA256 (werkzeug) |
| CSRF Token | ✅ | Her oturum için benzersiz token |
| Session Cookie | ✅ | HttpOnly + SameSite=Lax |
| Rate Limiting | ✅ | 100 istek/dakika (IP/kullanıcı bazlı) |
| Kimlik Kontrolü | ✅ | Her API isteğinde oturum doğrulama |
| Rol Bazlı Erişim | ✅ | Admin-only endpoint'ler |
| SQL Parametreleme | ✅ | Prepared statement kullanımı |

### Üretim İçin Öneriler

1. **SECRET_KEY değiştirin:**
   ```bash
   export SECRET_KEY="cok-guclu-ve-uzun-bir-anahtar-buraya"
   ```

2. **Admin şifresini değiştirin** — İlk girişten hemen sonra

3. **HTTPS kullanın** — Nginx reverse proxy arkasında SSL/TLS

4. **Firewall kuralları** — Yalnızca gerekli portları açın

5. **Düzenli yedekleme** — Otomatik yedeklemeyi etkinleştirin

---

## 🔧 Sorun Giderme

### Sık Karşılaşılan Sorunlar

#### `.db` dosyası oluşmuyor
- **Sebep:** Yol izinleri veya platform uyumsuzluğu
- **Çözüm:** `config.py` platform bağımsız yollar kullanır. Windows'ta `./data/`, Linux'ta `/etc/ipv6proxy/` altında oluşur

#### Oturum sürekli kapanıyor
- **Sebep:** `SECRET_KEY` her restart'ta yeniden üretiliyor
- **Çözüm:** Ortam değişkeniyle sabit key belirleyin:
  ```bash
  export SECRET_KEY="sabit-bir-anahtar"
  ```

#### IPv6 tespit edilemiyor
- **Sebep:** Windows'ta `ip -6 addr` komutu çalışmaz
- **Çözüm:** `--demo` parametresiyle başlatın, demo IPv6 verileri kullanılır

#### Port zaten kullanımda
- **Sebep:** 5000 portu başka uygulama tarafından kullanılıyor
- **Çözüm:** Farklı port belirtin:
  ```bash
  python app.py --port 8080
  ```

#### WebSocket bağlantısı kurulamıyor
- **Sebep:** Reverse proxy WebSocket desteği olmayabilir
- **Çözüm:** Nginx'te WebSocket proxy ayarlarını yapın:
  ```nginx
  location /socket.io/ {
      proxy_pass http://127.0.0.1:5000;
      proxy_http_version 1.1;
      proxy_set_header Upgrade $http_upgrade;
      proxy_set_header Connection "upgrade";
  }
  ```

---

## 👨‍💻 Geliştirme

### Geliştirme Ortamını Başlatma

```bash
# Bağımlılıkları kur
pip install -r requirements.txt

# Debug modunda başlat
python app.py --debug

# Demo modunda başlat (in-memory DB)
python app.py --demo
```

### Yeni Modül Ekleme

1. `modules/` altında yeni dosya oluşturun:
   ```python
   from flask import Blueprint, request, jsonify
   from models.database import get_db

   class YeniModule:
       def __init__(self, app=None):
           self.bp = Blueprint('yeni', __name__, url_prefix='/api/yeni')
           self.db = get_db()
           self._register_routes()
           if app:
               app.register_blueprint(self.bp)

       def _register_routes(self):
           @self.bp.route('/list', methods=['GET'])
           def list_items():
               return jsonify({'items': []})
   ```

2. `modules/__init__.py`'ye import ekleyin
3. `app.py`'deki `_init_modules()` metoduna kaydedin

### Komut Satırı Parametreleri

```
python app.py [SEÇENEKLER]

Seçenekler:
  --port PORT     Sunucu portu (varsayılan: 5000)
  --host HOST     Sunucu adresi (varsayılan: 0.0.0.0)
  --demo          Demo modu (in-memory DB)
  --debug         Debug modu
  --install       Bağımlılıkları kur
```

---

## 📄 Lisans

Bu proje MIT Lisansı altında lisanslanmıştır.

---

## 📊 Teknoloji Yığını

| Katman | Teknoloji |
|--------|-----------|
| **Backend** | Python 3.8+, Flask 2.3+ |
| **Veritabanı** | SQLite (WAL mode, thread-safe) |
| **Real-time** | Flask-SocketIO (WebSocket) |
| **Frontend** | Bootstrap 5, Font Awesome 6, Inter Font |
| **Güvenlik** | Werkzeug PBKDF2, CSRF, Rate Limiting |
| **Proxy** | 3proxy, Squid |

---

<p align="center">
  <strong>IPv6 Proxy Manager v4.0</strong> — Modüler Flask Mimarisi<br>
  Flask + WebSocket + SQLite + Blueprint Architecture
</p>
