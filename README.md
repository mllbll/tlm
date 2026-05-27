# TLM Viewer

Приложение принимает UDP-телеметрию на порту 15000, проверяет пакеты (синхромаркер и CRC) и показывает данные в таблице.

## Что нужно

- Python 3.9+
- PyQt6
- Java 11 — только если хотите гонять оригинальный `TLMClient` из задания

## Установка (один раз)

```bash
cd tlm-viewer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск с Java-клиентом

Это основной сценарий из задания.

**1. Запустите Python-приёмник:**

```bash
cd tlm-viewer
.venv/bin/python main.py
```

Откроется окно «TLM Viewer». По умолчанию слушает порт **15000**. Если приём не идёт — нажмите **Старт**.

**2. Запустите Java-клиент** (в другом терминале):

```bash
cd ..   # в корень test-task-python

export JAVA_HOME="/opt/homebrew/opt/openjdk@11/libexec/openjdk.jdk/Contents/Home"
export PATH="$JAVA_HOME/bin:$PATH"

java -cp "out:lib/*" vniiem.TLMClient
```

**3. В окне Java нажмите Start.**

Пакеты пойдут в Python-приложение. Строки с ошибками подсвечиваются красным — Java-клиент иногда специально шлёт битые пакеты, это нормально.

> **TLMServer не нужен.** Python-приложение само занимает порт 15000 и принимает данные.

### Если Java ещё не собран

```bash
cd ..   # корень test-task-python

brew install openjdk@11   # если java не установлена

mkdir -p lib out
curl -L -o lib/miglayout-core-5.3.jar \
  https://repo1.maven.org/maven2/com/miglayout/miglayout-core/5.3/miglayout-core-5.3.jar
curl -L -o lib/miglayout-swing-5.3.jar \
  https://repo1.maven.org/maven2/com/miglayout/miglayout-swing/5.3/miglayout-swing-5.3.jar

export JAVA_HOME="/opt/homebrew/opt/openjdk@11/libexec/openjdk.jdk/Contents/Home"
export PATH="$JAVA_HOME/bin:$PATH"
javac -encoding UTF-8 -d out -cp "lib/*" $(find src -name "*.java")
```

## Запуск без Java (для быстрой проверки)

**Терминал 1** — приёмник:

```bash
cd tlm-viewer
.venv/bin/python main.py
```

**Терминал 2** — тестовый отправитель:

```bash
cd tlm-viewer
.venv/bin/python send_test_packets.py
```

Остановка: `Ctrl+C` в терминале с отправителем.

## Структура проекта

```
tlm-viewer/
  main.py              — окно приложения
  tlm/packet.py        — разбор пакетов
  tlm/crc.py           — проверка CRC
  tlm/receiver.py      — приём UDP
  send_test_packets.py — тестовые пакеты без Java
```

## Если что-то пошло не так

- **Порт занят** — закройте другой процесс на 15000 или смените порт в UI.
- **Java не найдена** — `brew install openjdk@11`.
- **Нет данных в таблице** — проверьте, что в Java нажат **Start**, а в Python нажат **Старт**.
