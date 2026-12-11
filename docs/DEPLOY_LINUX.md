# DEPLOY_LINUX — instalação do zero (Ubuntu/Debian, sem Docker)

## 1. Pré-requisitos

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv python3-pip nodejs npm sqlite3 git
```

## 2. Código e instalação

```bash
sudo mkdir -p /opt/thanos-crypto && sudo chown $USER /opt/thanos-crypto
cd /opt/thanos-crypto
# copie o projeto (git clone ou rsync do workspace)
bash scripts/install.sh        # cria .venv, instala deps, migra DB, build frontend
cp .env.example .env           # edite se necessário
```

## 3. Usuário de serviço (sem privilégios)

```bash
sudo useradd -r -s /usr/sbin/nologin thanos || true
sudo chown -R thanos:thanos /opt/thanos-crypto
```

## 4. systemd

```bash
sudo cp systemd/thanos-backend.service systemd/thanos-frontend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now thanos-backend thanos-frontend
journalctl -u thanos-backend -f      # logs no journald
```

- `Restart=always` + `RestartSec=5`: auto-recuperação de falhas.
- `flock` no start script + unit singleton → instância única do motor.
- Estado recuperado do SQLite no boot (pendentes/posições intactos).
- `ProtectSystem=full` + `ReadWritePaths` restritos.

## 5. Verificação

```bash
curl localhost:8000/health                 # {"status":"ok","mode":"PAPER"}
xdg-open http://localhost:5173             # dashboard
bash scripts/run_tests.sh                  # suíte de testes
bash scripts/backup_database.sh            # backup manual
```

## 6. Backup automático (cron)

```cron
0 */6 * * * /opt/thanos-crypto/scripts/backup_database.sh
```

## Notas

- Sem Docker/Compose, Redis ou Postgres nesta fase.
- O motor só inicia com `TRADING_MODE=PAPER` e `ENABLE_LIVE_TRADING=false`.
