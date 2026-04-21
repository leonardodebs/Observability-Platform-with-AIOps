# Documentação de Arquitetura - ObserveIQ

## Visão Geral do Sistema

O ObserveIQ é uma plataforma de observabilidade cloud-native construída para coletar métricas, processar logs, detectar anomalias usando IA e enviar alertas inteligentes. A arquitetura segue princípios de microsserviços com componentes desacoplados.

---

## 1. Componentes Principais

### 1.1 Agente de Coleta de Métricas (`agent/`)

**Responsabilidade:** Coletar métricas do sistema host e enviar para a API backend.

**Tecnologia:** Python 3.11+ com biblioteca `psutil`

**Métricas Coletadas:**
- **CPU**: Uso percentual a cada 1 segundo
- **Memória**: Total, usado, livre, percentual
- **Disco**: Total, usado, livre, percentual
- **Rede**: Bytes enviados/recebidos, pacotes, erros

**Configuração:**
- Intervalo de coleta: 30 segundos (configurável)
- Destino: HTTP POST para `/api/v1/metrics`
- Labels customizáveis por alvo

**Fluxo de Execução:**
```
1. Carrega config.yaml
2. Coleta métricas do sistema (psutil)
3. Envia via HTTP com retry (3 tentativas)
4. Aguarda intervalo configurado
5. Repete ciclo
```

---

### 1.2 API Backend (`api/`)

**Responsabilidade:** Receber, processar e armazenar métricas e logs. Orquestrar análise de IA e alertas.

**Tecnologia:** FastAPI + Uvicorn + SQLAlchemy Async + Redis AsyncIO

#### Routers Principais:

| Router | Endpoint | Descrição |
|--------|----------|----------|
| `metrics` | `POST /api/v1/metrics` | Receber métricas |
| `logs` | `POST /api/v1/logs` | Ingerir logs |
| `alerts` | `GET/POST /api/v1/alerts` | Gerenciar alertas |
| `insights` | `GET /api/v1/insights` | Resultados de IA |
| `health` | `GET /api/v1/health` | Health check |

#### Serviços:

| Serviço | Descrição |
|---------|----------|
| `database.py` | Gerenciamento PostgreSQL async |
| `redis.py` | Cliente Redis Streams |
| `bedrock.py` | Integração AWS Bedrock |
| `alerting.py` | Motor de alertas |
| `ingestion.py` | Processamento de logs |

#### Modelos de Dados:

```python
# MétricaIndividual
Metric:
  - id: int (PK)
  - source: str
  - timestamp: datetime
  - cpu_usage: float
  - memory_*: float
  - disk_*: float
  - network_*: int
  - labels: JSON

# Log de Aplicação
LogEntry:
  - id: int (PK)
  - timestamp: datetime
  - source: str
  - service: str
  - severity: str (DEBUG|INFO|WARNING|ERROR|CRITICAL)
  - message: text
  - ai_severity_score: int (1-10)
  - ai_root_cause: text
  - ai_recommended_action: text
  - created_at: datetime

# Alerta
Alert:
  - id: int (PK)
  - rule_id: int
  - rule_name: str
  - severity: str
  - status: str (firing|resolved)
  - message: text
  - fired_at: datetime
  - resolved_at: datetime
```

---

### 1.3 Pipeline de Logs

**Fluxo de Ingestão:**

```
HTTP POST /logs (Fluent Bit compatible)
         │
         ▼
┌─────────────────┐
│ Validação       │ ← Pydantic schemas
│ Normalização    │ ← Timestamp, service, enrich
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Filtro          │ ← severity: ERROR|CRITICAL
│                 │   → Análise IA
└─────────────────┘
         │
    ┌──────┴──────┐
    ▼             ▼
┌────────┐   ┌─────────────────┐
│ PostgreSQL    │   │ AWS Bedrock     │
│             │   │ (Claude Haiku)│
└────────┘   └─────────────────┘
    │             │
    └──────┬──────┘
         ▼
┌─────────────────┐
│ AI Insights      │ ← Armazena análise
└─────────────────┘
```

**Endpoint Compatível Fluent Bit:**

O endpoint `/api/v1/logs` aceita o formato JSON padrão do output HTTP do Fluent Bit:

```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "service": "api",
  "severity": "ERROR",
  "message": "Connection timeout"
}
```

---

### 1.4 Análise com IA (AWS Bedrock)

**Fluxo:**

```
Log com severity ERROR|CRITICAL
         │
         ▼
┌─────────────────────┐
│ Deduplicação         │ ← Cache em memória
│ (5 min window)      │   ← Hash(service + message)
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ AWS Bedrock         │ ← Claude Haiku
│ InvokeModel API      │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ RespostaParseada     │
│ - severity_score   │ ← 1-10
│ - root_cause      │ ← Hipótese
│ - recommended    │ ← Ação
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ Armazenar          │
│ PostgreSQL        │
└─────────────────────┘
```

**Prompt Envio para Claude:**

```
Você é um SRE analisando logs.
Analise o log e retorne JSON com:
1. severity_score: 1-10
2. root_cause: hipótese (max 200 chars)
3. recommended_action: ação (max 300 chars)
```

---

### 1.5 Motor de Alertas

**Arquitetura de Regras:**

```yaml
rules:
  - name: high-cpu
    metric: cpu_usage      # Nome da métrica
    condition: above    # above|below
    threshold: 80      # Valor limite
    duration: 300      # Tempo em segundos
    severity: warning   # info|warning|error|critical
```

