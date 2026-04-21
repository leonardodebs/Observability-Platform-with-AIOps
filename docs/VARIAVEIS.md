# Variáveis de Ambiente - ObserveIQ

Este documento apresenta todas as variáveis de ambiente necessárias para configurar o ObserveIQ em diferentes ambientes.

---

## 1. Arquivo de Exemplo

Copie o arquivo `.env.example` para `.env` e configure os valores:

```bash
cp .env.example .env
```

---

## 2. Variáveis Obrigatórias

### 2.1 Banco de Dados

| Variável | Descrição | Exemplo |
|----------|----------|---------|
| `DATABASE_URL` | String de conexão PostgreSQL | `postgresql://user:pass@host:5432/db` |

**Desenvolvimento Local:**
```
DATABASE_URL=postgresql+asyncpg://observeiq:observeiq_secret@postgres:5432/observeiq
```

**Produção AWS:**
```
DATABASE_URL=postgresql+asyncpg://observeiq:${DB_PASSWORD}@observeiq-postgres.xxxx.us-east-1.rds.amazonaws.com:5432/observeiq
```

---

### 2.2 Redis

| Variável | Descrição | Exemplo |
|----------|----------|---------|
| `REDIS_URL` | String de conexão Redis | `redis://:pass@host:6379` |

**Desenvolvimento Local:**
```
REDIS_URL=redis://:observeiq_secret@redis:6379
```

**Produção AWS:**
```
REDIS_URL=redis://:${REDIS_PASSWORD}@observeiq-redis.xxxx.cache.amazonaws.com:6379
```

---

## 3. Variáveis Opcionais

### 3.1 InfluxDB (Métricas)

| Variável | Descrição | Padrão |
|----------|----------|--------|
| `INFLUX_URL` | URL do InfluxDB | `http://influxdb:8086` |
| `INFLUX_TOKEN` | Token de autenticação | `observeiq-token-secret` |
| `INFLUX_ORG` | Organização | `observeiq` |
| `INFLUX_BUCKET` | Bucket para métricas | `metrics` |

---

### 3.2 AWS Bedrock (IA)

| Variável | Descrição | Padrão |
|----------|----------|--------|
| `AWS_REGION` | Região AWS | `us-east-1` |
| `AWS_ACCESS_KEY_ID` | Access Key AWS | - |
| `AWS_SECRET_ACCESS_KEY` | Secret Key AWS | - |
| `BEDROCK_MODEL_ID` | Modelo Claude | `anthropic.claude-3-haiku-20240307-v1-0` |

**Exemplo:**
```bash
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1-0
```

---

### 3.3 Notificações - Slack

| Variável | Descrição | Formato |
|----------|----------|---------|
| `SLACK_WEBHOOK_URL` | Webhook do Slack | `https://hooks.slack.com/services/XXX/YYY/ZZZ` |

**Obter webhook:**
1. Acesse https://api.slack.com/messaging/webhooks
2. Crie um novo app ou use um existente
3. Ative "Incoming Webhooks"
4. Crie um novo webhook para o canal desejado

---

### 3.4 Notificações - Email (SMTP)

| Variável | Descrição | Exemplo |
|----------|----------|---------|
| `SMTP_HOST` | Servidor SMTP | `smtp.gmail.com` |
| `SMTP_PORT` | Porta SMTP | `587` |
| `SMTP_USER` | Usuário SMTP | `alerts@empresa.com` |
| `SMTP_PASSWORD` | Senha SMTP | `app_password` |
| `SMTP_FROM` | Email remetente | `alerts@empresa.com` |

**Exemplo Gmail (com App Password):**
```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seuemail@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx  # App Password
SMTP_FROM=alerts@empresa.com
```

**Configurar App Password Gmail:**
1. Acesse https://myaccount.google.com/apppasswords
2. Gere uma senha para "Mail"
3. Use a senha gerada no `SMTP_PASSWORD`

