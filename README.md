# Мини-IPFS кластер (курсовая)

Упрощённая реализация IPFS-хранилища: две ноды (`ipfs-node-1`, `ipfs-node-2`),
сервис `uploader`, общая сеть, репликация по HTTP через `IPFS_PEER`.

## Запуск

```bash
docker compose up -d --build