# Сдача Python Project Analyzer

## Репозиторий

- Репозиторий: [Python Project Analyzer](https://github.com/Ivan0571/python-project-analyzer)
- Основная ветка: `main`.
- Язык программирования: Python.
- Платформа автоматизации: GitHub Actions.

## Описание проекта

Python Project Analyzer — приложение для статического анализа исходного кода Python без его выполнения.

Приложение собирает статистику проекта, обнаруживает потенциальные проблемы и формирует HTML- и JSON-отчёты.

## Quality CI

- [Конфигурация workflow](https://github.com/Ivan0571/python-project-analyzer/blob/main/.github/workflows/01-quality.yaml)
- [Все запуски Quality CI](https://github.com/Ivan0571/python-project-analyzer/actions/workflows/01-quality.yaml)
- [Успешный автоматический запуск](https://github.com/Ivan0571/python-project-analyzer/actions/runs/47688597401)
- [Успешный ручной запуск](https://github.com/Ivan0571/python-project-analyzer/actions/runs/47688642308)

Выполняемые проверки:

- Статический анализ кода с помощью Ruff.
- Функциональное тестирование с помощью pytest.
- Проверка покрытия кода тестами с порогом 75%.
- Проверка гигиены репозитория.
- Проверка декларации использования ИИ.

Результаты локальных проверок:

- Pytest: 14 из 14 тестов успешно пройдены.
- Ruff: ошибок не обнаружено.
- Покрытие кода: 83%.

Результаты облачных проверок доступны в журналах GitHub Actions и артефакте `quality-report`.

## Project CI

- [Конфигурация workflow](https://github.com/Ivan0571/python-project-analyzer/blob/main/.github/workflows/02-project.yaml)
- [Все запуски Project CI](https://github.com/Ivan0571/python-project-analyzer/actions/workflows/02-project.yaml)
- [Успешный автоматический запуск](https://github.com/Ivan0571/python-project-analyzer/actions/runs/47688597393)
- [Успешный ручной запуск и результат](https://github.com/Ivan0571/python-project-analyzer/actions/runs/47688651254#artifacts)

Workflow выполняет анализ демонстрационного проекта и собственного исходного кода приложения.

Результат сохраняется в артефакте `project-result`.

Содержимое артефакта:

- `demo/report.html` — визуальный отчёт демонстрационного проекта.
- `demo/report.json` — структурированные результаты анализа.
- `demo/manifest.json` — контрольные суммы файлов.
- `self/report.html` — отчёт анализа собственного кода.
- `self/report.json` — структурированные результаты самоанализа.
- `self/manifest.json` — контрольные суммы файлов.

Для просмотра результата необходимо скачать артефакт, распаковать архив и открыть HTML-отчёты в браузере.

Целостность созданных отчётов автоматически проверяется через SHA-256.

## Развитие проекта

[Коммит с доработками](https://github.com/Ivan0571/python-project-analyzer/commit/276fa62)

В процессе разработки:

- Выполнен рефакторинг функции анализа файлов.
- Уменьшена сложность функций.
- HTML-шаблон вынесен в отдельный файл.
- Добавлено правило EMPTY_EXCEPT для обнаружения игнорируемых исключений.
- Добавлены три автоматические проверки нового правила.
- Обновлены демонстрационные данные и документация.
- Проведены повторные локальные и облачные проверки.

Исходный код и доработки подготовлены при помощи GPT-6.2. Локальное тестирование, публикация изменений и запуск CI/CD выполнены студентом.

## Использование ИИ

Информация об использованных моделях и их вкладе представлена в [AI_MODELS.md](AI_MODELS.md).

## Ограничения

Статический анализ носит эвристический характер и не заменяет полноценный аудит безопасности.

GitHub Actions сообщает о deprecated-версиях Node.js в использу
