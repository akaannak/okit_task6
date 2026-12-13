# Отчёт

## Результаты проверок

Исходную версию проверили отдельно. После исправлений все шесть шагов цепочки завершились с кодом 0. Pytest прошёл 71 тест, включая два с Java-сервером. Логи приведены в конце отчёта.

| Проверка | До исправлений | После исправлений |
| --- | --- | --- |
| Black | 12 файлов требовали форматирования, в одном была ошибка отступов | Все 17 файлов прошли проверку |
| Flake8 | 56 замечаний | 0 замечаний |
| Когнитивная сложность | 4 метода превысили порог 7 | Все методы уложились в порог 7 |
| Pyrefly | Ошибка в конфигурации. После исправления имени правила Pyrefly нашёл 51 ошибку в исходном коде | 0 ошибок |
| Vulture | Недостижимый код, лишние имена и ошибка разбора `AccountManager.py` | 0 результатов с двумя обоснованными записями в списке исключений |
| Bandit | 12 предупреждений. Из-за ошибки разбора пропущен один файл | 0 новых предупреждений, 1 обоснованное исключение |
| Pytest | 4 ошибки при сборе тестов | 71 тест прошёл |

На GitHub успешно прошли цепочка проверок и загрузка артефакта `static-analysis-report` для коммита `e995355`. После чистки тестов ту же цепочку повторили локально с Python 3.11 и JDK 17. [Запуск GitHub Actions](https://github.com/akaannak/okit_task6/actions/runs/49125664164)

## Форматирование и ошибки в коде

| Что нашла проверка | Что изменилось и зачем |
| --- | --- |
| `E999` — сбился отступ у `call_register` | Метод вернули внутрь `AccountManager`. Python снова импортирует модуль, а pytest собирает тесты. |
| `F401` — лишние импорты | Убраны `string`, `closing`, `urlencode`, `javaobj`, `JavaInt`, типы, которыми код не пользуется, и повторный импорт `Lock`. |
| `F821` — неопределённые `random` и `timeout` | Убрана генерация ключа, который код только заполнял. Из `withdraw` удалена отладочная ветка с неопределённой переменной и вызовом `sleep("5")`. Теперь таймаут задаётся в самом HTTP-запросе. |
| `E203`, `E303`, `E305`, `E501`, `W292`, `W293` — пробелы, пустые строки, длина строк и конец файла | Black отформатировал код и тесты. В `.flake8` лимит установлен на 88 символов, как у Black, поэтому проверка `E501` работает с тем же лимитом. |
| Ошибка при выводе `OperationResponse` | `__str__` возвращает готовую строку. Раньше при наличии тела ответа код пытался вызвать эту строку как функцию. |

## Когнитивная сложность

Правило `CCR001` запускается отдельной командой с порогом 7. Значения в таблице рассчитаны той же библиотекой, которую использует плагин Flake8.

| Метод | До | После |
| --- | ---: | ---: |
| `Account.withdraw` | 11 | 6 |
| `Account.deposit` | 8 | 5 |
| `Account.get_balance` | 9 | 6 |
| `OperationResponse.from_string` | 8 | 6 |

В `Account` проверка числового остатка переехала в общий метод. Допустимые коды по-прежнему задаются для каждой операции отдельно, включая `NO_MONEY` при снятии. В `OperationResponse.from_string` код, режим и тело разбираются отдельно. Текстовый, сериализованный и вложенный ответы обрабатываются своими ветками. В `AccountManager` для успешного ответа и ошибок используются отдельные ветки с ранним возвратом. После исправления отступов сложность `register`, `login` и `logout` составила 5, 5 и 4 соответственно.

## Что показал Pyrefly

Установленная версия Pyrefly отклоняла `bad-override-param-name`. В исходном `pyrefly.toml` исправлено только имя этого правила на `bad-param-name-override`. Все 51 сообщение из повторной проверки исходного кода сводятся к следующим причинам.

| Ошибки | Количество | Исправление |
| --- | ---: | --- |
| `parse-error`, `missing-attribute`, `bad-return` | 27 | После правки отступов методы снова определены внутри `AccountManager`, а их ветки корректно возвращают результат. |
| `bad-assignment` | 13 | Три используемых общих ответа получили тип `ClassVar[OperationResponse]`, лишние экземпляры удалены. Тип сессии допускает целое число или `None`. |
| `bad-argument-count`, `missing-argument`, `unexpected-keyword` | 5 | `OperationException` принимает один `OperationResponse`. Вызовы приведены к этому виду. |
| `unknown-name`, `unsupported-operation`, `bad-argument-type` | 4 | Удалены неиспользуемый ключ, который пытались заполнить строками в списке `None`, и отладочная ветка с `timeout` и `sleep("5")`. |
| `not-callable` | 1 | Из `__str__` возвращается строка. |
| `bad-param-name-override` | 1 | Для `deposit` в интерфейсе и реализации используется имя `amount`. |

`get_exceptions()` возвращает копию списка. Аннотация `list[OperationException]` отражает тип результата и позволяет клиенту брать срез новых исключений. Итоговый запуск Pyrefly показал 0 ошибок, директив `type: ignore` в исходниках нет.

## Что показал Vulture

В `Account.deposit` удалён `return 42` после возврата ответа. В `OperationResponse` убраны ветка `elif False`, демонстрационная функция `helper_function` с недостижимым `print` и неиспользуемые экземпляры ответов. Из `ApiClient` удалён дублирующий метод `ping_server`. Обычный `ping` реализует интерфейс и теперь использует `retry_count`.

Часть предупреждений исчезла после исправления `AccountManager.py`. Анализатор смог увидеть обращения к `Account`, `get_login`, `get_active_session` и `init_data_storage`. В `vulture_whitelist.py` остались только `Client`, который создаётся за пределами `src`, и `Client.get_account_manager`, через который вызывающий код может получить менеджер. Порог уверенности Vulture остался стандартным.

Отдельный запуск `vulture tests` сначала выдал 117 замечаний. Удалены 28 лишних присваиваний `encoded_password`, три `encodedIncorrect`, переменная `manager` и переменные, которые после этого потеряли смысл. Вызов конструктора под `pytest.raises` сохранён. Опечатка `activeSession` исправлена на `active_session`, чтобы тест проверял аккаунт с номером сессии, которого нет в локальном списке клиента. После правок остались 84 ложных срабатывания.

| Что отмечает Vulture в тестах | Количество | Зачем это нужно |
| --- | ---: | --- |
| `return_value`, `side_effect` | 83 | Моки читают эти параметры во время вызовов. |
| `server_for_tests` | 1 | Pytest запускает фикстуру автоматически через `autouse=True`. |

## Что показал Bandit

| Предупреждение | Что изменилось |
| --- | --- |
| `B113` — шесть запросов без таймаута | Запросы сведены в общий HTTP-метод. На подключение отведено 3 секунды, на чтение ответа — 10. |
| `B501` — отключённая проверка сертификатов | Удалено `verify=False`. Requests использует стандартную проверку HTTPS. |
| `B404` и два `B602` — запуск через оболочку | `ping_server` удалён, а `ping` отправляет ICMP-запросы через `icmplib` без повышения привилегий. Для этого `icmplib` закреплён в `requirements.txt`. |
| `B311` — псевдослучайный ключ | Поле с ключом было лишним, поэтому удалена и его генерация. |
| `B101`, `B107` после исправления отступов в `AccountManager` | Пустая строка по умолчанию в `get_encoded_password` заменена на `None`. Источники данных проверяются при инициализации обычными условиями, которые работают и при оптимизации Python. |
| `B403` — импорт `pickle` | В `bandit-baseline.json` записан результат для `OperationResponse.py`. `pickle.dumps` сохраняет прежний формат локальной сериализации, а входящие ответы обрабатывает Java-парсер. Поиск `pickle.load` и `pickle.loads` ничего не нашёл. Bandit проверяет весь `src` со всеми уровнями предупреждений. |

В тестах Bandit отметил 142 выражения `assert` (`B101`) и 32 строковых тестовых пароля (`B105`, до чистки было 33). `assert` проверяет ожидаемый результат, а пароли — это данные сценариев. Ещё по одному предупреждению `B404`, `B603` и `B607` относится к запуску Java. Фикстура запускает комплектный JAR с фиксированным списком аргументов без оболочки. В GitHub Actions JDK настраивается перед тестами и доступен через `PATH`.

## Системные тесты и настройки CI

В первом запуске на GitHub Actions тест регистрации получил HTTP 404. Java-сервер открывал порт до добавления маршрута `/register`. Теперь фикстура ждёт сообщения в журнале, которое появляется после добавления всех маршрутов. Если сервер завершится или время ожидания истечёт, pytest покажет его журнал.

На пустой базе сервер выдаёт первой сессии номер `0`. Клиент теперь отличает его от `None` при регистрации и выходе. Каждый прогон системных тестов использует временную базу и уникальные логины, чтобы запуски не зависели друг от друга.

Версии анализаторов и библиотеки подсчёта сложности закреплены в `requirements-analysis.txt`, чтобы локальный запуск и CI использовали одни версии. Workflow запускается на `push` и `pull_request`, ставит Python и JDK для тестов, а скрипт выполняет проверки в порядке из задания. Консольный вывод и код каждого шага попадают в Summary и артефакт. При любом ненулевом коде весь запуск получает статус ошибки. `.gitignore` исключает локальное окружение, кеши, файлы базы сервера и отчёт локального запуска.

## Вывод проверок до и после исправлений

Сообщения ниже взяты из запусков. В длинных логах опущены повторяющиеся фрагменты кода и трассировки. Пути сокращены до относительных. В копии с именем `pyrefly-baseline.toml` исправлено только имя правила, чтобы анализатор смог проверить исходные файлы.

<details>
<summary>До исправлений • Black, Flake8 и когнитивная сложность</summary>


`black --check --diff src tests`

```text
would reformat /privatesrc/ru/hse/IAccountDataSource.py
would reformat /privatesrc/ru/hse/OperationException.py
would reformat /privatesrc/ru/hse/IAuthorizationSource.py
would reformat /privatesrc/ru/hse/Account.py
would reformat /privatetests/ru/hse/client/TestServerClientSystem.py
would reformat /privatesrc/ru/hse/OperationResponse.py
would reformat /privatesrc/ru/hse/client/Client.py
would reformat /privatesrc/ru/hse/client/ApiClient.py
error: cannot format /privatesrc/ru/hse/client/AccountManager.py: cannot use --safe with this file; failed to parse source file AST: unindent does not match any outer indentation level (<unknown>, line 117)
would reformat /privatetests/ru/hse/client/TestServerlessClientIntegrationAuth.py
would reformat /privatetests/ru/hse/client/TestServerlessAccountModuleData.py
would reformat /privatetests/ru/hse/client/TestServerlessAccountManagerAuth.py
would reformat /privatetests/ru/hse/client/TestServerlessClientIntegrationData.py
12 files would be reformatted, 4 files would be left unchanged, 1 file would fail to reformat.
```


`flake8 src --extend-ignore=CCR001`

```text
src/ru/hse/Account.py:1:1: F401 'string' imported but unused
src/ru/hse/Account.py:15:13: F821 undefined name 'random'
src/ru/hse/Account.py:31:80: E501 line too long (81 > 79 characters)
src/ru/hse/Account.py:40:80: E501 line too long (83 > 79 characters)
src/ru/hse/Account.py:45:80: E501 line too long (82 > 79 characters)
src/ru/hse/Account.py:47:80: E501 line too long (80 > 79 characters)
src/ru/hse/Account.py:55:80: E501 line too long (80 > 79 characters)
src/ru/hse/Account.py:65:80: E501 line too long (82 > 79 characters)
src/ru/hse/Account.py:67:80: E501 line too long (80 > 79 characters)
src/ru/hse/Account.py:86:80: E501 line too long (82 > 79 characters)
src/ru/hse/Account.py:88:80: E501 line too long (80 > 79 characters)
src/ru/hse/Account.py:91:37: W292 no newline at end of file
src/ru/hse/IAccountDataSource.py:8:80: E501 line too long (86 > 79 characters)
src/ru/hse/IAccountDataSource.py:12:80: E501 line too long (85 > 79 characters)
src/ru/hse/IAccountDataSource.py:17:13: W292 no newline at end of file
src/ru/hse/IAuthorizationSource.py:21:13: W292 no newline at end of file
src/ru/hse/OperationException.py:9:34: W292 no newline at end of file
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Optional' imported but unused
src/ru/hse/OperationResponse.py:3:1: F401 'typing.Union' imported but unused
src/ru/hse/OperationResponse.py:5:1: F401 'javaobj' imported but unused
src/ru/hse/OperationResponse.py:9:1: F401 'javaobj.v2.transformers.JavaInt' imported but unused
src/ru/hse/OperationResponse.py:67:80: E501 line too long (93 > 79 characters)
src/ru/hse/OperationResponse.py:69:80: E501 line too long (86 > 79 characters)
src/ru/hse/OperationResponse.py:69:82: E203 whitespace before ':'
src/ru/hse/OperationResponse.py:87:80: E501 line too long (81 > 79 characters)
src/ru/hse/OperationResponse.py:130:1: E305 expected 2 blank lines after class or function definition, found 1
src/ru/hse/OperationResponse.py:130:80: E501 line too long (102 > 79 characters)
src/ru/hse/OperationResponse.py:131:80: E501 line too long (125 > 79 characters)
src/ru/hse/OperationResponse.py:132:80: E501 line too long (103 > 79 characters)
src/ru/hse/OperationResponse.py:133:80: E501 line too long (93 > 79 characters)
src/ru/hse/OperationResponse.py:134:80: E501 line too long (107 > 79 characters)
src/ru/hse/OperationResponse.py:135:80: E501 line too long (87 > 79 characters)
src/ru/hse/OperationResponse.py:136:80: E501 line too long (89 > 79 characters)
src/ru/hse/OperationResponse.py:137:80: E501 line too long (101 > 79 characters)
src/ru/hse/OperationResponse.py:138:80: E501 line too long (107 > 79 characters)
src/ru/hse/OperationResponse.py:139:80: E501 line too long (100 > 79 characters)
src/ru/hse/OperationResponse.py:140:80: E501 line too long (105 > 79 characters)
src/ru/hse/OperationResponse.py:140:106: W292 no newline at end of file
src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError: unindent does not match any outer indentation level
src/ru/hse/client/ApiClient.py:1:1: F401 'contextlib.closing' imported but unused
src/ru/hse/client/ApiClient.py:2:1: F401 'urllib.parse.urlencode' imported but unused
src/ru/hse/client/ApiClient.py:16:80: E501 line too long (86 > 79 characters)
src/ru/hse/client/ApiClient.py:17:80: E501 line too long (84 > 79 characters)
src/ru/hse/client/ApiClient.py:31:16: F821 undefined name 'timeout'
src/ru/hse/client/ApiClient.py:36:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:41:5: E303 too many blank lines (2)
src/ru/hse/client/ApiClient.py:58:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:69:80: E501 line too long (111 > 79 characters)
src/ru/hse/client/ApiClient.py:73:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:89:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:95:1: W293 blank line contains whitespace
src/ru/hse/client/ApiClient.py:114:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:134:80: E501 line too long (81 > 79 characters)
src/ru/hse/client/ApiClient.py:136:80: W292 no newline at end of file
src/ru/hse/client/Client.py:11:80: E501 line too long (83 > 79 characters)
src/ru/hse/client/Client.py:103:28: W292 no newline at end of file
```


`flake8 src --select=CCR001 --max-cognitive-complexity=7`

```text
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
```


</details>

<details>
<summary>До исправлений • Pyrefly</summary>


`pyrefly check --config pyrefly.toml`

```text
ERROR /privatepyrefly.toml: TOML parse error at line 1, column 1
unknown variant `bad-override-param-name`
Fatal configuration error
```


`pyrefly check --config pyrefly-baseline.toml`

```text
ERROR Could not find name `random` [unknown-name]
  --> src/ru/hse/Account.py:15:13
ERROR Cannot set item in `list[None]` [unsupported-operation]
  --> src/ru/hse/Account.py:17:13
ERROR Expected a callable, got `str` [not-callable]
   --> src/ru/hse/OperationResponse.py:103:20
ERROR `OperationResponse` is not assignable to attribute `ACCOUNT_MANAGER_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:130:46
ERROR `OperationResponse` is not assignable to attribute `NO_USER_INCORRECT_PASSWORD_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:131:57
ERROR `OperationResponse` is not assignable to attribute `UNDEFINED_ERROR_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:132:46
ERROR `OperationResponse` is not assignable to attribute `NOT_LOGGED_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:133:41
ERROR `OperationResponse` is not assignable to attribute `INCORRECT_SESSION_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:134:48
ERROR `OperationResponse` is not assignable to attribute `SUCCEED_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:135:38
ERROR `OperationResponse` is not assignable to attribute `NO_MONEY_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:136:39
ERROR `OperationResponse` is not assignable to attribute `ENCODING_ERROR_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:137:45
ERROR `OperationResponse` is not assignable to attribute `ALREADY_INITIATED_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:138:48
ERROR `OperationResponse` is not assignable to attribute `NULL_ARGUMENT_EXCEPTION` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:139:45
ERROR `OperationResponse` is not assignable to attribute `CONNECTION_ERROR_RESPONSE` with type `None` [bad-assignment]
   --> src/ru/hse/OperationResponse.py:140:47
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:42:13
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:48:17
ERROR Object of class `AccountManager` has no attribute `call_register` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:52:24
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:63:25
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:65:25
ERROR Expected 1 positional argument, got 2 in function `ru.hse.OperationException.OperationException.__init__` [bad-argument-count]
  --> src/ru/hse/client/AccountManager.py:65:106
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:70:13
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:76:17
ERROR Object of class `AccountManager` has no attribute `call_login` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:80:24
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:92:25
ERROR Object of class `AccountManager` has no attribute `register_exception` [missing-attribute]
  --> src/ru/hse/client/AccountManager.py:94:25
ERROR Expected 1 positional argument, got 2 in function `ru.hse.OperationException.OperationException.__init__` [bad-argument-count]
  --> src/ru/hse/client/AccountManager.py:94:106
ERROR Function declared to return `OperationResponse`, but one or more paths are missing an explicit `return` [bad-return]
  --> src/ru/hse/client/AccountManager.py:97:55
ERROR `int` is not assignable to attribute `active_session` with type `None` [bad-assignment]
   --> src/ru/hse/client/AccountManager.py:104:42
ERROR Parse error: unindent does not match any outer indentation level [parse-error]
   --> src/ru/hse/client/AccountManager.py:117:1
ERROR Function declared to return `OperationResponse`, but one or more paths are missing an explicit `return` [bad-return]
   --> src/ru/hse/client/AccountManager.py:117:56
ERROR `int` is not assignable to attribute `active_session` with type `None` [bad-assignment]
   --> src/ru/hse/client/AccountManager.py:124:42
ERROR Parse error: unindent does not match any outer indentation level [parse-error]
   --> src/ru/hse/client/AccountManager.py:138:1
ERROR Function declared to return `OperationResponse`, but one or more paths are missing an explicit `return` [bad-return]
   --> src/ru/hse/client/AccountManager.py:138:48
ERROR Parse error: unindent does not match any outer indentation level [parse-error]
   --> src/ru/hse/client/AccountManager.py:153:5
ERROR Function declared to return `bool`, but one or more paths are missing an explicit `return` [bad-return]
   --> src/ru/hse/client/AccountManager.py:153:43
ERROR Missing argument `resp` in function `ru.hse.OperationException.OperationException.__init__` [missing-argument]
   --> src/ru/hse/client/AccountManager.py:174:63
ERROR Unexpected keyword argument `code` in function `ru.hse.OperationException.OperationException.__init__` [unexpected-keyword]
   --> src/ru/hse/client/AccountManager.py:174:64
ERROR Unexpected keyword argument `body` in function `ru.hse.OperationException.OperationException.__init__` [unexpected-keyword]
   --> src/ru/hse/client/AccountManager.py:174:107
ERROR Parse error: unindent does not match any outer indentation level [parse-error]
   --> src/ru/hse/client/AccountManager.py:177:1
ERROR Parse error: unindent does not match any outer indentation level [parse-error]
   --> src/ru/hse/client/AccountManager.py:181:5
ERROR Parse error: Expected dedent, found end of file [parse-error]
--> src/ru/hse/client/AccountManager.py:1:1
ERROR Could not find name `timeout` [unknown-name]
  --> src/ru/hse/client/ApiClient.py:31:16
ERROR Argument `Literal['5']` is not assignable to parameter `seconds` with type `float` in function `time.sleep` [bad-argument-type]
  --> src/ru/hse/client/ApiClient.py:33:28
ERROR Class member `ApiClient.deposit` overrides parent class `IAccountDataSource` in an inconsistent manner [bad-param-name-override]
  --> src/ru/hse/client/ApiClient.py:41:9
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:20:20
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:23:19
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:37:20
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:40:19
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:55:20
ERROR Object of class `AccountManager` has no attribute `logout` [missing-attribute]
  --> src/ru/hse/client/Client.py:56:18
ERROR Object of class `AccountManager` has no attribute `get_exceptions` [missing-attribute]
  --> src/ru/hse/client/Client.py:58:19
 INFO 51 errors
```


</details>

<details>
<summary>До исправлений • Vulture, Bandit и pytest</summary>


`vulture src`

```text
src/ru/hse/client/AccountManager.py:117: unindent does not match any outer indentation level at "def call_login(self, login: str, password: str) -> OperationResponse:"
src/ru/hse/Account.py:2: unused import 'Optional' (90% confidence)
src/ru/hse/Account.py:8: unused class 'Account' (60% confidence)
src/ru/hse/Account.py:19: unused method 'get_login' (60% confidence)
src/ru/hse/Account.py:22: unused method 'get_active_session' (60% confidence)
src/ru/hse/Account.py:60: unreachable code after 'return' (100% confidence)
src/ru/hse/Account.py:90: unused method 'init_data_storage' (60% confidence)
src/ru/hse/client/ApiClient.py:1: unused import 'closing' (90% confidence)
src/ru/hse/client/ApiClient.py:2: unused import 'urlencode' (90% confidence)
src/ru/hse/client/ApiClient.py:93: unused method 'ping_server' (60% confidence)
src/ru/hse/client/ApiClient.py:96: unused method 'ping' (60% confidence)
src/ru/hse/client/ApiClient.py:96: unused variable 'retry_count' (100% confidence)
src/ru/hse/client/Client.py:7: unused class 'Client' (60% confidence)
src/ru/hse/client/Client.py:16: unused method 'get_account_manager' (60% confidence)
src/ru/hse/IAuthorizationSource.py:19: unused method 'ping' (60% confidence)
src/ru/hse/IAuthorizationSource.py:20: unused variable 'retry_count' (100% confidence)
src/ru/hse/OperationResponse.py:3: unused import 'Optional' (90% confidence)
src/ru/hse/OperationResponse.py:3: unused import 'Union' (90% confidence)
src/ru/hse/OperationResponse.py:5: unused import 'javaobj' (90% confidence)
src/ru/hse/OperationResponse.py:9: unused import 'JavaInt' (90% confidence)
src/ru/hse/OperationResponse.py:28: unused variable 'ACCOUNT_MANAGER_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:29: unused variable 'NO_USER_INCORRECT_PASSWORD_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:30: unused variable 'UNDEFINED_ERROR_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:33: unused variable 'SUCCEED_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:34: unused variable 'NO_MONEY_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:35: unused variable 'ENCODING_ERROR_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:36: unused variable 'ALREADY_INITIATED_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:37: unused variable 'NULL_ARGUMENT_EXCEPTION' (60% confidence)
src/ru/hse/OperationResponse.py:70: unsatisfiable 'if' condition (100% confidence)
src/ru/hse/OperationResponse.py:114: unused function 'helper_function' (60% confidence)
src/ru/hse/OperationResponse.py:117: unreachable code after 'return' (100% confidence)
src/ru/hse/OperationResponse.py:130: unused attribute 'ACCOUNT_MANAGER_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:131: unused attribute 'NO_USER_INCORRECT_PASSWORD_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:132: unused attribute 'UNDEFINED_ERROR_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:135: unused attribute 'SUCCEED_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:136: unused attribute 'NO_MONEY_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:137: unused attribute 'ENCODING_ERROR_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:138: unused attribute 'ALREADY_INITIATED_RESPONSE' (60% confidence)
src/ru/hse/OperationResponse.py:139: unused attribute 'NULL_ARGUMENT_EXCEPTION' (60% confidence)
```


`bandit -r src`

```text
>> Issue: [B311:blacklist] Standard pseudo-random generators are not suitable for security/cryptographic purposes.
   Location: src/ru/hse/Account.py:15:12
>> Issue: [B403:blacklist] Consider possible security implications associated with pickle module.
   Location: src/ru/hse/OperationResponse.py:2:0
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
   Location: src/ru/hse/client/ApiClient.py:4:0
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:25:23
>> Issue: [B501:request_with_no_cert_validation] Call to requests with verify=False disabling SSL certificate checks, security issue.
   Location: src/ru/hse/client/ApiClient.py:53:23
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:49:23
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:69:23
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:81:23
>> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified, security issue.
   Location: src/ru/hse/client/ApiClient.py:94:15
>> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified, security issue.
   Location: src/ru/hse/client/ApiClient.py:97:15
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:105:23
>> Issue: [B113:request_without_timeout] Call to requests without timeout
   Location: src/ru/hse/client/ApiClient.py:125:23
Files skipped (1):
    src/ru/hse/client/AccountManager.py (syntax error while parsing AST from file)
```


Bandit после исправления только отступа в `AccountManager.py`

```text
B107 src/ru/hse/client/AccountManager.py:29 Possible hardcoded password: ''
B101 src/ru/hse/client/AccountManager.py:98 Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
B101 src/ru/hse/client/AccountManager.py:118 Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
B101 src/ru/hse/client/AccountManager.py:139 Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
```

`pytest --collect-only -q`

```text
ERROR tests/ru/hse/client/TestServerClientSystem.py
ERROR tests/ru/hse/client/TestServerlessAccountManagerAuth.py
ERROR tests/ru/hse/client/TestServerlessClientIntegrationAuth.py
ERROR tests/ru/hse/client/TestServerlessClientIntegrationData.py
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
17 tests collected, 4 errors in 0.22s
```


</details>

<details>
<summary>Отдельная проверка tests</summary>


`vulture tests — до чистки`

```text
tests/ru/hse/client/TestServerClientSystem.py:31: unused method 'server_for_tests' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:20: unused variable 'encoded_password' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:40: unused variable 'encodedIncorrect' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:241: unused variable 'manager' (60% confidence)
tests/ru/hse/client/TestServerlessClientIntegrationAuth.py:154: unused attribute 'activeSession' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:23: unused attribute 'return_value' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:116: unused attribute 'side_effect' (60% confidence)
```


`vulture tests — после чистки`

```text
tests/ru/hse/client/TestServerClientSystem.py:31: unused method 'server_for_tests' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:22: unused attribute 'return_value' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:108: unused attribute 'side_effect' (60% confidence)
```


`bandit -r tests — примеры по каждому правилу`

```text
>> Issue: [B101:assert_used] Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
   Location: tests/ru/hse/client/TestServerClientSystem.py:74:8
>> Issue: [B105:hardcoded_password_string] Possible hardcoded password: 'somePassword'
   Location: tests/ru/hse/client/TestServerlessAccountManagerAuth.py:19:27
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
   Location: tests/ru/hse/client/TestServerClientSystem.py:4:0
>> Issue: [B603:subprocess_without_shell_equals_true] subprocess call - check for execution of untrusted input.
   Location: tests/ru/hse/client/TestServerClientSystem.py:44:22
>> Issue: [B607:start_process_with_partial_path] Starting a process with a partial executable path
   Location: tests/ru/hse/client/TestServerClientSystem.py:44:22
```


</details>

<details>
<summary>После исправлений • все семь шагов локального запуска</summary>


#### 1. Black

Команда `black --check --diff src tests vulture_whitelist.py`

Код выхода **0**

    All done! ✨ 🍰 ✨
    17 files would be left unchanged.

#### 2. Flake8

Команда `flake8 src --extend-ignore=CCR001`

Код выхода **0**

_Консольный вывод отсутствует._

#### 3. Когнитивная сложность

Команда `flake8 src --select=CCR001 --max-cognitive-complexity=7`

Код выхода **0**

_Консольный вывод отсутствует._

#### 4. Pyrefly

Команда `pyrefly check --config pyrefly.toml`

Код выхода **0**

     INFO Checking project configured at `pyrefly.toml`
     INFO 0 errors

#### 5. Vulture

Команда `vulture src vulture_whitelist.py`

Код выхода **0**

_Консольный вывод отсутствует._

#### 6. Bandit

Команда `bandit -r src --baseline bandit-baseline.json`

Код выхода **0**

    [main]  INFO    profile include tests: None
    [main]  INFO    profile exclude tests: None
    [main]  INFO    cli include tests: None
    [main]  INFO    cli exclude tests: None
    [main]  INFO    running on Python 3.11.15
    Run started:2026-12-13 20:33:20.851642+00:00

    Test results:
        No issues identified.

    Code scanned:
        Total lines of code: 508
        Total lines skipped (#nosec): 0
        Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

    Run metrics:
        Total issues (by severity):
            Undefined: 0
            Low: 1
            Medium: 0
            High: 0
        Total issues (by confidence):
            Undefined: 0
            Low: 0
            Medium: 0
            High: 1
    Files skipped (0):

#### 7. Pytest

Команда `python -m pytest -q`

Код выхода **0**

    .......................................................................  [100%]
    71 passed in 5.74s

</details>