---

### 3.5 Notificações - PagerDuty

| Variável | Descrição | Formato |
|----------|----------|---------|
| `PAGERDUTY_WEBHOOK_URL` | Webhook PagerDuty | `https://events.pagerduty.com/v2/enqueue` |

---

## 4. Variáveis de Ambiente - Desenvolvimento

### 4.1 `.env` Completo (Desenvolvimento)

```bash
# ===========================================
# BANCO DE DADOS
# ===========================================
DATABASE_URL=postgresql+asyncpg://observeiq:observeiq_secret@localhost:5432/observeiq

# ===========================================
# REDIS
# ===========================================
REDIS_URL=redis://:observeiq_secret@localhost:6379

# ===========================================
# INFLUXDB
# ===========================================
INFLUX_URL=http://localhost:8086
INFLUX_TOKEN=observeiq-token-secret
INFLUX_ORG=observeiq
INFLUX_BUCKET=metrics

# ===========================================
# AWS (OPCIONAL - Para análise de IA)
# ===========================================
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1-0

# ===========================================
# SLACK (OPCIONAL)
# ===========================================
SLACK_WEBHOOK_URL=

# ===========================================
# EMAIL (OPCIONAL)
# ===========================================
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=alerts@localhost

# ===========================================
# PAGERDUTY (OPCIONAL)
# ===========================================
PAGERDUTY_WEBHOOK_URL=
```

---

## 5. Variáveis de Ambiente - Produção AWS

### 5.1 ECS Task Definition

```json
{
  "environment": [
    {"name": "DATABASE_URL", "value": "postgresql+asyncpg://observeiq:${ssm:/observeiq/db_password}@${aws_rds_db_instance.postgres.endpoint}:5432/observeiq"},
    {"name": "REDIS_URL", "value": "redis://:${ssm:/observeiq/redis_password}@${aws_elasticache_cluster.redis.primary_endpoint_address}:6379"},
    {"name": "AWS_REGION", "value": "us-east-1"},
    {"name": "BEDROCK_MODEL_ID", "value": "anthropic.claude-3-haiku-20240307-v1-0"},
    {"name": "SLACK_WEBHOOK_URL", "value": "${ssm:/observeiq/slack_webhook}"}
  ],
  "secrets": [
    {"name": "AWS_ACCESS_KEY_ID", "valueFrom": "${ssm:/observeiq/aws_access_key_id}"},
    {"name": "AWS_SECRET_ACCESS_KEY", "valueFrom": "${ssm:/observeiq/aws_secret_access_key}"},
    {"name": "SMTP_PASSWORD", "valueFrom": "${ssm:/observeiq/smtp_password}"}
  ]
}
```

### 5.2 Terraform Variables

```hcl
# terraform/terraform.tfvars
aws_region = "us-east-1"
environment = "production"
db_instance_class = "db.t3.micro"
redis_node_type = "cache.t3.micro"
ecr_registry = "123456789012.dkr.ecr.us-east-1.amazonaws.com"
image_tag = "v1.0.0"
certificate_domain = "observeiq.example.com"
```

---

## 6. Variáveis de Ambiente - Kubernetes

### 6.1 Helm Values

```yaml
# helm/values-production.yaml

env:
  database:
    url: "postgresql://observeiq:${DB_PASSWORD}@postgres:5432/observeiq"
  redis:
    url: "redis://:${REDIS_PASSWORD}@redis:6379"
  aws:
    region: "us-east-1"
    bedrockModel: "anthropic.claude-3-haiku-20240307-v1-0"

# ConfigMap para valores não sensíveis
envConfigMap:
  INFLUX_URL: "http://influxdb:8086"
  INFLUX_ORG: "observeiq"
  INFLUX_BUCKET: "metrics"

# Secrets (use kubectl create secret)
secretEnv:
  - DATABASE_URL
  - REDIS_PASSWORD
  - AWS_ACCESS_KEY_ID
  - AWS_SECRET_ACCESS_KEY
  - SLACK_WEBHOOK_URL
  - SMTP_PASSWORD
```

