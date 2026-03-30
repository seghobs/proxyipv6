# IPv6 Proxy Manager v3.0 - Flask Web Arayüzlü

## Kurulum

```bash
pip3 install flask flask-socketio requests
chmod +x ipv6_proxy_manager.py
sudo python3 ipv6_proxy_manager.py --install
```

## Dosya Yapısı

```
proxy_olusturuc/
├── ipv6_proxy_manager.py   # Ana Flask uygulaması
├── templates/
│   └── index.html          # Web arayüzü şablonu
└── AGENTS.md               # Dökümantasyon
```

## Flask Sunucusunu Başlatma

```bash
sudo python3 ipv6_proxy_manager.py --port 5000
```

Tarayıcıda aç: `http://sunucu_ip:5000`

## Özellikler

- **Şık Dark Theme UI** - Modern Bootstrap 5 tasarım
- **Real-time Websocket** - Anlık istatistikler
- **Tüm Yönetim Özellikleri** - Web üzerinden kontrol
- **IPv6 Otomatik Tespit**
- **HTTP/SOCKS5/Squid Proxy**
- **Multi-Subnet Desteği**
- **Rate Limiting & Parent Proxy**
- **Kara Liste Yönetimi**
- **Yedekleme/Geri Yükleme**
- **Anlık Log Takibi**

## API Endpoints

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/` | GET | Web Arayüzü |
| `/api/detect` | GET | IPv6 Tespit |
| `/api/proxies` | GET | Proxy Listesi |
| `/api/generate` | POST | Proxy Üret |
| `/api/blacklist` | GET/POST | Kara Liste |
| `/api/backup` | POST | Yedek Al |
| `/api/restore` | POST | Geri Yükle |
| `/api/stats` | GET | İstatistikler |
| `/api/speed-test` | GET | Hız Testi |
| `/api/cleanup` | POST | Temizlik |

## Komutlar

```bash
# Flask kurulumu
sudo python3 ipv6_proxy_manager.py --install

# Sunucu başlat (varsayılan port 5000)
sudo python3 ipv6_proxy_manager.py --port 8080
```

## Not

- Root yetkisi gereklidir
- Tarayıcıda `http://ip:port` ile erişilir
- Websocket ile anlık güncellemeler
- templates/index.html ayrı dosya olarak kullanılır