# Практична робота №1 — Власний блокчейн з нуля

**Студент:** Танцур Ярослав Сергійович  
**Група:** ПЗПІ-23-8

## Опис проєкту

Реалізація навчального блокчейну мовою Python із механізмом
Proof of Work, цифровими підписами Ed25519, деревом Merkle
та одноранговою мережею на основі REST API.

## Реалізована функціональність

- Створення криптографічних гаманців.
- Підписання та перевірка транзакцій.
- SHA-256, Merkle Tree та Proof of Work.
- Mempool, перевірка балансу та nonce.
- Винагорода за майнінг і комісії.
- Автоматичне коригування складності.
- Збереження блокчейну у JSON.
- Обмін транзакціями та блоками між трьома вузлами.
- Вибір ланцюга за накопиченою роботою.
- Повернення транзакцій з відкинутих блоків до mempool.

## Встановлення залежностей

```powershell
python -m pip install -r requirements.txt
```

## Запуск трьох вузлів

У кореневому каталозі проєкту виконати:

```powershell
foreach ($port in 5000,5001,5002) {
    Start-Process powershell.exe -WorkingDirectory (Get-Location).Path -ArgumentList "-NoExit -Command `$env:PORT='$port'; python app.py"
}
```

Вузли будуть доступні за адресами:

- http://127.0.0.1:5000
- http://127.0.0.1:5001
- http://127.0.0.1:5002

Після запуску зареєструвати сусідні вузли:

```powershell
foreach ($port in 5000,5001,5002) {
    foreach ($peer in 5000,5001,5002) {
        if ($port -ne $peer) {
            Invoke-RestMethod -Method Post `
                -Uri "http://127.0.0.1:$port/peers" `
                -ContentType "application/json" `
                -Body (@{url="http://127.0.0.1:$peer"} | ConvertTo-Json)
        }
    }
}
```

## Створення гаманця

```powershell
python create_wallet.py
```

Приватний ключ зберігається у зашифрованому PEM-файлі.
Каталог .wallets виключено з Git.

## REST API

| Метод | Маршрут | Призначення |
|---|---|---|
| GET | / | Інформація про вузол |
| GET | /chain | Перегляд блокчейну |
| GET | /balance/{address} | Баланс та nonce |
| GET | /validate | Перевірка ланцюга |
| GET | /peers | Список сусідів |
| POST | /peers | Реєстрація вузла |
| POST | /transactions | Передавання підписаної транзакції |
| POST | /blocks | Передавання блока |
| POST | /mine | Майнінг |
| POST | /sync | Синхронізація |

Приклад майнінгу:

```powershell
$address = Read-Host "Miner address"

Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:5000/mine" `
    -ContentType "application/json" `
    -Body (@{miner_address=$address} | ConvertTo-Json)
```

Передавання підписаної транзакції, попередньо збереженої
користувачем у signed-transaction.json:

```powershell
Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:5000/transactions" `
    -ContentType "application/json" `
    -InFile signed-transaction.json
```

Перевірка та синхронізація:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/validate
Invoke-RestMethod -Method Post http://127.0.0.1:5001/sync
```

## Тестування

```powershell
python -m pytest -q
```

Фактичний результат: 42 passed in 0.37s.

Перевірено п'ять сценаріїв атак:

1. Модифікація старої транзакції.
2. Перерахунок хешу старого блока.
3. Підроблення цифрового підпису.
4. Подвійна витрата коштів.
5. Повторне використання підтвердженої транзакції.

## Дослідження продуктивності

Виконано 40 вимірювань часу майнінгу:
по 10 вимірювань для складності 1, 2, 3 та 4.

- [Результати вимірювань](data/mining_benchmark.csv)
- [Графік продуктивності](data/mining_benchmark.png)

![Графік часу майнінгу](data/mining_benchmark.png)

## Обмеження

Проєкт призначений для навчального використання.
Вузли працюють локально. У репозиторії збережено демонстраційні
ланцюги попередніх експериментів. Реальні фінансові операції
не передбачені.
