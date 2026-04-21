# Runbook Operacional - ObserveIQ

Este documento contém os procedimentos operacionais diários, troubleshooting e manutenção do ObserveIQ.

---

## 1. Operações Diárias

### 1.1 Verificar Status dos Serviços

```bash
# Verificar se todos os serviços estão rodando
docker-compose ps

# Verificar logs da API
docker-compose logs api --tail=50

# Verificar logs do Dashboard
docker-compose logs dashboard --tail=50

# Verificar health da API
curl http://localhost:8000/api/v1/health
```

**Resultado esperado:**
```json
{
  "status": "healthy",
  "database": "healthy",
  "redis": "healthy",
  "influxdb": "healthy"
}
```

### 1.2 Verificar Métricas

```bash
# Métricas recentes
curl http://localhost:8000/api/v1/metrics?limit=10

# Agregação de métricas
curl http://localhost:8000/api/v1/metrics/aggregate?source=production-api&interval=5m
```

### 1.3 Verificar Alertas

```bash
# Alertas ativos
curl http://localhost:8000/api/v1/alerts?status=firing

# Histórico de alertas
curl http://localhost:8000/api/v1/alerts/history?days=7
```

---

## 2. Troubleshooting

### 2.1 API Não Inicia

**Sintoma:** `docker-compose up` falha ou API não responde

**Diagnóstico:**
```bash
# Ver logs
docker-compose logs api

# Verificar portas em uso
netstat -ano | findstr "8000"
```

**Soluções:**

1. **Porta em uso:**
   ```bash
   # Matar processo na porta 8000
   netstat -ano | findstr ":8000"
   taskkill /PID <PID> /F
   ```

2. **Erro de banco:**
   ```bash
   # Recriar banco
   docker-compose down -v
   docker-compose up -d
   ```

3. **Variáveis de ambiente:**
   ```bash
   # Verificar .env
   cp .env.example .env
   # Editar com valores válidos
   ```

---

### 2.2 Agente Não Envia Métricas

**Sintoma:** Métricas não aparecem no dashboard

**Diagnóstico:**
```bash
# Ver logs do agente
docker-compose logs mock-agent

# Testar manualmente
curl -X POST http://localhost:8000/api/v1/metrics \
  -H "Content-Type: application/json" \
  -d '{"metrics": {...}, "labels": {}, "source": "test"}'
```

**Soluções:**

1. **API offline:** Iniciar API primeiro
   ```bash
   docker-compose up -d postgres redis influxdb api
   ```

2. **Erro de rede:** Verificar conectividade
   ```bash
   docker exec observeiq-mock-agent ping -c 3 api
   ```

3. **Timeout:** Aumentar timeout no `config.yaml`:
   ```yaml
   retry:
     max_attempts: 5
     backoff_seconds: 10
   ```

---

### 2.3 Logs Não São Processados

**Sintoma:** Logs chegam mas não aparecem no dashboard

**Diagnóstico:**
```bash
# Verificar logs no banco
curl http://localhost:8000/api/v1/logs?limit=5

# Ver Redis
docker exec observeiq-redis redis-cli XLEN logs:ingest
```

**Soluções:**

1. ** severity errado:** Usar valores válidos: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
   ```json
   {"severity": "ERROR", "message": "..."}
   ```

2. **Redis cheio:** Limpar streams antigos
   ```bash
   docker exec observeiq-redis redis-cli XTRIM logs:ingest MAXLEN 1000
   ```

---

### 2.4 Análise de IA Não Funciona

**Sintoma:** Logs ERROR não são analisados pelo Claude

**Diagnóstico:**
```bash
# Verificar variáveis AWS
docker exec observeiq-api env | grep AWS

# Verificar bedrock no log
docker-compose logs api | grep -i bedrock
```

**Soluções:**

1. **AWS não configurado:** Definir variáveis:
   ```bash
   export AWS_ACCESS_KEY_ID=AKIA...
   export AWS_SECRET_ACCESS_KEY=...
   export AWS_REGION=us-east-1
   ```

2. **Perissão negada:** Verificar role IAM
   ```hcl
   # Terraform já cria a policy necessária
   # Verificar no console AWS IAM
   ```

3. **Fallback:** Sistema retorna análise simulada
   - Esto é esperado quando AWS não está configurado

---

### 2.5 Alertas Não São_Enviados

**Sintoma:** Alertas dispara mas não chega no Slack/Email

**Diagnóstico:**
```bash
# Ver logs de alerta
docker-compose logs api | grep -i alert

# Verificar regra
curl http://localhost:8000/api/v1/alert-rules
```

**Soluções:**

1. **Webhook inválido:** Configurar corretamente
   ```bash
   export SLACK_WEBHOOK_URL=https://hooks.slack.com/...
   ```

2. **SMTP não configurado:** Para email
   ```bash
   export SMTP_HOST=smtp.gmail.com
   export SMTP_PORT=587
   export SMTP_USER=seuemail@gmail.com
   export SMTP_PASSWORD=app_password
   ```

