# Тестирование и демонстрация работы сервиса

## Результаты (запуск через `python demo.py`)

Все 6 сценариев протестированы. Результаты сохранены в `screenshots/demo_results.txt`.

### 1. Fallback (LLM недоступен)

```
HTTP 200
summary: Сервис временно недоступен. Пожалуйста, попробуйте позже.
model: fallback
cached: False
```

Определяется по полю `model: "fallback"`.

### 2. Успешный запрос (mocked LLM)

```
HTTP 200
summary: Short summary of the text.
model: gpt-3.5-turbo
cached: False
```

### 3. Кеш (повторный запрос)

```
HTTP 200
summary: Short summary of the text.
model: gpt-3.5-turbo
cached: True
```

### 4. Ошибка валидации — пустой текст

```
HTTP 422
```

### 5. Ошибка валидации — текст > 10000 символов

```
HTTP 422
```

### 6. Ошибка валидации — отсутствует поле text

```
HTTP 422
```

## Инструкция для самостоятельного запуска

1. Запустить сервер: `python main.py`
2. В другом терминале выполнить:

```powershell
# Fallback
Invoke-RestMethod -Uri http://localhost:8000/process -Method POST -ContentType "application/json" -Body '{"text":"test"}'

# Успех (с реальным API-ключом)
Invoke-RestMethod -Uri http://localhost:8000/process -Method POST -ContentType "application/json" -Body '{"text":"Искусственный интеллект — это область компьютерных наук."}'

# Ошибка валидации
Invoke-RestMethod -Uri http://localhost:8000/process -Method POST -ContentType "application/json" -Body '{"text":""}'
```