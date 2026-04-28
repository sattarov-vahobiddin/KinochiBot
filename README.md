# 🎬 Kino Bot — O'rnatish va Ishlatish

## 📁 Fayl tuzilmasi
```
movie_bot/
├── bot.py          ← asosiy bot kodi
├── database.py     ← ma'lumotlar bazasi
├── config.py       ← sozlamalar (TOKEN, ADMIN ID)
├── requirements.txt
└── README.md
```

---

## ⚙️ O'rnatish

### 1. Python versiyasi
Python 3.10+ bo'lishi shart.

### 2. Kerakli kutubxonalar
```bash
pip install -r requirements.txt
```

### 3. config.py ni sozlang
```python
BOT_TOKEN = "1234567890:AAF..."   # @BotFather dan olingan token
ADMIN_IDS = [123456789]           # Sizning Telegram ID ingiz
```

> 💡 **Telegram ID** ni bilish uchun @userinfobot ga /start yuboring.

### 4. Botni ishga tushiring
```bash
python bot.py
```

---

## 👤 Foydalanuvchi uchun

| Harakat | Natija |
|--------|--------|
| `/start` | Botga kirish |
| Kod yozish (masalan `22`) | Shu kodli kino yuboriladi |
| `🎬 Kino qidirish` | Kod so'raydi |
| `ℹ️ Yordam` | Qo'llanma |

---

## 👑 Admin uchun

### Kino joylash:
1. `🎥 Kino joylash` tugmasini bosing
2. Kinoni yuboring
3. **Izohga** (caption) quyidagi formatda kod yozing:
   ```
   Kod: 22
   ```
4. Bot avtomatik saqlaydi ✅

### Admin panel tugmalari:
| Tugma | Vazifa |
|-------|--------|
| 👥 Foydalanuvchilar soni | Jami ro'yxatdan o'tganlar |
| 🎬 Jami yuklanganlar | Kinolar va yuklanishlar soni |
| 📊 Kunlik aktivlar | Bugungi faol foydalanuvchilar + top kinolar |
| 📢 Reklama/Post | Barcha userlarga media/matn yuborish |
| 📣 Barchaga xabar | Oddiy matn xabar yuborish |
| 🎥 Kino joylash | Yangi kino qo'shish |

---

## 🔄 Kino yangilash
Mavjud kodga yangi kino yuborilsa — **avtomatik yangilanadi** (replace qilinadi).

---

## 🛡️ Xavfsizlik
- Faqat `ADMIN_IDS` dagi ID lar admin paneliga kira oladi
- Boshqa foydalanuvchilar admin funksiyalarni ko'rmaydi

---

## 🚀 Server (VPS) da ishlatish

Botni doim yoniq ushlab turish uchun `systemd` service yarating:

```bash
sudo nano /etc/systemd/system/kinobot.service
```

```ini
[Unit]
Description=Kino Telegram Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/movie_bot
ExecStart=/usr/bin/python3 bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable kinobot
sudo systemctl start kinobot
```
