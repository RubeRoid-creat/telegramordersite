# Решение проблемы с git pull

## Проблема

При выполнении `git pull origin main` появляется ошибка:
```
error: Your local changes to the following files would be overwritten by merge:
    install.sh
    setup_systemd.sh
    update.sh
Please commit your changes or stash them before you merge.
```

---

## Быстрое решение

### Вариант 1: Сохранить локальные изменения (stash) - рекомендуется

Если вы вносили изменения вручную и хотите их сохранить:

```bash
cd ~/telegramordersite  # или ~/projects/telegramordersite

# Сохранить локальные изменения
git stash

# Получить обновления
git pull origin main

# Если нужно, вернуть ваши изменения (опционально)
git stash pop
```

---

### Вариант 2: Отменить локальные изменения (reset)

Если ваши локальные изменения не нужны и можно их отменить:

```bash
cd ~/telegramordersite  # или ~/projects/telegramordersite

# Отменить все локальные изменения
git reset --hard HEAD

# Получить обновления
git pull origin main
```

⚠️ **Внимание:** Это удалит все ваши локальные изменения без возможности восстановления!

---

### Вариант 3: Закоммитить локальные изменения

Если вы хотите сохранить изменения в истории Git:

```bash
cd ~/telegramordersite  # или ~/projects/telegramordersite

# Добавить измененные файлы
git add install.sh setup_systemd.sh update.sh

# Закоммитить
git commit -m "Local changes to setup scripts"

# Получить обновления (может потребоваться разрешение конфликтов)
git pull origin main
```

---

## Проверка изменений

Перед тем как отменить изменения, можно посмотреть, что было изменено:

```bash
# Посмотреть изменения в файлах
git diff install.sh
git diff setup_systemd.sh
git diff update.sh

# Или все изменения сразу
git diff
```

---

## После успешного pull

После того как `git pull` выполнится успешно:

```bash
# Запустите скрипт исправления
chmod +x fix_service.sh
./fix_service.sh
```

---

## Если возникли конфликты

Если после `git pull` появились конфликты:

```bash
# Посмотреть файлы с конфликтами
git status

# Разрешить конфликты вручную
nano install.sh  # или другой файл с конфликтом

# После разрешения конфликтов
git add .
git commit -m "Resolve merge conflicts"
```

---

## Рекомендация

Для сервера лучше всего использовать **Вариант 2** (reset), так как:
- Локальные изменения на сервере обычно не нужны
- Важнее получить актуальные исправления из репозитория
- Скрипты из репозитория уже содержат все необходимые исправления

```bash
cd ~/telegramordersite
git reset --hard HEAD
git pull origin main
chmod +x fix_service.sh
./fix_service.sh
```
