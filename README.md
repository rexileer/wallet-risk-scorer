# Wallet Risk Scorer

Сервис оценки риска Ethereum-кошельков на основе фичей (баланс, количество транзакций, возраст, контракт/EOA и др.) и модели Isolation Forest.
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/49b4b39a-267b-44ed-a985-c7c669c16cc1" />
<img width="605" height="385" alt="image" src="https://github.com/user-attachments/assets/cb601e7e-ff05-40e9-ae36-3c7d4f030977" />

## Требования

- Python 3.10+
- RPC URL (Alchemy/Infura free tier или публичный)
- Etherscan API Key (бесплатный, опционально)

## Быстрый старт (Docker)

```bash
cp .env.example .env
# Заполните RPC_URL, ETHERSCAN_API_KEY, DOZZLE_USERNAME, DOZZLE_PASSWORD

docker compose up -d --build
```

- **API**: http://localhost:8000
- **Документация**: http://localhost:8000/docs
- **Dozzle (логи)**: http://localhost:9999 — вход по `DOZZLE_USERNAME` / `DOZZLE_PASSWORD` из `.env`

## Что делать дальше

### 1. Проверить API

```bash
# Проверка работы
curl http://localhost:8000/health

# Оценка кошелька (замените адрес на нужный)
curl -X POST http://localhost:8000/score -H "Content-Type: application/json" -d "{\"address\": \"0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045\"}"
```

### 2. Интерактивная документация

Откройте http://localhost:8000/docs — там можно вызывать `/score` прямо из браузера (вкладка Try it out).

### 3. Подключить свой RPC и Etherscan

В `.env` укажите рабочие ключи:
- **RPC_URL** — Alchemy (https://www.alchemy.com) или Infura (https://infura.io), free tier
- **ETHERSCAN_API_KEY** — https://etherscan.io/myapikey (бесплатно)

Без Etherscan API фичи `wallet_age_days`, `avg_gas`, `token_tx_count` будут приблизительными или нулевыми.

### 4. Просмотр логов

http://localhost:9999 → Dozzle, логин и пароль из `.env` (DOZZLE_USERNAME, DOZZLE_PASSWORD).

### 5. Интеграция

Используйте `POST /score` в своём коде (frontend, backend, скрипты) — запрос по JSON с адресом, ответ — score, reasons, features.

### 6. Массовая проверка адресов

В `data/test_addresses.txt` — список адресов (по одному в строке). Запуск:

```bash
# API должен быть запущен (docker или uvicorn)
python scripts/benchmark.py
```

Добавь свои адреса в `data/test_addresses.txt` или возьми списки с https://etherscan.io/accounts или https://github.com/eth-collision/eth-address-top-list.

## Локальный запуск

```bash
pip install -r requirements.txt
cp .env.example .env
# Заполните RPC_URL и ETHERSCAN_API_KEY

python scripts/train.py
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Или через `run.sh` / `run.bat`:
```bash
./run.sh
# или на Windows:
run.bat
```

## API

### GET /health

Проверка состояния сервиса.

### POST /score

Оценка риска кошелька.

**Request:**
```json
{"address": "0x..."}
```

**Response:**
```json
{
  "score": 42,
  "reasons": ["Новый кошелёк", "Низкая активность"],
  "features": {
    "tx_count": 2,
    "balance_eth": 0.05,
    "wallet_age_days": 3.1,
    "avg_gas": 21000,
    "is_contract": false,
    "token_tx_count": 0
  }
}
```

`score` — от 0 (высокий риск) до 100 (низкий риск).

## Фичи

| Фича | Источник |
|------|----------|
| tx_count | eth_getTransactionCount |
| balance_eth | eth_getBalance |
| wallet_age_days | Etherscan txlist (первая tx) или эвристика |
| avg_gas | Etherscan txlist |
| is_contract | eth_getCode |
| token_tx_count | Etherscan tokentx |

## Структура

```
wallet-risk-scorer/
├── api/main.py       # FastAPI
├── features/extractor.py
├── model/predictor.py
├── scripts/train.py
├── models/          # model.pkl
├── docker-compose.yml
└── Dockerfile
```