**Estados de Alerta:**

```
firing ──► resolved
  │
  └──► silenced (até X minutos)
```

**Canais de Notificação:**

| Canal | Tipo | Configuração |
|-------|------|-----------|
| Slack | Webhook | `SLACK_WEBHOOK_URL` |
| Email | SMTP | `SMTP_*` variáveis |
| PagerDuty | Webhook | `PAGERDUTY_WEBHOOK_URL` |

---

### 1.6 Dashboard (Frontend)

**Tecnologia:** React 18 + TailwindCSS + Recharts

**Páginas:**

| Página | Descrição |
|--------|-----------|
| Dashboard | Visão geral com gráficos temps real |
| Metrics | Gráficos de métricas históricas |
| Logs | Explorador de logs com filtros |
| Alerts | Timeline de alertas com MTTR |
| Insights | Feed de análises de IA |

**WebSocket:**

```
WS /ws/metrics
         │
         ▼
    Broadcast para todos clientes
    (a cada 10 segundos)
```

---

## 2. Infraestrutura

### 2.1 AWS (Terraform)

```
┌─────────────────────────────────────────────────────────────┐
│                      VPC (10.0.0.0/16)                      │
├─────────────────────────────────────────────────────────────┤
│  Subnets Privadas     │  Subnets Públicas                    │
│  ┌─────────────────┐ │  ┌──────────��──────┐                │
│  │ 10.0.1.0/24    │  │ 10.0.101.0/24   │ ← ALB         │
│  │ 10.0.2.0/24    │  │ 10.0.102.0/24   │                │
│  └─────────────────┘ │  └─────────────────┘                │
│         │             │                                      │
│         ▼             │                                      │
│  ┌──────────────────────────────────────────────┐           │
│  │ ECS Fargate                               │           │
│  │ - observeiq-api (x2)                    │           │
│  │ - observeiq-dashboard (x2)            │           │
│  └──────────────────────────────────────────────┘           │
│         │                                                   │
│         ▼                                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ RDS Postgres│  │ ElastiCache  │  │ CloudWatch  │        │
│  │ t3.micro    │  │ Redis       │  │ Logs        │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Kubernetes (Helm)

```yaml
# values.yaml relevante
replicaCount: 2

image:
  registry: 123456789012.dkr.ecr.us-east-1.amazonaws.com

resources:
  api:
    cpu: 500m
    memory: 512Mi
  dashboard:
    cpu: 500m
    memory: 512Mi

ingress:
  enabled: true
  hosts:
    - observeiq.example.com
```

---

## 3. Fluxo de Dados

### 3.1 Métricas

```
[Agente] ─HTTP POST─► [API] ──[SQLAlchemy]──► [PostgreSQL]
                              │
                              └──[WebSocket]──► [Dashboard]
```

### 3.2 Logs

```
[Fluent Bit] ─HTTP POST─► [API]
                              │
                         ┌────┴────┐
                         ▼         ▼
                    [PostgreSQL] [Redis Streams]
                         │         │
                         ▼         ▼
                    [AWS Bedrock] ──► [IA Insights]
                         │         │
                         ▼         ▼
                    [PostgreSQL]   [Alertas]
```

---

## 4. Segurança

### 4.1 IAM (Least Privilege)

```hcl
# Função ECS com permissões mínimas
resource "aws_iam_policy" "bedrock_invoke" {
  policy = jsonencode({
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"],
      "Resource": "arn:aws:bedrock:*:model/anthropic.claude-3-haiku*"
    }]
  })
}
```

### 4.2 Rede

- Subnets privadas para ECS tasks
- ALB em subnets públicas (com ACL)
- Security Groups com portas específicas
- TLS/SSL via ACM

---

## 5. Custo Estimado (AWS)

| Serviço | Tipo | Custo Mensal (estimado) |
|---------|------|----------------------|
| ECS Fargate | 2 vCPU + 1GB | ~$50 |
| RDS t3.micro | db.t3.micro | ~$15 |
| ElastiCache | cache.t3.micro | ~$15 |
| ALB | Por request | ~$20 |
| Data Transfer | ~10GB | ~$5 |
| Bedrock (opcional) | Input tokens | ~$10-50 |
| **Total** | | **~$115-155/mês** |

---

## 6. Scaling

### Horizontal

- ECS: Auto-scaling baseado em CPU (>70%)/Memory (>80%)
- RDS: Vertical scaling (db.t3.small → medium)
- Redis: Adicionar réplicas

### Vertical

| Komponente | Atual |
|-----------|-------|
| API | cpu: 256→512, memory: 512→1024 |
| Dashboard | cpu: 256→512, memory: 512→1024 |
| Agent | cpu: 100→200, memory: 128→256 |

---

## 7. Monitoramento

### Health Checks

- API: `GET /api/v1/health`
- DB: `SELECT 1`
- Redis: `PING`

### Métricas de Negócio

- `http_requests_total`
- `metrics_ingested_total`
- `logs_ingested_total`
- `alerts_fired_total`
- `ai_analysis_total`

---

## 8. Disaster Recovery

### Backup

- PostgreSQL: Backup automático (7 dias retenção)
- Redis: AOF enabled
- S3: Remote state Terraform

### Recovery Point Objective (RPO)

- PostgreSQL: 5 min
- Redis: 1 min
- Código: Git

### Recovery Time Objective (RTO)

- Banco: ~30 min
- Aplicação: ~15 min
- Total: ~45 min