### 6.2 Criar Secrets

```bash
# Criar secret com variáveis
kubectl create secret generic observeiq-secrets \
  --from-literal=database-url='postgresql://...' \
  --from-literal=redis-password='xxx' \
  --from-literal=aws-access-key-id='xxx' \
  --from-literal=aws-secret-access-key='xxx' \
  --from-literal=slack-webhook-url='https://...' \
  --from-literal=smtp-password='xxx'
```

---

## 7. Variáveis do Agente

### 7.1 Configuração via YAML

O agente utiliza arquivo de configuração `agent/config.yaml`:

```yaml
targets:
  - name: production-api
    endpoint: http://api:8000/api/v1/metrics
    labels:
      env: production
      service: api
      region: us-east-1

interval: 30

batch_size: 10

retry:
  max_attempts: 3
  backoff_seconds: 5
```

### 7.2 Variáveis de Ambiente do Agente

| Variável | Descrição | Padrão |
|----------|----------|--------|
| `API_ENDPOINT` | URL da API | `http://api:8000` |
| `CONFIG_FILE` | Caminho config | `/app/config.yaml` |

---

## 8. Variáveis do Dashboard

| Variável | Descrição | Padrão |
|----------|----------|--------|
| `VITE_API_URL` | URL da API | `http://localhost:8000` |
| `VITE_WS_URL` | WebSocket URL | `ws://localhost:8000` |

**Nota:** Variáveis com prefixo `VITE_` são build-time (precisam ser definidas no build).

---

## 9. Segurança

### 9.1 Práticas Recomendadas

1. **Nunca commite valores reais** - Use `.gitignore`:
   ```gitignore
   .env
   .env.local
   *.tfstate
   ```

2. **Use Secrets Manager** - Em produção:
   - AWS Systems Manager Parameter Store
   - AWS Secrets Manager
   - HashiCorp Vault

3. **Rotate credenciais** - Mude senhas regularmente

4. **最小权限** - Cada serviço deve ter apenas as permissões necessárias

### 9.2 Exemplo AWS SSM

```bash
# Criar parâmetros no SSM
aws ssm put-parameter \
  --name /observeiq/db_password \
  --value "senha_segura" \
  --type SecureString \
  --region us-east-1

# Ler parâmetro
aws ssm get-parameter \
  --name /observeiq/db_password \
  --with-decryption \
  --region us-east-1
```

---

## 10. Troubleshooting

### 10.1 Erro: "Connection refused"

**Causa:** Serviço não iniciado ou porta errada

**Solução:**
```bash
# Verificar serviços
docker-compose ps

# Verificar logs
docker-compose logs <serviço>
```

### 10.2 Erro: "Authentication failed"

**Causa:** Credenciais inválidas

**Solução:**
```bash
# Testar conexão PostgreSQL
docker exec -it observeiq-postgres psql -U observeiq -c "SELECT 1"

# Testar conexão Redis
docker exec -it observeiq-redis redis-cli ping
```

### 10.3 Erro: "Access Denied" (AWS)

**Causa:** Credenciais AWS incorretas ou sem permissão

**Solução:**
```bash
# Verificar credenciais
aws sts get-caller-identity

# Testar Bedrock
aws bedrock list-foundation-models --region us-east-1
```

---

## 11. Resumo Rápido

| Serviço | Variáveis Obrigatórias |
|---------|------------------------|
| API | `DATABASE_URL`, `REDIS_URL` |
| IA (Bedrock) | `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` |
| Slack | `SLACK_WEBHOOK_URL` |
| Email | `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` |
| PagerDuty | `PAGERDUTY_WEBHOOK_URL` |
| Dashboard | `VITE_API_URL` |
