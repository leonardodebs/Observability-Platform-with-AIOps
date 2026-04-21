# Estimativa de Custos AWS - ObserveIQ

Este documento detalha os custos operacionais estimados para manter a plataforma **ObserveIQ** rodando na AWS, considerando diferentes cenários de uso.

## 1. Cenário de Produção (Alta Disponibilidade)
Este cenário utiliza a arquitetura padrão definida no Terraform, com subnets privadas e redundância básica.

| Recurso | Unidade / Tipo | Preço Mensal (Estimado) | Razão do Uso |
| :--- | :--- | :--- | :--- |
| **NAT Gateway** | 1 Unidade + Processamento | $32.40 | Conectividade segura para subnets privadas. |
| **ALB (Load Balancer)** | 1 Unidade | $16.20 | Distribuição de tráfego e terminação SSL/TLS. |
| **RDS PostgreSQL** | db.t3.micro (20GB Storage) | $13.50 | Banco de dados persistente de usuários e metadados. |
| **ElastiCache (Redis)** | cache.t3.micro | $12.18 | Cache de logs e fila de processamento. |
| **ECS Fargate** | 4 Tasks (0.25 vCPU / 0.5GB) | $15.80 | Backend (API) e Frontend (Dashboard). |
| **AWS Bedrock** | Claude 3 Haiku (1M tokens) | $0.25 | Análise de logs via IA (valor irrisório no início). |
| **CloudWatch** | Logs e Métricas | $5.00 | Monitoramento e retenção de logs da plataforma. |
| **S3 & ECR** | Armazenamento de Imagens/Logs | $2.00 | Repositório de imagens Docker e logs frios. |
| **TOTAL ESTIMADO** | | **$97.33 / mês** | Aproximadamente **R$ 500,00** (Câmbio BRL). |

---

## 2. Cenário "Low Cost" (Desenvolvimento / Teste)
Sugestões de alterações arquiteturais para reduzir o custo em até 50%.

| Ação de Economia | Economia Mensal | Novo Total Estimado |
| :--- | :--- | :--- |
| **Remover NAT Gateway** | -$32.40 | $64.93 |
| **Reduzir Tasks ECS p/ 1** | -$7.90 | $57.03 |
| **Uso de Instâncias Spot** | -$5.00 | $52.03 |
| **TOTAL OTIMIZADO** | | **$52.03 / mês** |

> [!IMPORTANT]
> A remoção do NAT Gateway exige que as instâncias do ECS sejam movidas para subnets públicas com IP público atribuído.

---

## 3. Variáveis que Influenciam o Preço
*   **Tráfego de Dados (Data Transfer):** Transferência de dados para fora da AWS (egress) pode aumentar o custo se houver muitos usuários.
*   **Retenção de Logs:** Armazenar logs por longos períodos (ex: 1 ano) no CloudWatch aumenta o custo de storage. Sugere-se mover logs antigos para S3 Glacier.
*   **Modelo de IA:** Se mudar do **Claude Haiku** para o **Claude Sonnet** ou **Opus**, o custo do Bedrock pode subir drasticamente (10x a 50x mais caro).

---

## 4. Como Monitorar
Recomenda-se configurar:
1.  **AWS Budgets:** Alerta via e-mail quando o custo ultrapassar um valor definido (ex: $20.00).
2.  **Cost Explorer:** Para visualizar o gasto diário e identificar picos inesperados.

---
*Documento gerado em 21 de Abril de 2026.*
