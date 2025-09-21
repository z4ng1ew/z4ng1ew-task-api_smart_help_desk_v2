
1) Сначала запустить докер.

2) Запустите MongoDB в контейнере:
docker run -d --name mongodb -p 27017:27017 -v mongodb_data:/data/db mongo:latest





## Локальный запуск
```bash
pip install -r requirements.txt
uvicorn main:app --reload


---------
# На windows:

py -m venv venv
venv\scripts\activate

pip install -r requirements.txt

uvicorn main:app --reload  


uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

Swagger UI (автодоки): http://127.0.0.1:8000/docs
ReDoc: http://127.0.0.1:8000/redoc



Установи MongoDB локально или используй Docker:
docker run --name mongo-helpdesk -p 27017:27017 -d mongo:7




# удалить процессы

taskkill /PID 6784 /F
taskkill /PID 6784 /F




curl.exe -X GET "http://localhost:8000/api/v1/tasks/ID_%D0%AF__%D0%A2%D0%A2_%D0%AB%D0%A8" -H "accept: application/json" -H "X-User-Id: user_test_1"



curl.exe -X GET "http://localhost:8000/api/v1/tasks/ID_%D0%AF__%D0%A2%D0%A2_%D0%AB%D0%A8" `
  -H "accept: application/json" `
  -H "X-User-Id: user_test_1"


INFO:     127.0.0.1:58719 - "GET /openapi.json HTTP/1.1" 200 OK
2025-09-13 12:15:21,102 - app.presentation.routers - INFO - Getting task with ID: 'ID_Я__ТТ_ЫШ' for user: 'user_test_1'
2025-09-13 12:15:21,102 - app.infrastructure.repositories - INFO - Searching task by task_number: ID_Я__ТТ_ЫШ
2025-09-13 12:15:21,105 - app.infrastructure.repositories - INFO - Task not found: ID_Я__ТТ_ЫШ
2025-09-13 12:15:21,106 - app.presentation.routers - INFO - Task not found: 'ID_Я__ТТ_ЫШ'
INFO:     127.0.0.1:58724 - "GET /api/v1/tasks/ID_%D0%AF__%D0%A2%D0%A2_%D0%AB%D0%A8 HTTP/1.1" 404 Not Found
2025-09-13 12:15:23,379 - app.presentation.routers - INFO - Getting task with ID: 'ID_Я__ТТ_ЫШ' for user: 'user_test_1'
2025-09-13 12:15:23,379 - app.infrastructure.repositories - INFO - Searching task by task_number: ID_Я__ТТ_ЫШ
2025-09-13 12:15:23,382 - app.infrastructure.repositories - INFO - Task not found: ID_Я__ТТ_ЫШ
2025-09-13 12:15:23,382 - app.presentation.routers - INFO - Task not found: 'ID_Я__ТТ_ЫШ'
INFO:     127.0.0.1:58726 - "GET /api/v1/tasks/ID_%D0%AF__%D0%A2%D0%A2_%D0%AB%D0%A8 HTTP/1.1" 404 Not Found


- нормальное поведение









# Удалить все __pycache__ рекурсивно
Get-ChildItem -Recurse -Force -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

# Удалить виртуальное окружение
Remove-Item -Recurse -Force .\venv











##--------------------------------------------------------------------------
Domain (абстракции) ← зависит от → Infrastructure (реализации)
         ↑                               ↓
    Presentation ← инжектирует через → Dependency Injection