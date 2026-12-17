#!/usr/bin/env bash
# Установка на Raspberry Pi. Интернет нужен ТОЛЬКО здесь: системы, пакеты и модели.
# После этого ассистент работает полностью автономно.
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_NAME="${SUDO_USER:-$(whoami)}"

echo "==> Системные пакеты"
sudo apt-get update
sudo apt-get install -y python3-venv python3-dev portaudio19-dev \
    libasound2-dev libatlas-base-dev alsa-utils unzip curl
sudo usermod -aG audio "$USER_NAME" || true

echo "==> Виртуальное окружение Python"
if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
    python3 -m venv "$APP_DIR/.venv"
fi
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"

echo "==> Локальные модели (один раз)"
mkdir -p "$APP_DIR/models"
if [ ! -d "$APP_DIR/models/vosk-model-small-ru-0.22" ]; then
    curl -L --retry 3 -o /tmp/altron-vosk.zip \
        "https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip"
    unzip -q -o /tmp/altron-vosk.zip -d "$APP_DIR/models"
    rm -f /tmp/altron-vosk.zip
fi
for voice in ruslan irina; do
    base="https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/${voice}/medium/ru_RU-${voice}-medium.onnx"
    if [ ! -f "$APP_DIR/models/ru_RU-${voice}-medium.onnx" ]; then
        curl -L --retry 3 -o "$APP_DIR/models/ru_RU-${voice}-medium.onnx" "$base"
    fi
    if [ ! -f "$APP_DIR/models/ru_RU-${voice}-medium.onnx.json" ]; then
        curl -L --retry 3 -o "$APP_DIR/models/ru_RU-${voice}-medium.onnx.json" "${base}.json"
    fi
done

echo "==> Права на установку времени (для команды «установи время»)"
echo "${USER_NAME} ALL=(ALL) NOPASSWD: /usr/bin/date" | \
    sudo tee /etc/sudoers.d/altron-date >/dev/null
sudo chmod 440 /etc/sudoers.d/altron-date

echo "==> Автозапуск"
sudo tee /etc/systemd/system/altron.service >/dev/null <<EOF
[Unit]
Description=Altron - lokalnyi golosovoi pomoshchnik
After=sound.target
Wants=sound.target

[Service]
Type=simple
User=${USER_NAME}
WorkingDirectory=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
ExecStart=${APP_DIR}/.venv/bin/python ${APP_DIR}/Altron.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable altron.service
sudo systemctl restart altron.service

echo
echo "Готово. Проверка: systemctl status altron.service"
echo "Логи: journalctl -u altron.service -f"
echo "Устройства: .venv/bin/python Altron.py --check-audio"
