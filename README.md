# OLOVCHA — ishga tushirish
1. Neon SQL Editor’da `backend/schema.sql` ni bajaring.
2. @BotFather’da bot oching. Loyihani GitHub’ga yuklang, Render’da New → Blueprint.
3. Env: BOT_USERNAME (@ belgisisiz), WEBAPP_URL (static sayt manzili), WEBHOOK_URL va VITE_API_URL (API manzili), WEBHOOK_SECRET (tasodifiy harf-raqamlar). VITE_API_URL o‘zgarsa frontendni qayta deploy qiling.
4. Render Free uxlab qoladi: eslatmalar vaqtida borishi uchun `/health` ni har 10 daqiqada tashqi ping xizmati bilan chaqiring.

Lokal: `.env.example` dan `.env` yarating, so‘ng
`cd backend && pip install -r requirements.txt && uvicorn app.main:app --env-file .env`
(WEBHOOK_URL bo‘sh bo‘lsa polling). Ishlab turgan botning tokenini lokalda ishlatmang.