3. **Regra desabilitada:** Habilitar regra
   ```bash
   curl -X PATCH http://localhost:8000/api/v1/alert-rules/{id} \
     -H "Content-Type: application/json" \
     -d '{"enabled": true}'
   ```

---

### 2.6 Dashboard Não Conecta na API

**Sintoma:** Dashboard mostra "Erro de conexão"

**Diagnóstico:**
```bash
# Verificar variáveis do dashboard
docker inspect observeiq-dashboard | grep -i ENV

# Testar conectividade
docker exec observeiq-dashboard curl -s http://api:8000/api/v1/health
```

**Solução:**
```yaml
# docker-compose.yml - ajustar variável
environment:
  VITE_API_URL: http://api:8000  # para Docker interno
  # ou http://localhost:8000     # para desenvolvimento local
```

---

## 3. Manutenção

### 3.1 Limpar Dados Antigos

```bash
# Conectar no PostgreSQL
docker exec -it observeiq-postgres psql -U observeiq

-- Limpar métricas antigas (mais de 30 dias)
DELETE FROM metrics WHERE timestamp < NOW() - INTERVAL '30 days';

-- Limpar logs antigos (mais de 90 dias)
DELETE FROM logs WHERE timestamp < NOW() - INTERVAL '90 days';

-- Limpar insights de IA antigos
DELETE FROM ai_insights WHERE created_at < NOW() - INTERVAL '30 days';
```

### 3.2 Restart de Serviços

```bash
#Restart geral
docker-compose restart

# Restart específico
docker-compose restart api
docker-compose restart agent
```

### 3.3 Atualizar Imagens

```bash
# Baixar novas imagens
docker-compose pull

# Recriar container
docker-compose up -d --force-recreate
```

### 3.4 Backup do Banco

```bash
# Backup
docker exec observeiq-postgres pg_dump -U observeiq observeiq > backup_$(date +%Y%m%d).sql

# Restore
docker exec -i observeiq-postgres psql -U observeiq observeiq < backup_20240101.sql
```

---

## 4. Comandos Úteis

### 4.1 API

```bash
# Health
curl http://localhost:8000/api/v1/health

# Métricas
curl http://localhost:8000/api/v1/metrics
curl http://localhost:8000/api/v1/metrics/latest
curl http://localhost:8000/api/v1/metrics/aggregate?source=api&interval=5m

# Logs
curl http://localhost:8000/api/v1/logs
curl http://localhost:8000/api/v1/logs?severity=ERROR
curl http://localhost:8000/api/v1/logs?search=timeout

# Alertas
curl http://localhost:8000/api/v1/alerts
curl http://localhost:8000/api/v1/alert-rules

# Insights
curl http://localhost:8000/api/v1/insights/latest

# Dashboard
curl http://localhost:8000/api/v1/dashboard/summary
```

### 4.2 Docker

```bash
# Ver logs em tempo real
docker-compose logs -f

# Ver recursos
docker stats

# Ver redes
docker network ls

# Ver volumes
docker volume ls
```

### 4.3 Agente

```bash
# Conectar no container
docker exec -it observeiq-mock-agent /bin/bash

# Ver config
docker exec observeiq-mock-agent cat /app/config.yaml

# Ver процесу
docker exec observeiq-mock-agent ps aux
```

---

## 5. Monitoramento

### 5.1 Alertas de Sistema

Configure monitoramentos externos para:

- **CPU > 80%**: Alerta de capacidade
- **Memória > 85%**: Alerta de memória
- **Disk > 90%**: Alerta de disco
- **API down**: Alerta de disponibilidade

### 5.2 Logs de Auditoria

```bash
# Ver erros recentes
docker-compose logs --since=1h | grep -i error

# Ver warnings
docker-compose logs --since=1h | grep -i warn
```

---

## 6. Escalação

### 6.1 Quando Escalar

| Métrica | Limite | Ação |
|--------|-------|------|
| CPU API | >70% | Aumentar réplicas |
| Memória API | >80% | Aumentar memória |
| Latência | >500ms | Verificar banco |
| Erros 5xx | >1% | Verificar logs |

### 6.2 Como Escalar (Docker)

```yaml
# docker-compose.yml
api:
  deploy:
    replicas: 2  # Aumentar para 3-4
    resources:
      limits:
        cpus: '1'
        memory: 1G
```

### 6.3 Como Escalar (AWS ECS)

```bash
# Via CLI
aws ecs update-service \
  --cluster observeiq-cluster \
  --service observeiq-api \
  --desired-count 4 \
  --force-new-deployment
```

---

## 7. Contatos de Emergência

| Serviço | Contato |
|---------|--------|
| DevOps | devops@empresa.com |
| SRE | sre@empresa.com |
| AWS Support | Basic/Professional |

---

## 8. Referência Rápida

```bash
# Iniciar
docker-compose up -d

# Parar
docker-compose down

# Logs
docker-compose logs -f api

# Reiniciar
docker-compose restart

# health
curl localhost:8000/api/v1/health
```